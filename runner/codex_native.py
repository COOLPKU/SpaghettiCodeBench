"""Run native Codex inside an isolated benchmark task container."""
from __future__ import annotations

import base64
import hashlib
import http.client
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
import tarfile
import tempfile
import threading
import time
import uuid
from urllib.parse import urlsplit
from urllib.request import urlopen


VERSION = "0.172.0"
PACKAGE = f"https://registry.npmjs.org/@openai/codex/-/codex-{VERSION}-linux-x64.tgz"
INTEGRITY = "YJq6Wz3PFXV5LZ0OQc3/o+gpM3pLmQ/8n8uM2zF/m0O/8zED+uSPT8Ln1KGRrqR8Q6eon9YdWlhueAunVTZ+eg=="
VENDOR = "package/vendor/x86_64-unknown-linux-musl"
REMOTE = "/dev/shm/spcb-codex-native"
TOOLS = Path("/opt/spcb-codex-native")
AGENT_ID = 65534
GATEWAY_REMOTE = "/dev/shm/spcb-gateway"
NO_PROXY_PREFIX = ("unset HTTP_PROXY HTTPS_PROXY ALL_PROXY NO_PROXY http_proxy https_proxy "
                   "all_proxy no_proxy; ")


def install_codex() -> Path:
    TOOLS.mkdir(mode=0o755)
    archive = TOOLS / "codex.tgz"
    digest = hashlib.sha512()
    with urlopen(PACKAGE, timeout=30) as src, archive.open("wb") as dst:
        while chunk := src.read(1024 * 1024):
            digest.update(chunk)
            dst.write(chunk)
    if base64.b64encode(digest.digest()).decode() != INTEGRITY:
        raise ValueError("Codex archive integrity mismatch")
    binaries = {
        f"{VENDOR}/bin/codex": "codex",
        f"{VENDOR}/bin/codex-code-mode-host": "codex-code-mode-host",
        f"{VENDOR}/codex-resources/bwrap": "codex-resources/bwrap",
        f"{VENDOR}/codex-path/rg": "codex-path/rg",
    }
    with tarfile.open(archive, "r|gz") as tar:
        for member in tar:
            if member.name in binaries and member.isfile():
                path = TOOLS / binaries.pop(member.name)
                path.parent.mkdir(parents=True, exist_ok=True)
                with tar.extractfile(member) as src, path.open("wb") as dst:
                    shutil.copyfileobj(src, dst)
                path.chmod(0o755)
    archive.unlink()
    if binaries:
        raise ValueError("Codex distribution is missing required binaries")
    return TOOLS / "codex"


def model_server(endpoint: str, key: str, model: str) -> ThreadingHTTPServer:
    url = urlsplit(endpoint)
    if url.scheme not in {"http", "https"} or not url.hostname or any((url.username, url.query, url.fragment)):
        raise ValueError("invalid model gateway URL")
    connect = http.client.HTTPSConnection if url.scheme == "https" else http.client.HTTPConnection
    keys = [part.strip() for part in key.split("|") if part.strip()]
    if not keys:
        raise ValueError("empty model key")
    opencode_session = str(uuid.uuid4()) if (url.hostname or "").endswith(
        "opencode.ai") else None

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def do_POST(self):
            if self.path != "/responses":
                self.send_error(404)
                return
            try:
                size = int(self.headers.get("Content-Length", "0"))
                if not 0 < size <= 16 * 1024 * 1024:
                    raise ValueError
                body = self.rfile.read(size)
                request = json.loads(body)
                if request.get("model") != model:
                    raise ValueError
                request["temperature"] = 0
                body = json.dumps(request, separators=(",", ":")).encode()
            except (AttributeError, ValueError):
                self.send_error(400, "Invalid benchmark model request")
                return
            for index, token in enumerate(keys):
                upstream = connect(url.hostname, url.port, timeout=300)
                try:
                    headers = {
                        "Authorization": "Bearer " + token, "Content-Type": "application/json",
                        "User-Agent": f"codex_cli_rs/{VERSION}",
                        "originator": "codex_cli_rs",
                        "session_id": str(uuid.uuid4()),
                        "OpenAI-Beta": "responses=experimental",
                    }
                    if opencode_session:
                        headers["x-opencode-session"] = opencode_session
                    upstream.request("POST", url.path.rstrip("/") + "/responses", body, headers)
                    response = upstream.getresponse()
                    if response.status == 429 and index + 1 < len(keys):
                        response.read()
                        continue
                    self.send_response(response.status)
                    for header in ("Content-Type", "Retry-After"):
                        if value := response.getheader(header):
                            self.send_header(header, value)
                    self.end_headers()
                    while chunk := response.read1(64 * 1024):
                        self.wfile.write(chunk)
                    return
                except OSError:
                    if index + 1 == len(keys):
                        self.close_connection = True
                finally:
                    upstream.close()

    return ThreadingHTTPServer(("127.0.0.1", 0), Handler)


def container_main() -> None:
    remote = Path(REMOTE)
    with (remote / "input.json").open(encoding="utf-8") as handle:
        (remote / "input.json").unlink()
        request = json.load(handle)
    codex = install_codex()
    home = Path("/tmp/spcb-native-home")
    home.mkdir(mode=0o700)
    os.chown(home, AGENT_ID, AGENT_ID)
    subprocess.run(["chown", "-hR", f"{AGENT_ID}:{AGENT_ID}", "/app"], check=True)
    model = request["model"]
    server = model_server(request["endpoint"], request["api_key"], model)
    del request["api_key"]
    reasoning = 'model_reasoning_effort = "max"\n' if model == "gpt-6.2-sol" else ""
    home_config = f'''model_provider = "benchmark"
approval_policy = "never"
web_search = "disabled"
{reasoning}

[model_providers.benchmark]
name = "Benchmark Responses Gateway"
base_url = "http://127.0.0.1:{server.server_port}"
wire_api = "responses"

[sandbox_workspace_write]
network_access = false
'''
    (home / "config.toml").write_text(home_config, encoding="utf-8")
    subprocess.run([str(codex), "--version"], check=True)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    env = {"HOME": str(home), "CODEX_HOME": str(home),
           "PATH": f"{TOOLS}:{TOOLS / 'codex-path'}:{os.environ['PATH']}"}
    command = ["setpriv", f"--reuid={AGENT_ID}", f"--regid={AGENT_ID}", "--clear-groups", "--no-new-privs",
               str(codex), "exec", "--json", "--ephemeral", "--skip-git-repo-check", "--sandbox", "workspace-write",
               "--cd", "/app", "--model", model, "--color", "never", "-"]
    try:
        with (remote / "codex.stdout.jsonl").open("wb") as stdout, (remote / "codex.stderr.log").open("wb") as stderr:
            try:
                result = subprocess.run(command, input=request["prompt"].encode(), cwd="/app", env=env,
                                        stdout=stdout, stderr=stderr, timeout=request["timeout_sec"], check=False)
                code = result.returncode
            except subprocess.TimeoutExpired:
                code = 124
        print(json.dumps({"exit": code, "cwd": "/app", "uid": AGENT_ID, "mcp": False, "version": VERSION}))
    finally:
        server.shutdown()
        server.server_close()


def read_events(stdout: Path) -> tuple[dict, dict, str | None]:
    usage = {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}
    tools = {"apply_patch": 0, "terminal": 0}
    error = None
    completed = False
    with stdout.open(encoding="utf-8", errors="replace") as stream:
        for line in stream:
            try:
                event = json.loads(line)
            except ValueError:
                continue
            kind = event.get("type")
            if kind == "turn.completed":
                completed = True
                counts = event.get("usage") or {}
                usage["prompt_tokens"] += counts.get("input_tokens", 0)
                usage["completion_tokens"] += counts.get("output_tokens", 0)
            elif kind == "turn.failed":
                error = str(event.get("error") or event.get("message") or "Codex turn failed")[:1000]
            elif kind == "item.completed":
                item = event.get("item") or {}
                if item.get("type") == "file_change" and item.get("status") == "completed":
                    tools["apply_patch"] += 1
                if item.get("type") == "command_execution" and (
                        item.get("exit_code") is not None or item.get("status") == "completed"):
                    tools["terminal"] += 1
    usage["total_tokens"] = usage["prompt_tokens"] + usage["completion_tokens"]
    if not completed and error is None:
        error = "Codex emitted no completed turn"
    return usage, tools, error


async def start_gateway(*, client, sandbox: str, bundle: Path, api_key: str, port: int,
                        logs_dir: Path, timeout_sec: int = 240) -> None:
    """Serve the model route from a container-local gateway on sandbox loopback.

    The bundle lands on the cell's own tmpfs (root-only); nothing is exposed
    outside the container and no host port is forwarded.
    """
    archive = f"{REMOTE}-gateway.tar.gz"
    await client.upload(sandbox, Path(bundle), archive)
    unpack = (NO_PROXY_PREFIX + "set -e; umask 077; "
              f"rm -rf {GATEWAY_REMOTE}; mkdir -m 700 {GATEWAY_REMOTE}; "
              f"(tar -xzf {archive} -C {GATEWAY_REMOTE} --no-same-owner 2>/dev/null || "
              f"tar -xzf {archive} -C {GATEWAY_REMOTE}); "
              f"rm -f {archive}; "
              f"chmod 700 {GATEWAY_REMOTE} {GATEWAY_REMOTE}/i18n {GATEWAY_REMOTE}/accounts; "
              f"find {GATEWAY_REMOTE} -type f -exec chmod 600 {{}} +; "
              f"find {GATEWAY_REMOTE} -type d -exec chmod 700 {{}} +")
    result = await client.exec(sandbox, unpack, timeout=120)
    if result.get("exitCode") != 0:
        raise RuntimeError("native gateway bundle could not be unpacked on the cell tmpfs")
    start = (NO_PROXY_PREFIX + f"cd {GATEWAY_REMOTE} && umask 077 && "
             f"QD_PROXY_USAGE_DIR={GATEWAY_REMOTE}/usage setsid nohup python3 -B qoder_proxy.py "
             f"--host 127.0.0.1 --port {port} --accounts-dir {GATEWAY_REMOTE}/accounts "
             f"--api-key {shlex.quote(api_key)} >{GATEWAY_REMOTE}/proxy.log 2>&1 </dev/null & "
             "echo gateway=started")
    result = await client.exec(sandbox, start, timeout=90)
    if result.get("exitCode") != 0:
        raise RuntimeError("native gateway process could not be started")
    ready = (NO_PROXY_PREFIX + "for i in $(seq 1 90); do "
             f"code=$(curl -s -o /dev/null -m 3 -w '%{{http_code}}' http://127.0.0.1:{port}/v1/models "
             f"-H {shlex.quote('Authorization: Bearer ' + api_key)}); "
             'if [ "$code" = "200" ]; then echo READY=200; exit 0; fi; sleep 2; done; '
             f"tail -c 1500 {GATEWAY_REMOTE}/proxy.log | "
             "sed -E 's/[A-Za-z0-9_.:{}+/=-]{40,}/<redacted>/g'; exit 1")
    result = await client.exec(sandbox, ready, timeout=timeout_sec)
    if result.get("exitCode") != 0:
        (logs_dir / "gateway.stderr.log").write_text(
            str(result.get("stdout") or "") + str(result.get("stderr") or ""), encoding="utf-8")
        raise RuntimeError(f"native gateway did not answer /v1/models on 127.0.0.1:{port}")


async def run_native_codex(*, client, sandbox, model: str, endpoint: str, api_key: str, prompt: str,
                           logs_dir: Path, timeout_sec: int, setup_timeout_sec: int,
                           gateway: dict | None = None) -> dict:
    logs_dir.mkdir(parents=True, exist_ok=True)
    started = time.monotonic()
    setup = await client.exec(sandbox, f"install -d -m 700 {shlex.quote(REMOTE)}", timeout=20)
    if setup.get("exitCode") != 0:
        raise RuntimeError("native Codex requires root-only sandbox tmpfs")
    if gateway:
        await start_gateway(client=client, sandbox=sandbox, bundle=Path(gateway["bundle"]),
                            api_key=api_key, port=int(gateway["port"]), logs_dir=logs_dir)
    await client.upload(sandbox, Path(__file__), f"{REMOTE}/launch.py")
    # Staging lives in a mode-0700 temporary directory and is removed after upload.
    with tempfile.TemporaryDirectory(prefix="spcb-native-") as staging:
        request_path = Path(staging) / "request.json"
        request_path.write_text(json.dumps({"model": model, "endpoint": endpoint, "api_key": api_key,
                                            "prompt": prompt, "timeout_sec": timeout_sec}), encoding="utf-8")
        await client.upload(sandbox, request_path, f"{REMOTE}/input.json")
    result = await client.exec(sandbox, f"python3 {REMOTE}/launch.py", timeout=timeout_sec + setup_timeout_sec)
    if result.get("exitCode") != 0:
        diagnostic = str(result.get("stderr") or result.get("stdout") or "").replace(api_key, "<redacted>")
        (logs_dir / "bootstrap.stderr.log").write_text(diagnostic, encoding="utf-8")
        raise RuntimeError("native Codex bootstrap failed; see bootstrap.stderr.log")
    receipt = json.loads(str(result["stdout"]).splitlines()[-1])
    (logs_dir / "runtime.json").write_text(json.dumps(receipt) + "\n", encoding="utf-8")
    for name in ("codex.stdout.jsonl", "codex.stderr.log"):
        await client.download(sandbox, f"{REMOTE}/{name}", logs_dir / name)
    usage, tools, error = read_events(logs_dir / "codex.stdout.jsonl")
    status = "timeout" if receipt["exit"] == 124 else "api_error" if receipt["exit"] or error else "complete"
    return {"status": status, "error": error or (f"Codex exited {receipt['exit']}" if receipt["exit"] else None),
            "framework": "codex-native", "agent_version": VERSION, "steps": sum(tools.values()),
            "tool_calls": sum(tools.values()), "native_tools": tools, "usage": usage,
            "wall_time_ms": round((time.monotonic() - started) * 1000)}


if __name__ == "__main__":
    container_main()
