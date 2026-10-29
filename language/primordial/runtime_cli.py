# SPDX-License-Identifier: Apache-2.0
"""CLI extension for host authority, explicit reconciliation, and run inspection."""
import json
from pathlib import Path
from .frontend import Diagnostic
from .capabilities import Capabilities, HOST_CONFIG_FILE_LIMIT
from .concurrency import Budget
from .providers import OfflineProvider, LocalCLIProvider
from .general_runtime import inspect_general, reconcile, verify_operator_attestation


def configure_run(parser):
    parser.add_argument("--capabilities", type=Path, help="Host JSON capability map (grants/files/root/mailboxes)")
    parser.add_argument("--provider", choices=("stub", "claude"), default="stub", help="Model adapter for derive: the offline extractive stub, or the claude CLI found on PATH")
    parser.add_argument("--max-calls", type=int, default=100, help="Host budget: provider calls per run")
    parser.add_argument("--max-output-bytes", type=int, default=1048576, help="Host budget: provider output bytes per run")
    parser.add_argument("--timeout", type=float, default=60, help="Host budget: seconds per provider call")


def read_json(path):
    try:
        # Same bound, message and read discipline as the native CLI's host configuration
        # reader (limit + 1 bytes, judged before any store is opened).
        with open(path, "rb") as source:
            raw = source.read(HOST_CONFIG_FILE_LIMIT + 1)
        if len(raw) > HOST_CONFIG_FILE_LIMIT:
            raise Diagnostic("E_LIMIT", "Host file exceeds 1 MiB")
        return json.loads(raw.decode("utf-8"))
    except (ValueError, UnicodeError) as exc:
        raise Diagnostic("E_CONFIG", "Invalid host JSON configuration") from exc


def capabilities_from_args(args):
    path = getattr(args, "capabilities", None)
    if path is None:
        effects = [x.strip() for x in getattr(args, "allow", "").split(",") if x.strip()]
        return Capabilities.unrestricted_names(effects)
    if getattr(args, "allow", ""):
        raise Diagnostic("E_CONFIG", "Use either scoped capabilities or --allow, not both")
    body = read_json(path)
    if not isinstance(body, dict) or set(body) - {"grants", "files", "root", "mailboxes"}:
        raise Diagnostic("E_CONFIG", "Unknown capability configuration fields")
    for key in ("grants", "files", "mailboxes"):
        if not isinstance(body.get(key, {}), dict):
            raise Diagnostic("E_CONFIG", key + " must be a JSON object")
    root = body.get("root")
    if root is not None:
        root = Path(root)
        root = root if root.is_absolute() else Path(path).resolve().parent / root
    return Capabilities(body.get("grants", {}), body.get("files", {}), root, body.get("mailboxes", {}))


def adapter_from_args(args):
    return LocalCLIProvider.claude(timeout=args.timeout, max_output=args.max_output_bytes) if args.provider == "claude" else OfflineProvider()


def budget_from_args(args):
    return Budget(calls=args.max_calls, output_bytes=args.max_output_bytes, seconds=args.timeout)


def register_runtime(subparsers):
    described = {"runtime-inspect": "Dump one general (schema-2) run: identity, journal, outbox, uncertain intents",
                 "reconcile": "Record the receipt of an intent whose outcome is uncertain; nothing is retried"}
    for name in ("runtime-inspect", "reconcile"):
        p = subparsers.add_parser(name, help=described[name])
        p.add_argument("--store", required=True, type=Path, help="SQLite store holding the run")
        p.add_argument("--run-id", required=True, help="Durable run identity")
        p.add_argument("--json", action="store_true", help="Emit machine-readable output")
        if name == "reconcile":
            p.add_argument("--address", required=True, help="Dynamic address of the uncertain intent, as runtime-inspect or trace prints it")
            p.add_argument("--receipt", required=True, type=Path, help="JSON receipt file with receipt_id, intent, text and evidence")
            p.add_argument("--attest", action="store_true", help="Explicit host attestation of receipt evidence; never inferred by language code")


def dispatch_runtime(args):
    if args.command == "runtime-inspect":
        return inspect_general(args.store, args.run_id)
    if args.command == "reconcile":
        if not args.attest:
            raise Diagnostic("E_RECEIPT_UNVERIFIED", "Provider lookup unsupported; explicit host attestation required")
        receipt = read_json(args.receipt)
        return reconcile(args.store, args.run_id, args.address, receipt, verify_receipt=verify_operator_attestation)
    return None
