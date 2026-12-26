# SPDX-License-Identifier: AGPL-3.0-or-later
"""Structured local child lifetimes and shared host budgets."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
import math
import threading
import time
from .frontend import Diagnostic


class Cancellation:
    def __init__(self, parent=None):
        self.event = threading.Event()
        self.parent = parent

    def cancel(self):
        self.event.set()

    def is_set(self):
        return self.event.is_set() or (self.parent is not None and self.parent.is_set())


class Budget:
    def __init__(self, *, calls=100, output_bytes=1024 * 1024, seconds=60, parent=None, provider_faults=2, invalid_answers=2):
        if type(calls) is not int or calls < 0 or type(output_bytes) is not int or output_bytes < 0:
            raise Diagnostic("E_BUDGET", "Nonnegative integer budgets required")
        if type(provider_faults) is not int or provider_faults < 0 or type(invalid_answers) is not int or invalid_answers < 0:
            raise Diagnostic("E_BUDGET", "Nonnegative integer budgets required")
        # Re-issue bounds (B2 step 2, 2026-11-04): host budgets like the call ceiling, not run
        # identity; every attempt is a journal row, so a changed bound hides nothing.
        self.max_provider_faults, self.max_invalid_answers = provider_faults, invalid_answers
        if not isinstance(seconds, (int, float)) or not math.isfinite(seconds) or seconds <= 0:
            raise Diagnostic("E_BUDGET", "Positive deadline required")
        self.max_calls, self.max_output = calls, output_bytes
        self.calls = self.output = 0
        self.deadline = time.monotonic() + seconds
        self.parent = parent
        self.lock = threading.RLock()
        if parent is not None:
            self.deadline = min(self.deadline, parent.deadline)
            if calls > parent.max_calls or output_bytes > parent.max_output:
                raise Diagnostic("E_BUDGET", "Child budget cannot exceed parent budget")

    def check(self, cancellation=None):
        if cancellation is not None and cancellation.is_set():
            raise Diagnostic("E_CANCELLED", "Task cancelled")
        if time.monotonic() >= self.deadline:
            raise Diagnostic("E_DEADLINE", "Task deadline exceeded")
        if self.parent:
            self.parent.check(cancellation)

    def charge_call(self, cancellation=None):
        with self.lock:
            self.check(cancellation)
            if self.calls >= self.max_calls:
                raise Diagnostic("E_BUDGET", "Model-call budget exhausted")
            if self.parent:
                self.parent.charge_call(cancellation)
            self.calls += 1

    def charge_output(self, count, cancellation=None):
        with self.lock:
            self.check(cancellation)
            if type(count) is not int or count < 0 or self.output + count > self.max_output:
                raise Diagnostic("E_BUDGET", "Output budget exhausted")
            if self.parent:
                self.parent.charge_output(count, cancellation)
            self.output += count

    def attenuate(self, *, max_calls=0, max_output_bytes=0, timeout_ms=0):
        if type(max_calls) is not int or max_calls < 0 or type(max_output_bytes) is not int or max_output_bytes < 0 or type(timeout_ms) is not int or timeout_ms < 0:
            raise Diagnostic("E_BUDGET", "Nonnegative integer child budgets required")
        remaining = max(0.001, self.deadline - time.monotonic())
        calls = min(max_calls, self.max_calls) if max_calls > 0 else self.max_calls
        output = min(max_output_bytes, self.max_output) if max_output_bytes > 0 else self.max_output
        seconds = min(timeout_ms / 1000.0, remaining) if timeout_ms > 0 else remaining
        return Budget(calls=calls, output_bytes=output, seconds=seconds, parent=self,
                      provider_faults=self.max_provider_faults, invalid_answers=self.max_invalid_answers)


@dataclass
class Child:
    future: object
    cancellation: Cancellation
    consumed: bool = False


class TaskGroup:
    """No child outlives exit, including an exception or parent cancellation.

    Operations must cooperate with the supplied cancellation token. The bundled
    subprocess adapter forcibly terminates and reaps its process group on cancel.
    Arbitrary malicious Python host callbacks remain outside this guarantee.
    """
    def __init__(self, budget, cancellation=None, max_children=8):
        if type(max_children) is not int or not 1 <= max_children <= 64:
            raise Diagnostic("E_BUDGET", "Child concurrency must be 1..64")
        self.budget = budget
        self.cancellation = cancellation or Cancellation()
        self.max_children = max_children
        self.executor = ThreadPoolExecutor(max_workers=max_children, thread_name_prefix="primordial-child")
        self.children = {}
        self.closed = False
        self._cond = threading.Condition()

    def _notify_done(self, _future=None):
        with self._cond:
            self._cond.notify_all()

    def spawn(self, identifier, operation):
        self.budget.check(self.cancellation)
        if self.closed or identifier in self.children:
            raise Diagnostic("E_CHILD", "Duplicate or closed child handle")
        active = sum(not c.future.done() for c in self.children.values())
        if active >= self.max_children:
            raise Diagnostic("E_BACKPRESSURE", "Structured child limit reached")
        token = Cancellation(self.cancellation)
        future = self.executor.submit(operation, token)
        future.add_done_callback(self._notify_done)
        self.children[identifier] = Child(future, token)
        return identifier

    def await_child(self, identifier):
        child = self._get(identifier)
        if child.consumed:
            raise Diagnostic("E_CHILD_CONSUMED", "Child handle already consumed")
        child.consumed = True
        # Periodic admission checks cancel subprocesses on parent deadline; condvar wakes immediately on done.
        while not child.future.done():
            try:
                self.budget.check(self.cancellation)
            except Diagnostic:
                child.cancellation.cancel()
                raise
            with self._cond:
                if not child.future.done():
                    self._cond.wait(0.01)
        return child.future.result()

    def await_any(self, identifiers):
        """Zero-poll wait until any child in `identifiers` finishes; deterministic lowest-index tie-break.
        Consumes ONLY the ready child, leaving all other handles live and unconsumed."""
        seen = set()
        for ident in identifiers:
            if ident in seen:
                raise Diagnostic("E_CHILD_DUPLICATE", "Duplicate child handle in await_any")
            seen.add(ident)
            child = self._get(ident)
            if child.consumed:
                raise Diagnostic("E_CHILD_CONSUMED", "Child handle already consumed")
        while True:
            for index, ident in enumerate(identifiers):
                child = self.children[ident]
                if child.future.done():
                    child.consumed = True
                    return index, ident, child.future
            self.budget.check(self.cancellation)
            with self._cond:
                if any(self.children[ident].future.done() for ident in identifiers):
                    continue
                self._cond.wait(0.02)

    def cancel_all(self, identifiers):
        seen = set()
        for ident in identifiers:
            if ident in seen:
                raise Diagnostic("E_CHILD_DUPLICATE", "Duplicate child handle in cancel_all")
            seen.add(ident)
            child = self._get(ident)
            if child.consumed:
                raise Diagnostic("E_CHILD_CONSUMED", "Child handle already consumed")
        for ident in identifiers:
            child = self.children[ident]
            child.consumed = True
            child.cancellation.cancel()
        for ident in identifiers:
            try:
                self.children[ident].future.result()
            except Diagnostic:
                pass

    def cancel_child(self, identifier):
        child = self._get(identifier)
        if child.consumed:
            raise Diagnostic("E_CHILD_CONSUMED", "Child handle already consumed")
        child.consumed = True
        child.cancellation.cancel()
        try:
            child.future.result()
        except Diagnostic:
            pass

    def _get(self, identifier):
        if identifier not in self.children:
            raise Diagnostic("E_CHILD", "Unknown child handle")
        return self.children[identifier]

    def close(self):
        if not self.closed:
            self.closed = True
            for child in self.children.values():
                if not child.future.done():
                    child.cancellation.cancel()
            self.executor.shutdown(wait=True, cancel_futures=True)

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()
