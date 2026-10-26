"""Sandbox-preserving dispatcher: Zenith schedules; native session agents execute.

The installed ACP launcher unconditionally disables sandbox/approval controls.
This bridge never launches it. Jobs wait for actual native-agent MCP handoffs.
No product work or successful handoff is synthesized by the orchestrator.
"""
import asyncio
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict
import json
import os
from pathlib import Path
import sys
import time

from fastmcp import Client
from zenith_harness.config import HarnessConfig
from zenith_harness.controller import ProjectController
from zenith_harness.models import WorkHandoff, ValidateHandoff, TerminalReviewHandoff
from zenith_harness.server import create_orchestrator_server, create_worker_server, create_terminal_reviewer_server

ROOT = Path(__file__).resolve().parents[1]
os.environ['ZENITH_HOME'] = str(ROOT / '.zenith-data')
os.environ['ZENITH_ORCHESTRATOR_PROVIDER'] = 'codex'
os.environ['ZENITH_WORKER_PROVIDER'] = 'codex'
os.environ['ZENITH_MAX_PARALLEL_NODES'] = '3'
JOBS = ROOT / '.zenith-data' / 'jobs'


class NativeDispatcher:
    def dispatch(self, request):
        folder = JOBS / request.project_id / (request.task.id + '-' + request.spawn_ts.replace(':', '-'))
        folder.mkdir(parents=True, exist_ok=True)
        handoff = folder / 'handoff.json'
        payload = {'project_id': request.project_id, 'mission_id': request.mission_id,
                   'task': request.task.model_dump(), 'cwd': str(ROOT), 'handoff': str(handoff)}
        (folder / 'request.json').write_text(json.dumps(payload, indent=2))
        print('DISPATCH ' + str(folder / 'request.json'), flush=True)
        while not handoff.exists():
            time.sleep(1)
        model = ValidateHandoff if request.task.type == 'validate' else WorkHandoff
        return model.model_validate_json(handoff.read_text())

    def dispatch_batch(self, requests):
        with ThreadPoolExecutor(max_workers=max(1, len(requests))) as pool:
            return list(pool.map(self.dispatch, requests))

    def review(self, project_id, mission_id, spawn_ts):
        folder = JOBS / project_id / ('terminal-' + spawn_ts.replace(':', '-'))
        folder.mkdir(parents=True, exist_ok=True)
        handoff = folder / 'handoff.json'
        (folder / 'request.json').write_text(json.dumps({'project_id': project_id, 'mission_id': mission_id,
            'task': {'id': 'terminal', 'type': 'terminal'}, 'cwd': str(ROOT), 'handoff': str(handoff)}, indent=2))
        print('DISPATCH ' + str(folder / 'request.json'), flush=True)
        while not handoff.exists():
            time.sleep(1)
        return TerminalReviewHandoff.model_validate_json(handoff.read_text())


async def main():
    mode, name, arguments = sys.argv[1:4]
    args = json.loads(Path(arguments).read_text())
    if mode == 'call':
        config = HarnessConfig.discover()
        dispatcher = NativeDispatcher()
        server = create_orchestrator_server(config, ProjectController(config, dispatcher, dispatcher))
    else:
        request = json.loads(Path(name).read_text())
        if request['task']['type'] == 'terminal':
            os.environ['ZENITH_TERMINAL_REVIEW_PATH'] = request['handoff']
            server = create_terminal_reviewer_server()
            name = 'submit_terminal_review'
        else:
            os.environ['ZENITH_NODE_TYPE'] = request['task']['type']
            os.environ['ZENITH_NODE_ID'] = request['task']['id']
            os.environ['ZENITH_HANDOFF_PATH'] = request['handoff']
            server = create_worker_server()
            name = 'end_node'
    async with Client(server) as client:
        result = await client.call_tool(name, args)
        print(json.dumps(result.data, default=str), flush=True)


if __name__ == '__main__':
    asyncio.run(main())
