# SPDX-License-Identifier: AGPL-3.0-or-later
"""CLI surface for read-only run tracing: calls, source positions, artifacts, paused/uncertain state."""
import json
from pathlib import Path


def register_trace(commands):
    trace = commands.add_parser('trace', help='Read-only trace of one durable run: calls, source positions, artifacts, outbox, paused/uncertain state')
    trace.add_argument('--store', required=True, type=Path, help='Existing store; opened mode=ro (immutable=1 for a WAL store without a live index), never created, no row written')
    trace.add_argument('--run-id', required=True, help='The single run to trace; other runs are never read')
    trace.add_argument('--source', type=Path, help='Program source whose closure must match the run identity for address mapping')
    trace.add_argument('--root', type=Path, help='Package root for --source imports')
    trace.add_argument('--show-bodies', action='store_true', help='Print artifact, outbox and reconciliation text and run inputs (may hold user data)')
    trace.add_argument('--show-receipts', action='store_true', help='Print provider receipts and unreceipted intents unredacted (environment/argv-like, host-path and credential-like fields, URL queries)')
    trace.add_argument('--json', action='store_true', help='Emit one machine-readable object instead of the text rendering')


def dispatch_trace(args):
    """Prints the trace itself: the shared printer emits JSON only, and trace has a text form."""
    from .trace import trace, render_text
    result = trace(args.store, args.run_id, source=args.source, root=args.root,
                   show_bodies=args.show_bodies, show_receipts=args.show_receipts)
    print(json.dumps(result, ensure_ascii=True) if args.json else render_text(result))
    return 0
