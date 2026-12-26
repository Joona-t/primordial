# SPDX-License-Identifier: AGPL-3.0-or-later
"""CLI extension for host authority, explicit reconciliation, and run inspection."""
import json
from pathlib import Path
from .frontend import Diagnostic
from .host_options import Once, counter, deadline, integer
from .capabilities import Capabilities, HOST_CONFIG_FILE_LIMIT
from .concurrency import Budget
from .providers import ProviderPool, provider_from_options
from .general_runtime import inspect_general, reconcile, reconcile_foreign, verify_operator_attestation


def configure_run(parser):
    parser.add_argument("--capabilities", type=Path, action=Once, help="Host JSON capability map (grants/files/root/mailboxes/boards/child_profiles)")
    parser.add_argument("--child-grants", type=Path, action=Once, help="Host JSON delegated capability grants for spawned child tasks")
    parser.add_argument("--providers-config", type=Path, action=Once, help="Host JSON provider pool config (primordial-providers-1); mutually exclusive with --provider*")
    parser.add_argument("--provider", default=None, action=Once, help="Model adapter for derive: stub, generic_cli, codex, gemini, or openai_http")
    parser.add_argument("--provider-executable", action=Once, help="Trusted local executable path for generic_cli, codex, or gemini providers")
    parser.add_argument("--provider-url", action=Once, help="Endpoint URL for openai_http provider (default http://127.0.0.1:11434/v1/chat/completions)")
    parser.add_argument("--provider-model", action=Once, help="Model name for codex, gemini, or openai_http providers")
    # Host budgets stay text until budget_from_args judges them with the native CLI's grammar (host_options).
    parser.add_argument("--max-calls", default="100", action=Once, help="Host budget: provider calls per run (nonnegative integer)")
    parser.add_argument("--max-output-bytes", default="1048576", action=Once, help="Host budget: provider output bytes per run (nonnegative integer)")
    parser.add_argument("--timeout", default="60", action=Once, help="Host budget: seconds per provider call (positive, finite)")
    parser.add_argument("--max-provider-faults", default="2", action=Once, help="Host budget: in-process re-issues of a model call whose provider failed before any response (nonnegative integer)")
    parser.add_argument("--max-invalid-answers", default="2", action=Once, help="Host budget: in-process re-issues of a typed model call whose answer did not validate (nonnegative integer)")
    parser.add_argument("--max-concurrency", default="8", action=Once, help="Host bound: maximum concurrent spawned child tasks (1..64)")
    parser.add_argument("--detached-calls", action=Once, nargs=0, default=False, help="Run each model call in a worker process that outlives the program and commits the response row itself (non-stub providers)")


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


def child_grants_from_args(args):
    path = getattr(args, "child_grants", None)
    if path is None:
        return None
    return read_json(path)


def capabilities_from_args(args):
    path = getattr(args, "capabilities", None)
    if path is None:
        effects = [x.strip() for x in getattr(args, "allow", "").split(",") if x.strip()]
        return Capabilities.unrestricted_names(effects)
    if getattr(args, "allow", ""):
        raise Diagnostic("E_CONFIG", "Use either scoped capabilities or --allow, not both")
    body = read_json(path)
    if not isinstance(body, dict) or set(body) - {"grants", "files", "root", "mailboxes", "boards", "child_profiles"}:
        raise Diagnostic("E_CONFIG", "Unknown capability configuration fields")
    for key in ("grants", "files", "mailboxes", "boards", "child_profiles"):
        if not isinstance(body.get(key, {}), dict):
            raise Diagnostic("E_CONFIG", key + " must be a JSON object")
    root = body.get("root")
    if root is not None:
        root = Path(root)
        root = root if root.is_absolute() else Path(path).resolve().parent / root
    caps = Capabilities(body.get("grants", {}), body.get("files", {}), root, body.get("mailboxes", {}),
                        body.get("boards", {}), body.get("child_profiles", {}))
    caps.validate_profiles()
    return caps


def adapter_from_args(args):
    pool_path = getattr(args, "providers_config", None)
    if pool_path is not None:
        if any(getattr(args, k, None) is not None for k in ("provider", "provider_executable", "provider_url", "provider_model")):
            raise Diagnostic("E_CONFIG", "Use either --providers-config or single --provider options, not both")
        body = read_json(pool_path)
        return ProviderPool.from_config(body, default_timeout=deadline(args.timeout), default_max_output=counter(args.max_output_bytes))
    opts = {
        "kind": getattr(args, "provider", None) or "stub",
        "timeout": deadline(args.timeout),
        "max_output": counter(args.max_output_bytes),
    }
    if getattr(args, "provider_executable", None) is not None:
        opts["executable"] = args.provider_executable
    if getattr(args, "provider_url", None) is not None:
        opts["url"] = args.provider_url
    if getattr(args, "provider_model", None) is not None:
        opts["model"] = args.provider_model
    return provider_from_options(opts)


def max_concurrency_from_args(args):
    value = integer(getattr(args, "max_concurrency", "8"))
    if not 1 <= value <= 64:
        raise Diagnostic("E_BUDGET", "Child concurrency must be 1..64")
    return value


def budget_from_args(args):
    # Judged in the native CLI's order (cli.rs `execute`: --timeout, --max-output-bytes, --max-calls), so two bad
    # budgets name the same one on both engines (bench_scrutiny_r2_iter1_revalidation_r2 N2).
    seconds = deadline(args.timeout)
    output_bytes = counter(args.max_output_bytes)
    calls = counter(args.max_calls)
    return Budget(calls=calls, output_bytes=output_bytes, seconds=seconds,
                  provider_faults=counter(args.max_provider_faults), invalid_answers=counter(args.max_invalid_answers))


def register_runtime(subparsers):
    described = {"runtime-inspect": "Dump one general (schema-2) run: identity, journal, outbox, uncertain intents",
                 "reconcile": "Record the receipt of an intent whose outcome is uncertain; nothing is retried"}
    for name in ("runtime-inspect", "reconcile"):
        p = subparsers.add_parser(name, help=described[name])
        p.add_argument("--store", required=True, type=Path, action=Once, help="SQLite store holding the run")
        p.add_argument("--run-id", required=True, action=Once, help="Durable run identity")
        p.add_argument("--json", action=Once, nargs=0, default=False, help="Emit machine-readable output")
        if name == "reconcile":
            p.add_argument("--address", required=True, action=Once, help="Dynamic address of the uncertain intent, as runtime-inspect or trace prints it")
            p.add_argument("--receipt", required=False, type=Path, default=None, action=Once, help="JSON receipt file with receipt_id, intent, text and evidence")
            p.add_argument("--attest", action=Once, nargs=0, default=False, help="Explicit host attestation of receipt evidence; never inferred by language code")
            p.add_argument("--foreign-adapter", default=None, action=Once, help="Trusted local executable adapter for authoritative foreign provider reconciliation")
            p.add_argument("--foreign-registry", type=Path, default=None, action=Once, help="Host-selected typed foreign registry matching the run")
            p.add_argument("--clear-uncommitted", action=Once, nargs=0, default=False, help="With --foreign-adapter, move an authoritatively not_committed intent to a retry marker so the run can resume")


def dispatch_runtime(args, registry=None):
    if args.command == "runtime-inspect":
        return inspect_general(args.store, args.run_id)
    if args.command == "reconcile":
        if getattr(args, "foreign_adapter", None) is not None:
            if args.attest or args.receipt is not None:
                raise Diagnostic("E_ARGUMENT", "Use either --foreign-adapter or --attest/--receipt, not both")
            if getattr(args, "foreign_registry", None) is None:
                raise Diagnostic("E_ARGUMENT", "--foreign-adapter requires --foreign-registry")
            if registry is None:
                from .interop_cli import registry_from_args
                registry = registry_from_args(args)
            return reconcile_foreign(
                args.store,
                args.run_id,
                args.address,
                args.foreign_adapter,
                registry,
                clear_uncommitted=bool(getattr(args, "clear_uncommitted", False)),
            )
        if getattr(args, "clear_uncommitted", False):
            raise Diagnostic("E_ARGUMENT", "--clear-uncommitted on reconcile requires --foreign-adapter")
        if getattr(args, "foreign_registry", None) is not None:
            raise Diagnostic("E_ARGUMENT", "--foreign-registry on reconcile requires --foreign-adapter")
        if not args.attest:
            raise Diagnostic("E_RECEIPT_UNVERIFIED", "Provider lookup unsupported; explicit host attestation required")
        if args.receipt is None:
            raise Diagnostic("E_ARGUMENT", "Required --receipt")
        receipt = read_json(args.receipt)
        return reconcile(args.store, args.run_id, args.address, receipt, verify_receipt=verify_operator_attestation)
    return None
