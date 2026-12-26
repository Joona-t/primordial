# SPDX-License-Identifier: AGPL-3.0-or-later
"""Private bounded subprocess broker. Parent owns timeout, cancellation and group reap.

Not an OS sandbox. Only trusted host configuration reaches this process. The ABI
value is untrusted and validated again by the parent before becoming observable.
"""
import json
import os
import selectors
import subprocess
import sys
import urllib.request


def decode(raw):
    def pairs(items):
        result = {}
        for k,v in items:
            if k in result: raise ValueError("duplicate key")
            result[k] = v
        return result
    return json.loads(raw, object_pairs_hook=pairs,
        parse_constant=lambda _: (_ for _ in ()).throw(ValueError("nonfinite")))


def encode(value): return json.dumps(value,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode()


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs): raise ValueError("redirect refused")


def http(config, arguments):
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    request = urllib.request.Request(config["url"], data=encode({"abi":config["abi"],"arguments":arguments}),
        headers={"Content-Type":"application/json", "Accept":"application/json"}, method="POST")
    with opener.open(request, timeout=config["timeout"]) as response:
        if response.status != 200 or response.headers.get_content_type() != "application/json":
            raise ValueError("HTTP protocol")
        raw = response.read(config["max_output"]+1)
        if len(raw) > config["max_output"]: raise ValueError("HTTP output bound")
        return decode(raw)


def mcp(config, arguments):
    # Inherit the outer broker's process group; parent's finally kills all descendants.
    process = subprocess.Popen(config["argv"],stdin=subprocess.PIPE,stdout=subprocess.PIPE,
        stderr=None,close_fds=True)
    selector = selectors.DefaultSelector()
    selector.register(process.stdout, selectors.EVENT_READ)
    pending = bytearray(); received = 0
    def send(value):
        process.stdin.write(encode(value)+b"\n"); process.stdin.flush()
    def receive(identifier):
        nonlocal received
        while b"\n" not in pending:
            if not selector.select(config["timeout"]): raise ValueError("MCP timeout")
            raw = os.read(process.stdout.fileno(),16384)
            if not raw: raise ValueError("MCP EOF")
            received += len(raw)
            if received > config["max_output"]: raise ValueError("MCP output bound")
            pending.extend(raw)
        line,_,rest = pending.partition(b"\n"); pending[:] = rest
        body = decode(line)
        if (type(body) is not dict or set(body) != {"jsonrpc","id","result"}
                or body["jsonrpc"] != "2.0" or type(body["id"]) is not int or body["id"] != identifier):
            raise ValueError("MCP response/error/unsupported server request")
        return body["result"]
    try:
        send({"jsonrpc":"2.0","id":1,"method":"initialize","params":{
            "protocolVersion":config["protocol_version"],"capabilities":{},
            "clientInfo":{"name":"primordial","version":"1"}}})
        initial = receive(1)
        if (type(initial) is not dict or initial.get("protocolVersion") != config["protocol_version"]
                or type(initial.get("capabilities")) is not dict or type(initial["capabilities"].get("tools")) is not dict
                or type(initial.get("serverInfo")) is not dict
                or not isinstance(initial["serverInfo"].get("name"),str)
                or not isinstance(initial["serverInfo"].get("version"),str)):
            raise ValueError("MCP initialize")
        send({"jsonrpc":"2.0","method":"notifications/initialized"})
        send({"jsonrpc":"2.0","id":2,"method":"tools/call","params":{
            "name":config["tool"],"arguments":dict(zip(config["parameter_names"],arguments))}})
        result = receive(2)
        if (type(result) is not dict or set(result)-{"content","isError","_meta"}
                or result.get("isError",False) is not False
                or type(result.get("content")) is not list or len(result["content"]) != 1):
            raise ValueError("MCP tool result")
        content = result["content"][0]
        if type(content) is not dict or set(content) != {"type","text"} or content["type"] != "text" or not isinstance(content["text"],str):
            raise ValueError("MCP requires one JSON text content")
        return decode(content["text"])
    finally:
        selector.close()
        process.stdin.close(); process.stdout.close()
        try: process.wait(timeout=0.2)
        except subprocess.TimeoutExpired:
            process.terminate()
            try: process.wait(timeout=0.2)
            except subprocess.TimeoutExpired: process.kill(); process.wait()


def main():
    try:
        raw = sys.stdin.buffer.read(1048577)
        if len(raw)>1048576: raise ValueError("input limit")
        request = decode(raw); config=request["config"]
        value = (http if config["transport"] == "http" else mcp)(config,request["arguments"])
        encoded = encode(value)
        if len(encoded)>config["max_output"]: raise ValueError("output limit")
        sys.stdout.buffer.write(encoded); sys.stdout.buffer.flush()
        return 0
    except Exception:
        # Protocol bodies, HTTP headers, and foreign stderr are not diagnostics.
        print("foreign broker protocol failure", file=sys.stderr)
        return 1


if __name__ == "__main__": raise SystemExit(main())
