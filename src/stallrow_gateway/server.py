"""Dependency-free MCP stdio server (JSON-RPC, newline delimited).

Free tools work out of the box. Paid tools refuse in this entry point
because no buyer executor or signer is configured; embedders may pass
their own executor to ``serve``/``handle`` in process.
"""
import json
import sys

from . import __version__
from .catalog import ALLOWED_SOURCES, JOBS
from .core import Budget, Refused, call, find, preview, quote

TOOLS = [
    {"name": "stallrow_find",
     "description": "Find gateway routes for one of four jobs. Free and local.",
     "inputSchema": {"type": "object", "properties": {
         "job": {"type": "string", "enum": sorted(JOBS)},
         "query": {"type": "string"}}}},
    {"name": "stallrow_preview",
     "description": "Static sample-safe route shape and limits. Free; no live call.",
     "inputSchema": {"type": "object", "required": ["route"], "properties": {
         "route": {"type": "string"}}}},
    {"name": "stallrow_quote",
     "description": "Unpaid 402 quote. Never signs; the live challenge wins.",
     "inputSchema": {"type": "object", "required": ["route", "payload"],
                     "properties": {"route": {"type": "string"},
                                    "payload": {"type": "object"},
                                    "max_atomic": {"type": "integer", "minimum": 1,
                                                   "maximum": 100000}}}},
    {"name": "stallrow_call",
     "description": "Capped call through an embedding application's buyer "
                    "executor only. Refuses when none is configured.",
     "inputSchema": {"type": "object", "required": ["route", "payload"],
                     "properties": {
                         "route": {"type": "string"},
                         "payload": {"type": "object"},
                         "source": {"type": "string", "enum": sorted(ALLOWED_SOURCES)},
                         "total_atomic": {"type": "integer", "minimum": 1,
                                          "maximum": 1000000},
                         "per_call_atomic": {"type": "integer", "minimum": 1,
                                             "maximum": 100000}}}},
    {"name": "stallrow_recheck",
     "description": "One endpoint diff through a configured buyer executor.",
     "inputSchema": {"type": "object", "required": ["url"], "properties": {
         "url": {"type": "string"},
         "source": {"type": "string", "enum": sorted(ALLOWED_SOURCES)}}}},
]


def _tool(name, args, executor, transport):
    args = args or {}
    if name == "stallrow_find":
        return find(args.get("job"), args.get("query", ""))
    if name == "stallrow_preview":
        return preview(args["route"])
    if name == "stallrow_quote":
        kw = {} if transport is None else {"transport": transport}
        return quote(args["route"], args["payload"],
                     max_atomic=args.get("max_atomic"), **kw)
    if name == "stallrow_call":
        budget = Budget(args.get("total_atomic", 250_000),
                        args.get("per_call_atomic", 100_000))
        return call(args["route"], args["payload"], budget, executor=executor,
                    source=args.get("source", "mcp_frontdoor"))
    if name == "stallrow_recheck":
        return call("recheck", {"url": args["url"]}, Budget(), executor=executor,
                    source=args.get("source", "mcp_frontdoor"))
    raise Refused(f"unknown tool: {name}")


def handle(message, executor=None, transport=None):
    method, mid = message.get("method"), message.get("id")
    if mid is None:  # notification
        return None
    try:
        if method == "initialize":
            requested = (message.get("params") or {}).get("protocolVersion")
            result = {"protocolVersion": requested or "2025-03-26",
                      "capabilities": {"tools": {}},
                      "serverInfo": {"name": "stallrow-gateway",
                                     "version": __version__}}
        elif method == "ping":
            result = {}
        elif method == "tools/list":
            result = {"tools": TOOLS}
        elif method == "tools/call":
            p = message.get("params") or {}
            try:
                out = _tool(p.get("name"), p.get("arguments"), executor, transport)
                result = {"content": [{"type": "text", "text": json.dumps(out)}],
                          "structuredContent": out, "isError": False}
            except (Refused, KeyError, ValueError) as e:
                result = {"content": [{"type": "text", "text": str(e)}],
                          "isError": True}
        else:
            return {"jsonrpc": "2.0", "id": mid,
                    "error": {"code": -32601, "message": f"method not found: {method}"}}
    except Exception as e:  # protocol boundary: report, never crash the host
        return {"jsonrpc": "2.0", "id": mid,
                "error": {"code": -32603, "message": str(e)}}
    return {"jsonrpc": "2.0", "id": mid, "result": result}


def serve(stdin=None, stdout=None, executor=None):
    stdin, stdout = stdin or sys.stdin, stdout or sys.stdout
    for line in stdin:
        if not line.strip():
            continue
        response = handle(json.loads(line), executor=executor)
        if response is not None:
            stdout.write(json.dumps(response) + "\n")
            stdout.flush()


def main():
    serve()


if __name__ == "__main__":
    main()
