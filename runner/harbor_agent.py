"""Invoke installed Harbor agents in separate processes for provider isolation."""
from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path

from tcloud_client import TCloudError

WORKER = Path(__file__).with_name("harbor_agent_worker.py")
LOCAL_PYTHON = Path(__file__).resolve().parents[2] / ".cache/harbor-venv/bin/python"
DEFAULT_PYTHON = str(LOCAL_PYTHON) if LOCAL_PYTHON.is_file() else sys.executable
FRAMEWORKS = ("shell", "codex", "codex-native", "claude-native", "pi", "opencode", "swe-agent", "terminus-2")

_ALIASES = {"sweagent": "swe-agent", "swe_agent": "swe-agent", "terminus2": "terminus-2", "terminus_2": "terminus-2"}


def framework_name(value: str) -> str:
    name = _ALIASES.get(value, value)
    if name not in FRAMEWORKS:
        raise ValueError(f"Unsupported framework {value!r}; choose {', '.join(FRAMEWORKS)}")
    return name


def builder_systems(models: list[str], frameworks: list[str]) -> dict[str, dict[str, str]]:
    return {
        model if framework == "shell" else f"{model} [{framework}]":
        {"model": model, "framework": framework}
        for model in models for framework in frameworks
    }


async def run_harbor_agent(*, client, sandbox, framework, model, endpoint, api_key,
                          prompt, logs_dir, timeout_sec, args, max_steps=None, sdk=None):
    logs_dir.mkdir(parents=True, exist_ok=True)
    request = {
        "framework": framework, "model": model, "endpoint": endpoint, "api_key": api_key,
        "sandbox": sandbox, "sandbox_url": client.base_url, "sandbox_token": client.token,
        "cluster": client.cluster, "owner_list": client.owner_list,
        "prompt": prompt, "logs_dir": str(logs_dir.resolve()),
        "timeout_sec": timeout_sec, "setup_timeout_sec": args.agent_setup_timeout_sec,
        "version": args.agent_versions.get(framework),
        "max_steps": max_steps if max_steps is not None else args.max_agent_steps,
        "sdk": sdk,
    }
    process = await asyncio.create_subprocess_exec(
        str(args.harbor_python), str(WORKER), stdin=asyncio.subprocess.PIPE,
        stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE,
    )
    try:
        stdout, stderr = await asyncio.wait_for(
            process.communicate(json.dumps(request).encode()),
            timeout=args.agent_setup_timeout_sec + timeout_sec + 300,
        )
    finally:
        if process.returncode is None:
            process.terminate()
            try:
                await asyncio.wait_for(process.wait(), timeout=10)
            except asyncio.TimeoutError:
                process.kill()
                await process.wait()
    diagnostic = stderr.decode(errors="replace")
    for secret in (api_key, client.token):
        diagnostic = diagnostic.replace(secret, "<redacted>")
    (logs_dir / "worker.stderr.log").write_text(diagnostic, encoding="utf-8")
    if process.returncode:
        raise TCloudError(f"Harbor worker exited {process.returncode}; see {logs_dir}/worker.stderr.log")
    result = json.loads(stdout)
    if result["status"] == "infra_error":
        raise TCloudError(result["error"])
    return result
