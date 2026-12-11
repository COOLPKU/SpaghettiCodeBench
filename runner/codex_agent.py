"""Run the installed Codex CLI against a TCloud sandbox through an MCP shell bridge."""
from __future__ import annotations

import asyncio
from contextlib import contextmanager, nullcontext
import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path
from typing import Any, Awaitable, Callable

from codex_native import model_server

ShellExecutor = Callable[[str, int], Awaitable[dict[str, Any]]]

MCP_SERVER = Path(__file__).with_name("codex_mcp_server.py")
CODEX = shutil.which("codex") or "/usr/local/nvm/versions/node/v18.20.3/bin/codex"
PROXY_NAMES = {
    "all_proxy", "ALL_PROXY", "http_proxy", "HTTP_PROXY",
    "https_proxy", "HTTPS_PROXY", "no_proxy", "NO_PROXY",
}


def _config(endpoint: str, socket_path: Path, tool_timeout: int) -> str:
    return f'''model = "gpt-6.2-sol"
model_reasoning_effort = "max"
model_provider = "gpt-gateway"
approval_policy = "never"
sandbox_mode = "read-only"

[model_providers.gpt-gateway]
name = "GPT Gateway"
base_url = {json.dumps(endpoint)}
env_key = "OPENAI_API_KEY"
wire_api = "responses"

[mcp_servers.sandbox]
command = {json.dumps(sys.executable)}
args = [{json.dumps(str(MCP_SERVER))}]
env = {{ CODEX_SANDBOX_SOCKET = {json.dumps(str(socket_path))}, CODEX_TOOL_TIMEOUT_SEC = {json.dumps(str(tool_timeout))} }}
startup_timeout_sec = 30
tool_timeout_sec = {tool_timeout}
default_tools_approval_mode = "approve"
'''


async def _serve_socket(execute_shell: ShellExecutor, tool_timeout: int, ready: asyncio.Event, path: Path):
    async def handler(reader: asyncio.StreamReader, writer: asyncio.StreamWriter):
        try:
            line = await reader.readline()
            request = json.loads(line) if line else {}
            command = request.get("command")
            timeout = request.get("timeout")
            if not isinstance(command, str) or not command.strip():
                recipient = {"exitCode": 2, "stdout": "", "stderr": "command required"}
            else:
                recipient = await execute_shell(command, int(timeout or tool_timeout))
        except Exception as error:  # noqa: BLE001 - return the failure to the tool caller
            recipient = {"exitCode": 1, "stdout": "", "stderr": f"{type(error).__name__}: {error}"}
        try:
            writer.write((json.dumps(recipient, ensure_ascii=False) + "\n").encode())
            await writer.drain()
        finally:
            writer.close()
            await writer.wait_closed()

    server = await asyncio.start_unix_server(handler, path=str(path))
    ready.set()
    try:
        async with server:
            await server.serve_forever()
    finally:
        path.unlink(missing_ok=True)


@contextmanager
def _temperature_gateway(endpoint: str, api_key: str, model: str):
    """Proxy Codex Responses calls through the benchmark gateway.

    Codex CLI has no temperature setting, so the gateway injects temperature=0
    into every upstream Responses request.
    """
    server = model_server(endpoint, api_key, model)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_port}"
    finally:
        server.shutdown()
        server.server_close()


async def run_codex_agent(
    *,
    execute_shell: ShellExecutor,
    endpoint: str,
    api_key: str,
    model: str,
    prompt: str,
    logs_dir: Path,
    timeout_sec: int = 1800,
    tool_timeout_sec: int = 900,
    max_steps: int = 80,
) -> dict[str, Any]:
    logs_dir.mkdir(parents=True, exist_ok=True)
    prompt = (
        "The repository is not on the local filesystem. The only repository is inside the "
        "`sandbox` MCP server. Use the `sandbox.run_shell` tool for every inspection, edit, "
        "build, test, and command. Do not use local shell commands, apply_patch, or local "
        "files for repository work; local paths are an empty read-only scratch area.\n\n"
        + prompt
    )
    api_key = api_key.strip()
    if not api_key:
        return {"status": "api_error", "error": "empty Codex API key", "framework": "codex",
                "steps": 0, "tool_calls": 0, "usage": {}, "final_message": ""}

    started = time.monotonic()
    tool_calls = 0

    async def counted_shell(command: str, timeout: int) -> dict[str, Any]:
        nonlocal tool_calls
        tool_calls += 1
        return await execute_shell(command, timeout)

    direct = os.environ.get("SPCB_CODEX_DIRECT") == "1"
    gateway = nullcontext(endpoint) if direct else _temperature_gateway(endpoint, api_key, model)
    with gateway as base_endpoint, \
         tempfile.TemporaryDirectory(prefix="codex-agent-") as temporary:
        root = Path(temporary)
        codex_home = root / "codex-home"
        workspace = root / "workspace"
        codex_home.mkdir()
        workspace.mkdir()
        socket_path = root / "sandbox.sock"
        final_path = logs_dir / "codex.final.txt"
        stdout_path = logs_dir / "codex.stdout.jsonl"
        stderr_path = logs_dir / "codex.stderr.log"
        (codex_home / "config.toml").write_text(
            _config(base_endpoint, socket_path, tool_timeout_sec), encoding="utf-8")
        ready = asyncio.Event()
        socket_task = asyncio.create_task(_serve_socket(counted_shell, tool_timeout_sec, ready, socket_path))
        await asyncio.wait_for(ready.wait(), timeout=10)
        env = {k: v for k, v in os.environ.items() if k not in PROXY_NAMES}
        env.update({
            "CODEX_HOME": str(codex_home),
            "HOME": str(root),
            "OPENAI_API_KEY": api_key,
            "PATH": env.get("PATH", "") + ":/usr/local/nvm/versions/node/v18.20.3/bin",
        })
        command = [
            CODEX, "exec", "--json", "--skip-git-repo-check", "--ephemeral",
            "--sandbox", "read-only", "--cd", str(workspace),
            "--model", model, "--output-last-message", str(final_path),
            "--color", "never", prompt,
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
        events: list[dict[str, Any]] = []
        for raw in stdout.decode("utf-8", "replace").splitlines():
            try:
                item = json.loads(raw)
            except json.JSONDecodeError:
                continue
            if isinstance(item, dict):
                events.append(item)
        usage = {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0, "reasoning_tokens": 0}
        terminal_error = None
        for event in events:
            if event.get("type") == "turn.completed":
                u = event.get("usage") or {}
                for source, target in (("input_tokens", "prompt_tokens"),
                                       ("output_tokens", "completion_tokens"),
                                       ("cached_input_tokens", "cached_tokens"),
                                       ("reasoning_output_tokens", "reasoning_tokens")):
                    if isinstance(u.get(source), int):
                        usage[target] = usage.get(target, 0) + u[source]
                usage["total_tokens"] = usage["prompt_tokens"] + usage["completion_tokens"]
            elif event.get("type") == "turn.failed":
                terminal_error = event.get("error") or event.get("message") or "Codex turn failed"
        final_message = final_path.read_text(encoding="utf-8", errors="replace") if final_path.is_file() else ""
        seconds = round(time.monotonic() - started, 3)
        if timed_out:
            status, error = "timeout", f"Codex exceeded {timeout_sec}s"
        elif terminal_error is not None:
            status, error = "api_error", str(terminal_error)[:1000]
        elif process.returncode:
            status, error = "api_error", f"Codex exited {process.returncode}"
        else:
            status, error = "complete", None
        return {
            "status": status, "error": error, "framework": "codex", "agent_version": "codex-cli",
            "seconds": seconds, "steps": tool_calls, "tool_calls": tool_calls,
            "usage": usage, "final_message": final_message,
            "logs": {"stdout": str(stdout_path), "stderr": str(stderr_path)},
        }
