"""Run the local Pi agent (omp) against a TCloud sandbox through an MCP shell."""
from __future__ import annotations

import asyncio
import json
import os
import shutil
import signal
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

from codex_agent import PROXY_NAMES, ShellExecutor, _serve_socket

MCP_SERVER = Path(__file__).with_name("codex_mcp_server.py")
OMP = shutil.which("omp") or "/usr/local/bin/omp"
MODEL = "gpt-6.2-sol"


def _provider(endpoint: str) -> str:
    host = (endpoint.split("://", 1)[-1].split("/", 1)[0].split(":", 1)[0]).lower()
    return "linapi" if "linapi" in host else "nbgline"


def _models_yml(endpoint: str) -> str:
    return f"""providers:
  nbgline:
    baseUrl: https://nbgline.work/v1
    api: openai-responses
    apiKey: SPCB_KEY
    models:
      - id: {MODEL}
        name: {MODEL}
        reasoning: true
        contextWindow: 800000
        maxTokens: 200000
  linapi:
    baseUrl: https://api.linapi.net/v1
    api: openai-responses
    apiKey: SPCB_KEY
    models:
      - id: {MODEL}
        name: {MODEL}
        reasoning: true
        contextWindow: 800000
        maxTokens: 200000
"""


def _mcp_config(socket_path: Path, tool_timeout_sec: int) -> str:
    return json.dumps({
        "$schema": "https://raw.githubusercontent.com/can1357/oh-my-pi/main/packages/coding-agent/src/config/mcp-schema.json",
        "mcpServers": {
            "sandbox": {
                "command": sys.executable,
                "args": [str(MCP_SERVER)],
                "env": {
                    "CODEX_SANDBOX_SOCKET": str(socket_path),
                    "CODEX_TOOL_TIMEOUT_SEC": str(tool_timeout_sec),
                },
                "timeout": max(1, tool_timeout_sec) * 1000,
            }
        },
    }, indent=2)


async def run_pi_agent(
    *,
    execute_shell: ShellExecutor,
    endpoint: str,
    api_key: str,
    model: str,
    prompt: str,
    logs_dir: Path,
    timeout_sec: int = 1800,
    tool_timeout_sec: int = 900,
) -> dict[str, Any]:
    logs_dir.mkdir(parents=True, exist_ok=True)
    prompt = (
        "The repository is not on the local filesystem. The only repository is inside the "
        "`sandbox` MCP server. Use the `sandbox` MCP tool for every inspection, edit, build, "
        "test, and command. Do not use local shell commands, local read/edit tools, or local "
        "files for repository work; local paths are an empty read-only scratch area.\n\n"
        + prompt
    )
    api_key = api_key.strip()
    if not api_key:
        return {"status": "api_error", "error": "empty Pi API key", "framework": "pi",
                "steps": 0, "tool_calls": 0, "usage": {}, "final_message": ""}

    started = time.monotonic()
    tool_calls = 0

    async def counted_shell(command: str, timeout: int) -> dict[str, Any]:
        nonlocal tool_calls
        tool_calls += 1
        return await execute_shell(command, timeout)

    with tempfile.TemporaryDirectory(prefix="pi-agent-") as temporary:
        root = Path(temporary)
        workspace = root / "workspace"
        agent_dir = root / "agent"
        workspace.mkdir()
        (workspace / ".omp").mkdir()
        agent_dir.mkdir()
        socket_path = root / "sandbox.sock"
        final_path = logs_dir / "pi.final.txt"
        stdout_path = logs_dir / "pi.stdout.log"
        stderr_path = logs_dir / "pi.stderr.log"
        (workspace / ".omp" / "mcp.json").write_text(
            _mcp_config(socket_path, tool_timeout_sec), encoding="utf-8")
        (agent_dir / "models.yml").write_text(_models_yml(endpoint), encoding="utf-8")
        ready = asyncio.Event()
        socket_task = asyncio.create_task(
            _serve_socket(counted_shell, tool_timeout_sec, ready, socket_path))
        await asyncio.wait_for(ready.wait(), timeout=10)
        env = {k: v for k, v in os.environ.items() if k not in PROXY_NAMES}
        env.update({
            "HOME": str(root),
            "PI_CODING_AGENT_DIR": str(agent_dir),
            "SPCB_KEY": api_key,
            "PATH": env.get("PATH", "") + ":/usr/local/bin",
        })
        command = [
            OMP, "-p", "--model", f"{_provider(endpoint)}/{MODEL}",
            "--thinking", "max", "--no-session", "--no-extensions", "--no-lsp",
            "--offline", "--approval-mode", "yolo", "--cwd", str(workspace),
            "--max-time", str(max(1, timeout_sec)), prompt,
        ]
        process = await asyncio.create_subprocess_exec(
            *command, cwd=str(workspace), env=env,
            stdin=asyncio.subprocess.DEVNULL,
            stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE,
            start_new_session=True,
        )
        timed_out = False
        try:
            stdout, stderr = await asyncio.wait_for(process.communicate(), timeout=timeout_sec)
        except asyncio.TimeoutError:
            timed_out = True
            try:
                os.killpg(process.pid, signal.SIGTERM)
            except ProcessLookupError:
                pass
            try:
                stdout, stderr = await asyncio.wait_for(process.communicate(), timeout=10)
            except asyncio.TimeoutError:
                try:
                    os.killpg(process.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                stdout, stderr = await process.communicate()
        finally:
            socket_task.cancel()
            try:
                await socket_task
            except asyncio.CancelledError:
                pass

        stdout_path.write_bytes(stdout)
        stderr_path.write_bytes(stderr)
        final_message = stdout.decode("utf-8", "replace")
        final_path.write_text(final_message, encoding="utf-8")
        seconds = round(time.monotonic() - started, 3)
        stderr_text = stderr.decode("utf-8", "replace")
        if timed_out:
            status, error = "timeout", f"Pi exceeded {timeout_sec}s"
        elif process.returncode:
            status = "api_error"
            error = stderr_text.strip()[-1000:] or f"Pi exited {process.returncode}"
        elif not final_message.strip():
            status, error = "api_error", "Pi produced no final message"
        else:
            status, error = "complete", None
        return {
            "status": status, "error": error, "framework": "pi",
            "agent_version": "omp-19.4.1", "seconds": seconds,
            "steps": tool_calls, "tool_calls": tool_calls, "usage": {},
            "final_message": final_message,
            "logs": {"stdout": str(stdout_path), "stderr": str(stderr_path)},
        }
