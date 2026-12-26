// SPDX-License-Identifier: AGPL-3.0-or-later
//! Structured local children. Persistent state and authority remain DurableHost's job.
use crate::diagnostic::{fail, Diagnostic, NResult};
use crate::process::{Budget, Cancellation};
use serde_json::Value;
use std::collections::{BTreeMap, BTreeSet};
use std::sync::{
    atomic::{AtomicBool, Ordering},
    Arc, Condvar, Mutex,
};
use std::thread::{self, JoinHandle};
use std::time::Duration;

pub struct Child {
    handle: Option<JoinHandle<NResult<Value>>>,
    done: Arc<AtomicBool>,
    pub cancellation: Cancellation,
    pub consumed: bool,
}
pub struct TaskGroup {
    pub children: BTreeMap<String, Child>,
    pub budget: Budget,
    pub cancellation: Cancellation,
    max_children: usize,
    closed: bool,
    notify: Arc<(Mutex<u64>, Condvar)>,
}
impl TaskGroup {
    pub fn new(budget: Budget, cancellation: Cancellation, max_children: usize) -> NResult<Self> {
        if !(1..=64).contains(&max_children) {
            return fail("E_BUDGET", "Child concurrency must be 1..64");
        }
        Ok(Self {
            children: BTreeMap::new(),
            budget,
            cancellation,
            max_children,
            closed: false,
            notify: Arc::new((Mutex::new(0), Condvar::new())),
        })
    }
    pub fn spawn<F>(&mut self, identifier: String, operation: F) -> NResult<String>
    where
        F: FnOnce(Cancellation) -> NResult<Value> + Send + 'static,
    {
        self.budget.check(&self.cancellation)?;
        if self.closed || self.children.contains_key(&identifier) {
            return fail("E_CHILD", "Duplicate or closed child handle");
        }
        let active = self
            .children
            .values()
            .filter(|c| !c.done.load(Ordering::SeqCst))
            .count();
        if active >= self.max_children {
            return fail("E_BACKPRESSURE", "Structured child limit reached");
        }
        let cancellation = self.cancellation.child();
        let token = cancellation.clone();
        let done = Arc::new(AtomicBool::new(false));
        let done_clone = Arc::clone(&done);
        let notify = Arc::clone(&self.notify);
        let handle = thread::Builder::new()
            .name("primordial-child".into())
            .spawn(move || {
                let res = operation(token);
                done_clone.store(true, Ordering::SeqCst);
                let (lock, cv) = &*notify;
                let mut gen = lock.lock().unwrap_or_else(|e| e.into_inner());
                *gen = gen.wrapping_add(1);
                cv.notify_all();
                res
            })
            .map_err(|_| Diagnostic::new("E_CHILD", "Cannot start structured child"))?;
        self.children.insert(
            identifier.clone(),
            Child {
                handle: Some(handle),
                done,
                cancellation,
                consumed: false,
            },
        );
        Ok(identifier)
    }
    pub fn contains(&self, id: &str) -> bool {
        self.children.contains_key(id)
    }
    pub fn unconsumed(&self) -> bool {
        self.children.values().any(|c| !c.consumed)
    }
    pub fn is_consumed(&self, id: &str) -> NResult<bool> {
        self.children
            .get(id)
            .map(|c| c.consumed)
            .ok_or_else(|| Diagnostic::new("E_CHILD", "Unknown child handle").into())
    }
    pub fn consume(&mut self, id: &str) -> NResult<()> {
        let child = self
            .children
            .get_mut(id)
            .ok_or_else(|| Diagnostic::new("E_CHILD", "Unknown child handle"))?;
        if child.consumed {
            return fail("E_CHILD_CONSUMED", "Child handle already consumed");
        }
        child.consumed = true;
        Ok(())
    }
    pub fn await_child(&mut self, id: &str) -> NResult<Value> {
        self.consume(id)?;
        loop {
            let (done, cancel_clone) = {
                let child = self.children.get(id).unwrap();
                (child.done.load(Ordering::SeqCst), child.cancellation.clone())
            };
            if done {
                break;
            }
            if let Err(error) = self.budget.check(&self.cancellation) {
                cancel_clone.cancel();
                return Err(error);
            }
            let (lock, cv) = &*self.notify;
            let guard = lock.lock().unwrap_or_else(|e| e.into_inner());
            if !self.children.get(id).unwrap().done.load(Ordering::SeqCst) {
                let _ = cv.wait_timeout(guard, Duration::from_millis(10));
            }
        }
        let child = self.children.get_mut(id).unwrap();
        let handle = child
            .handle
            .take()
            .ok_or_else(|| Diagnostic::new("E_CHILD_CONSUMED", "Child result already taken"))?;
        handle
            .join()
            .map_err(|_| Diagnostic::new("E_CHILD", "Structured child panicked"))?
    }
    pub fn await_any(&mut self, ids: &[String]) -> NResult<(usize, String, NResult<Value>)> {
        let mut seen = BTreeSet::new();
        for id in ids {
            if !seen.insert(id.as_str()) {
                return fail("E_CHILD_DUPLICATE", "Duplicate child handle in await_any");
            }
            if self.is_consumed(id)? {
                return fail("E_CHILD_CONSUMED", "Child handle already consumed");
            }
        }
        let ready_idx = loop {
            if let Some(idx) = ids
                .iter()
                .position(|id| self.children[id].done.load(Ordering::SeqCst))
            {
                break idx;
            }
            self.budget.check(&self.cancellation)?;
            let (lock, cv) = &*self.notify;
            let guard = lock.lock().unwrap_or_else(|e| e.into_inner());
            if ids
                .iter()
                .any(|id| self.children[id].done.load(Ordering::SeqCst))
            {
                continue;
            }
            let _ = cv.wait_timeout(guard, Duration::from_millis(20));
        };
        let ready_id = ids[ready_idx].clone();
        self.consume(&ready_id)?;
        let handle = self
            .children
            .get_mut(&ready_id)
            .unwrap()
            .handle
            .take()
            .ok_or_else(|| Diagnostic::new("E_CHILD_CONSUMED", "Child result already taken"))?;
        let outcome = handle
            .join()
            .map_err(|_| Diagnostic::new("E_CHILD", "Structured child panicked"))?;
        Ok((ready_idx, ready_id, outcome))
    }
    pub fn cancel_child(&mut self, id: &str) -> NResult<()> {
        self.consume(id)?;
        let child = self.children.get_mut(id).unwrap();
        child.cancellation.cancel();
        if let Some(handle) = child.handle.take() {
            let _ = handle
                .join()
                .map_err(|_| Diagnostic::new("E_CHILD", "Structured child panicked"))?;
        }
        Ok(())
    }
    pub fn cancel_all(&mut self, ids: &[String]) -> NResult<()> {
        let mut seen = BTreeSet::new();
        for id in ids {
            if !seen.insert(id.as_str()) {
                return fail("E_CHILD_DUPLICATE", "Duplicate child handle in cancel_all");
            }
            if self.is_consumed(id)? {
                return fail("E_CHILD_CONSUMED", "Child handle already consumed");
            }
        }
        for id in ids {
            let child = self.children.get_mut(id).unwrap();
            child.consumed = true;
            child.cancellation.cancel();
        }
        for id in ids {
            if let Some(handle) = self.children.get_mut(id).unwrap().handle.take() {
                let _ = handle
                    .join()
                    .map_err(|_| Diagnostic::new("E_CHILD", "Structured child panicked"))?;
            }
        }
        Ok(())
    }
    pub fn cancel_unconsumed(&self, ids: &[String]) {
        for id in ids {
            if let Some(child) = self.children.get(id) {
                if !child.consumed {
                    child.cancellation.cancel();
                }
            }
        }
    }
    pub fn close(&mut self) -> NResult<()> {
        if self.closed {
            return Ok(());
        }
        self.closed = true;
        for child in self.children.values() {
            if !child.done.load(Ordering::SeqCst) {
                child.cancellation.cancel();
            }
        }
        let mut panic = false;
        for child in self.children.values_mut() {
            if let Some(handle) = child.handle.take() {
                if handle.join().is_err() {
                    panic = true;
                }
            }
        }
        if panic {
            return fail("E_CHILD", "Structured child panicked");
        }
        Ok(())
    }
}
impl Drop for TaskGroup {
    fn drop(&mut self) {
        let _ = self.close();
    }
}
