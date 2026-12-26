# SPDX-License-Identifier: AGPL-3.0-or-later
"""Canonical CLI for legacy finite workflows and general language programs."""
import argparse
import importlib.util
import json
from pathlib import Path
import sqlite3
import sys
from . import VERSION
from .frontend import Diagnostic, MAX_SOURCE_BYTES, check
from .bytecode import lower, verify
from .runtime import execute, inspect_store
from .general import lex, load, evaluate, SEMANTICS
from .diagnostics import diagnostic_dict
from .capabilities import parse_inputs, read_input_file
from .host_options import Once, counter, integer
from . import editor_cli


def read_source(path):
    with open(path,'rb') as source: raw=source.read(MAX_SOURCE_BYTES+1)
    if len(raw)>MAX_SOURCE_BYTES: raise Diagnostic('E_LIMIT','Source exceeds 1 MiB')
    try: return raw.decode('utf-8')
    except UnicodeDecodeError as exc: raise Diagnostic('E_ENCODING','Source must be valid UTF-8') from exc

def optional_module(name):
    if importlib.util.find_spec('primordial.'+name):
        return __import__('primordial.'+name,fromlist=[name])
    return None

def main(argv=None):
    runtime_cli=optional_module('runtime_cli')
    contract_cli=optional_module('contract_cli')
    distribution_cli=optional_module('distribution_cli')
    migration_cli=optional_module('migration_cli')
    trace_cli=optional_module('trace_cli')
    parser=argparse.ArgumentParser(description='Primordial — typed programs and durable agent workflows')
    parser.add_argument('--version',action='version',version=VERSION)
    commands=parser.add_subparsers(dest='command',required=True)
    described={'check':'Parse, resolve imports and type-check a v0.1 workflow or general program',
               'run':'Evaluate a program: pure without --store, durable with --store, --run-id and grants',
               'inspect':'Step-by-step dump of one v0.1 (schema-1) run',
               'compile':'v0.1 workflow to checked IR (.pir); general program to a native executable',
               'verify':'Independently re-check a .pir file or general IR saved with compile --emit-ir',
               'lock':'Write primordial.lock for the module closure of a general program'}
    for name in ('check','run','inspect','compile','verify','lock'):
        command=commands.add_parser(name,help=described[name])
        command.add_argument('--json',action=Once,nargs=0,default=False,help='Emit machine-readable output')
        if name!='inspect': command.add_argument('file',type=Path,help='Source file (.prm), or the IR file for verify')
        if name in {'check','run','compile','lock'}:
            command.add_argument('--root',type=Path,action=Once,help='Host-selected package root')
            command.add_argument('--foreign-registry',type=Path,action=Once,help='Host-selected typed foreign registry')
        if name in {'check','run','compile'}:
            command.add_argument('--lock',type=Path,action=Once,help='Verify the module closure against this lockfile before any effect')
        if name=='lock':
            command.add_argument('--output',type=Path,action=Once,help='Lockfile path; defaults to <root>/primordial.lock')
            command.add_argument('--update',action=Once,nargs=0,default=False,help='Replace a lockfile that differs')
        if name in {'run','inspect'}:
            command.add_argument('--store',required=name=='inspect',type=Path,action=Once,help='SQLite store of durable runs (with --run-id)')
            command.add_argument('--run-id',required=name=='inspect',action=Once,help='Durable run identity; a new general identity needs --lock')
        if name=='run':
            command.add_argument('--allow',default='',action=Once,help='Comma-separated host grants; defaults to none')
            command.add_argument('--stop-after',type=int,action=Once,help='v0.1 workflows only: pause after this many steps')
            command.add_argument('--entry',default='main',action=Once,help='Entry task or function of a general program')
            inputs=command.add_mutually_exclusive_group()
            inputs.add_argument('--inputs',default='{}',action=Once,help='JSON object of typed entry parameters')
            inputs.add_argument('--input-file',type=Path,action=Once,help='File holding the JSON object of typed entry parameters (at most 16 MiB)')
            # Budgets stay text here and are judged beside the sign checks with the native CLI's grammar (host_options).
            command.add_argument('--fuel',default='100000',action=Once,help='Expression/call budget for one evaluation (nonnegative integer)')
            command.add_argument('--depth-limit',default='256',action=Once,help='Function recursion bound 1..256, reached before any host stack limit')
            if runtime_cli: runtime_cli.configure_run(command)
        if name=='compile':
            command.add_argument('--output',required=True,type=Path,action=Once,help='New output path: .pir for a v0.1 workflow, the executable for a general program')
            command.add_argument('--emit-ir',type=Path,action=Once,help='Save independently checked general IR')
            command.add_argument('--emit-rust',type=Path,action=Once,help='Save direct generated native source')
            if distribution_cli: distribution_cli.configure_compile(command)
    if runtime_cli: runtime_cli.register_runtime(commands)
    editor_cli.register_editor(commands)
    if contract_cli: contract_cli.register_contracts(commands)
    if distribution_cli: distribution_cli.register_distribution(commands)
    if migration_cli: migration_cli.register_migration(commands)
    if trace_cli: trace_cli.register_trace(commands)
    # Parsing runs inside the diagnostic boundary: a repeated option is E_ARGUMENT "Duplicate option" on the
    # reference as on a compiled binary (host_options.Once); argparse's own refusals keep its usage text.
    argv=sys.argv[1:] if argv is None else list(argv)
    args=None
    source=None
    program=None
    try:
        args=parser.parse_args(argv)
        registry=None
        if getattr(args,'foreign_registry',None):
            interop_cli=optional_module('interop_cli')
            if not interop_cli: raise Diagnostic('E_HOST_REQUIRED','Foreign registry support unavailable')
            registry=interop_cli.registry_from_args(args)
        if args.command=='lsp':
            from .lsp import serve
            return serve(root=args.root,registry=registry)
        if args.command=='fmt':
            source=read_source(args.file)
            result=editor_cli.dispatch_editor(args,read_source,registry)
            if args.json: print(json.dumps(result,ensure_ascii=True))
            elif not args.write and not args.check: print(result['source'],end='')
            return 0
        if trace_cli and args.command=='trace': return trace_cli.dispatch_trace(args)
        result=contract_cli.dispatch_contracts(args) if contract_cli else None
        if result is None: result=runtime_cli.dispatch_runtime(args,registry=registry) if runtime_cli else None
        if result is None: result=distribution_cli.dispatch_distribution(args) if distribution_cli else None
        if result is None: result=migration_cli.dispatch_migration(args) if migration_cli else None
        if result is not None: pass
        elif args.command=='inspect': result=inspect_store(args.store,args.run_id)
        elif args.command=='verify':
            with args.file.open('rb') as file: raw=file.read(64*1024*1024+1)
            if raw.lstrip().startswith(b'{'):
                from .native_backend import verify_bytes
                result=verify_bytes(raw)
            else: result=verify(raw)
        else:
            source=read_source(args.file)
            if lex(source)[0].value=='module':
                general_runtime=optional_module('general_runtime')
                intrinsics=(general_runtime.runtime_intrinsics(registry=registry) if registry is not None else general_runtime.runtime_intrinsics()) if general_runtime else None
                if getattr(args,'lock',None):
                    from .lockfile import locked_load
                    program=locked_load(args.file,args.lock,root=args.root,intrinsics=intrinsics)
                else:
                    program=load(args.file,root=args.root,intrinsics=intrinsics)
                if args.command=='lock':
                    from .lockfile import lock_from_program, write_lock
                    root=(args.root or args.file.parent)
                    result=write_lock(lock_from_program(program,args.file,args.root),args.output or Path(root)/'primordial.lock',update=args.update)
                elif args.command=='check':
                    result={'status':'checked','module':program.entry_module,'semantics':SEMANTICS,'closure_hash':program.closure_hash,'functions':sorted(program.functions),'modules':sorted(program.modules)}
                elif args.command=='compile':
                    from .native_backend import compile_program
                    from .lockfile import resolve_root
                    # The binary embeds the entry path relative to the package root, so its --lock check can make the
                    # reference's E_LOCK_ENTRY statement (lockfile.verify_lock); load resolved the same pair already.
                    _,_,entry_path=resolve_root(args.file,args.root)
                    result=compile_program(program,args.output,entry_path=entry_path,emit_ir=args.emit_ir,emit_rust=args.emit_rust,notices=distribution_cli.notices_enabled(args) if distribution_cli else True)
                else:
                    text=read_input_file(args.input_file) if args.input_file else args.inputs
                    inputs=parse_inputs(text)
                    if bool(args.store)!=bool(args.run_id): raise Diagnostic('E_ARGUMENT','Provide both --store and --run-id for durable execution')
                    if args.store:
                        if not general_runtime or not runtime_cli: raise Diagnostic('E_HOST_REQUIRED','General durable runtime unavailable')
                        # Owner decision 2026-10-27: minting a new durable identity needs a verified lock; a lock that
                        # reached this point passed locked_load. Resuming an existing identity is unchanged.
                        result=general_runtime.execute_general(program,inputs,args.store,args.run_id,runtime_cli.capabilities_from_args(args),entry=args.entry,adapter=runtime_cli.adapter_from_args(args),budget=runtime_cli.budget_from_args(args),fuel=counter(args.fuel),depth_limit=integer(args.depth_limit),allow_new_identity=bool(getattr(args,'lock',None)),detached_calls=bool(getattr(args,'detached_calls',False)),max_concurrency=runtime_cli.max_concurrency_from_args(args),child_grants=runtime_cli.child_grants_from_args(args),**({"foreign_registry":registry} if registry is not None else {}))
                    else:
                        if args.stop_after is not None: raise Diagnostic('E_ARGUMENT','--stop-after is a legacy workflow option')
                        value=evaluate(program,entry=args.entry,inputs=inputs,budget=counter(args.fuel),depth_limit=integer(args.depth_limit))
                        result={'status':'complete','value':value,'semantics':SEMANTICS,'closure_hash':program.closure_hash}
            elif args.command=='lock' or getattr(args,'lock',None):
                raise Diagnostic('E_ARGUMENT','Lockfiles apply to general module programs, not v0.1 workflows')
            elif args.command in {'check','compile'}:
                program=check(source)
                result={'status':'checked','task':program.name,'version':VERSION,'effects':sorted(program.effects),'steps':len(program.steps),'source_hash':program.source_hash}
                if args.command=='compile':
                    binary=lower(program)
                    with args.output.open('xb') as file: file.write(binary)
                    result.update(status='compiled',output=str(args.output),ir_bytes=len(binary))
            else:
                if not args.store or not args.run_id: raise Diagnostic('E_ARGUMENT','Legacy run requires --store and --run-id')
                grants=[x.strip() for x in args.allow.split(',') if x.strip()]
                result=execute(source,args.store,args.run_id,grants,stop_after=args.stop_after)
        print(json.dumps(result,indent=None if args.json else 2,ensure_ascii=True));return 0
    except (Diagnostic,OSError,sqlite3.Error) as exc:
        if not isinstance(exc,Diagnostic): exc=Diagnostic('E_HOST_IO',str(exc))
        diagnostic_source=getattr(exc,'source_text',None)
        source_id=getattr(exc,'source_id',None)
        if diagnostic_source is None and program is not None and hasattr(program,'modules') and getattr(exc,'module','') in program.modules:
            diagnostic_source=program.modules[exc.module].source
            source_id=str(args.file) if exc.module==program.entry_module else str((args.root or args.file.parent).joinpath(*exc.module.split('.')).with_suffix('.prm'))
        if diagnostic_source is None:
            diagnostic_source=source
            source_id=str(args.file) if hasattr(args,'file') else None
        if getattr(args,'json',False) if args is not None else '--json' in argv: print(json.dumps({'status':'error','diagnostic':diagnostic_dict(exc,diagnostic_source,source_id)}))
        else: print(f'{exc.code} at {exc.line}:{exc.column}: {exc.message}',file=sys.stderr)
        return 1

if __name__=='__main__': raise SystemExit(main())
