#!/usr/bin/env python3
"""Minimal stdio MCP server exposing the isolated sandbox shell to Codex."""
from __future__ import annotations

import asyncio
import json
import os
import sys
from pathlib import Path

SOCKET = Path(os.environ["CODEX_SANDBOX_SOCKET"])

TOOL = {
    "name": "run_shell",
    "description": (
        "Run one shell command in the isolated repository at /app. "
        "Use this to inspect and edit the repository, build, and test."
    ),
    "inputSchema": {
        "type": "object",
        "properties": {
            "command": {"type": "string", "description": "Shell command to run"},
        },
        "required": ["command"],
        "additionalProperties": False,
    },
}


async def call_shell(command: str, timeout: int) -> dict:
    reader, writer = await asyncio.open_unix_connection(str(SOCKET))
    try:
        request = json.dumps({"command": command, "timeout": timeout}) + "\n"
        writer.write(request.encode())
        await writer.drain()
        line = await reader.readline()
        if line:
            return json.loads(line)
        return {"exitCode": None, "stdout": "", "stderr": "sandbox socket closed"}
    finally:
        writer.close()
        await writer.wait_closed()


def response(request_id, result=None, error=None) -> dict:
    payload = {"jsonrpc": "2.0", "id": request_id}
    if error is not None:
        payload["error"] = error
    else:
        payload["result"] = result
    return payload


async def main() -> None:
    for raw in sys.stdin:
        if not raw.strip():
            continue
        message = json.loads(raw)
        method = message.get("method")
        request_id = message.get("id")
        if request_id is None:
            continue
        if method == "initialize":
            result = {
                "protocolVersion": "2025-06-18",
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "spcb-sandbox-shell", "version": "1"},
            }
        elif method == "tools/list":
            result = {"tools": [TOOL]}
        elif method == "tools/call":
            params = message.get("params") or {}
            if params.get("name") != TOOL["name"]:
                error = {"code": -32601, "message": "unknown tool"}
                print(json.dumps(response(request_id, error=error)), flush=True)
                continue
            arguments = params.get("arguments") or {}
            command = arguments.get("command")
            if not isinstance(command, str) or not command.strip():
                result = {
                    "content": [{"type": "text", "text": "command must be a nonempty string"}],
                    "isError": True,
                }
            else:
                timeout = int(os.environ.get("CODEX_TOOL_TIMEOUT_SEC", "900"))
                outcome = await call_shell(command, timeout)
                text = json.dumps(outcome, ensure_ascii=False)
                result = {
                    "content": [{"type": "text", "text": text}],
                    "isError": outcome.get("exitCode") not in (0, None),
                }
        elif method in {"ping", "resources/list", "prompts/list"}:
            result = {}
        else:
            error = {"code": -32601, "message": "method not found"}
            print(json.dumps(response(request_id, error=error)), flush=True)
            continue
        print(
            json.dumps(response(request_id, result=result), ensure_ascii=False),
            flush=True,
        )


if __name__ == "__main__":
    asyncio.run(main())
