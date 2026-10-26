"""Canonical CLI integration for separately host-approved specifications."""
from pathlib import Path
import json
from . import contracts
from .frontend import Diagnostic


def register_contracts(commands):
    parser = commands.add_parser('contract', help='Approve and check source-bound contracts')
    actions = parser.add_subparsers(dest='contract_action', required=True)
    init = actions.add_parser('init-authority', help='Create an explicit host signing authority')
    init.add_argument('--authority-dir', type=Path, required=True)
    init.add_argument('--json', action='store_true')
    for action in ('approve', 'check', 'prove'):
        command = actions.add_parser(action)
        command.add_argument('file', type=Path)
        command.add_argument('--root', type=Path, required=True)
        command.add_argument('--spec', type=Path, required=True)
        command.add_argument('--lean', type=Path)
        command.add_argument('--json', action='store_true')
        if action != 'prove':
            command.add_argument('--authority-dir', type=Path, required=True)
            command.add_argument('--approval-name', required=True)
        if action == 'check':
            command.add_argument('--inputs', default='{}')
        if action == 'prove':
            command.add_argument('--output', type=Path, help='Save exact generated Lean source (create only)')


def dispatch_contracts(args):
    if args.command != 'contract':
        return None
    action = args.contract_action
    if action == 'init-authority':
        return contracts.initialize_authority(args.authority_dir)
    if action == 'prove':
        if args.lean is None:
            raise Diagnostic('E_PROOF_TOOL', 'Explicit Lean 4.35.0 path is required')
        result = contracts.prove(args.file, args.root, args.spec, args.lean)
        source = result.pop('generated_source')
        if args.output:
            with args.output.open('x', encoding='utf-8') as stream:
                stream.write(source)
            result['generated_source_path'] = str(args.output)
        return result
    if action == 'approve':
        return contracts.approve(args.file, args.root, args.spec, args.authority_dir,
                                 args.approval_name, args.lean)
    try:
        inputs = json.loads(args.inputs)
    except (ValueError, RecursionError):
        raise Diagnostic('E_INPUT', 'Contract inputs must be valid JSON')
    return contracts.check_contract(args.file, args.root, args.spec, args.authority_dir,
                                    args.approval_name, inputs, args.lean)
