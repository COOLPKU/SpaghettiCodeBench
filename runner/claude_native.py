"""Run native Claude Code inside an isolated benchmark task container.

The route terminates on sandbox loopback (Qoder gateway), so the model gateway
is started inside the cell by the shared ``codex_native.start_gateway`` helper;
Claude Code then talks to it over 127.0.0.1 with the Anthropic Messages wire
protocol. The 2.1.197 linux-x64 ELF is staged from the host cache (or fetched
from npm and sha512-verified) and uploaded gzip-compressed, then expanded to
755 inside the cell. Nothing is exposed outside the container.

The chain was qualified on 2026-12-04 in
evidence/route-probes/claude-native-20261204T150839Z: native Bash tool call,
response model Qwen3.8-Flash, final result success.
"""
from __future__ import annotations

import base64
import gzip
import hashlib
import http.client
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import shutil
import subprocess
import tarfile
import tempfile
import threading
import time
import uuid
from urllib.parse import urlsplit
from urllib.request import urlopen


VERSION = "2.1.197"
PACKAGE = (f"https://registry.npmjs.org/@anthropic-ai/claude-code-linux-x64/-/"
           f"claude-code-linux-x64-{VERSION}.tgz")
INTEGRITY = ("rIlKmrY0QMyHgPRX/MYWNj039vbypICvI9jVe3rs9Xy2RnNklySjyPxqh62QadznzoftEO23"
             "uYQ1tFePcQ//bg==")
HOST_CACHE = Path(__file__).resolve().parents[2] / ".cache/claude-native"
REMOTE = "/root/.spcb-claude"
HOME = "/tmp/claude-home"
MEMBERS = {"package/claude": "claude"}

ANTHROPIC_ENV = {
    "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1",
    "DISABLE_AUTOUPDATER": "1",
    "IS_SANDBOX": "1",
}


def host_binary() -> Path:
    """Local 755 binary; download-and-verify once when the cache is cold."""
    override = os.environ.get("SPCB_CLAUDE_BINARY")
    if override:
        path = Path(override)
        if not path.is_file():
            raise ValueError(f"SPCB_CLAUDE_BINARY is not a file: {path}")
        return path
    cached = HOST_CACHE / f"claude-{VERSION}"
    if cached.is_file():
        return cached
    HOST_CACHE.mkdir(parents=True, exist_ok=True)
    archive = HOST_CACHE / f"claude-{VERSION}.tgz"
    digest = hashlib.sha512()
    with urlopen(PACKAGE, timeout=120) as src, archive.open("wb") as dst:
        while chunk := src.read(1024 * 1024):
            digest.update(chunk)
            dst.write(chunk)
    if base64.b64encode(digest.digest()).decode() != INTEGRITY:
        archive.unlink()
        raise ValueError("Claude Code archive integrity mismatch")
    missing = dict(MEMBERS)
    with tempfile.TemporaryDirectory(prefix="spcb-claude-") as staging:
        with tarfile.open(archive, "r|gz") as tar:
            for member in tar:
                if member.name in missing and member.isfile():
                    target = Path(staging) / missing.pop(member.name)
                    with tar.extractfile(member) as src, target.open("wb") as dst:
                        shutil.copyfileobj(src, dst)
                    target.chmod(0o755)
        if missing:
            raise ValueError("Claude Code distribution is missing its binary")
        shutil.move(str(Path(staging) / "claude"), cached)
    archive.unlink()
    return cached


def host_archive() -> Path:
    """Gzip-compressed binary, rebuilt only when the cache is cold or stale."""
    binary = host_binary()
    archive = HOST_CACHE / f"claude-{VERSION}.gz"
    if archive.is_file() and archive.stat().st_mtime >= binary.stat().st_mtime:
        return archive
    temporary = archive.with_name(archive.name + ".tmp")
    with binary.open("rb") as src, gzip.open(temporary, "wb", compresslevel=6) as dst:
        shutil.copyfileobj(src, dst, 1024 * 1024)
    temporary.chmod(0o600)
    temporary.replace(archive)
    return archive


def base_url(endpoint: str) -> str:
    """Anthropic base URL from the OpenAI-style ``.../v1`` route endpoint."""
    url = urlsplit(endpoint)
    if not url.scheme or not url.netloc:
        raise ValueError("invalid model gateway URL")
    path = url.path.rstrip("/")
    if path.endswith("/v1"):
        path = path[:-3]
    return f"{url.scheme}://{url.netloc}{path}"


def _input_content(content, role: str) -> list[dict]:
    text_type = "output_text" if role == "assistant" else "input_text"
    if isinstance(content, str):
        return [{"type": text_type, "text": content}]
    parts = []
    for block in content if isinstance(content, list) else []:
        if not isinstance(block, dict):
            continue
        if block.get("type") == "text":
            parts.append({"type": text_type, "text": block.get("text", "")})
        elif block.get("type") == "image":
            source = block.get("source") or {}
            if source.get("type") == "base64":
                image_url = f"data:{source.get('media_type', 'image/png')};base64,{source.get('data', '')}"
            else:
                image_url = source.get("url", "")
            if image_url:
                parts.append({"type": "input_image", "image_url": image_url})
    return parts


def _tool_output(content) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for block in content:
            if isinstance(block, dict) and block.get("type") == "text":
                parts.append(block.get("text", ""))
            else:
                parts.append(json.dumps(block, ensure_ascii=False, separators=(",", ":")))
        return "\n".join(parts)
    return json.dumps(content, ensure_ascii=False, separators=(",", ":"))


def _anthropic_to_responses(request: dict) -> dict:
    """Translate one Anthropic Messages request to an OpenAI Responses body."""
    items = []
    for message in request.get("messages", []):
        role = message.get("role", "user")
        content = message.get("content")
        blocks = content if isinstance(content, list) else None
        if not blocks or not any(isinstance(block, dict) and block.get("type") in
                                 {"tool_use", "tool_result"} for block in blocks):
            parts = _input_content(content, role)
            if parts:
                items.append({"role": role, "content": parts})
            continue
        pending = []

        def flush() -> None:
            if pending:
                items.append({"role": role, "content": list(pending)})
                pending.clear()

        for block in blocks:
            if not isinstance(block, dict):
                continue
            kind = block.get("type")
            if kind == "text":
                pending.append({"type": "output_text" if role == "assistant" else "input_text",
                                "text": block.get("text", "")})
            elif kind == "tool_use":
                flush()
                items.append({"type": "function_call", "call_id": block.get("id", ""),
                              "name": block.get("name", ""),
                              "arguments": json.dumps(block.get("input") or {},
                                                      ensure_ascii=False, separators=(",", ":"))})
            elif kind == "tool_result":
                flush()
                items.append({"type": "function_call_output",
                              "call_id": block.get("tool_use_id", ""),
                              "output": _tool_output(block.get("content", ""))})
        flush()

    instructions = []
    for block in request.get("system", []):
        if isinstance(block, dict) and block.get("type") == "text":
            instructions.append(block.get("text", ""))
        elif isinstance(block, str):
            instructions.append(block)

    tools = []
    for tool in request.get("tools", []):
        if not isinstance(tool, dict) or not tool.get("name"):
            continue
        tools.append({"type": "function", "name": tool["name"],
                      "description": tool.get("description", ""),
                      "parameters": tool.get("input_schema") or
                      {"type": "object", "properties": {}},
                      "strict": False})

    payload = {"model": request["model"], "input": items, "tools": tools,
               "max_output_tokens": request.get("max_tokens", 32000),
               "store": False, "stream": False}
    if instructions:
        payload["instructions"] = "\n\n".join(instructions)
    effort = (request.get("output_config") or {}).get("effort")
    if effort in {"low", "high", "max"}:
        payload["reasoning"] = {"effort": effort}
    choice = request.get("tool_choice")
    if isinstance(choice, dict):
        kind = choice.get("type")
        if kind == "any":
            payload["tool_choice"] = "required"
        elif kind == "tool" and choice.get("name"):
            payload["tool_choice"] = {"type": "function", "name": choice["name"]}
        elif kind in {"auto", "none"}:
            payload["tool_choice"] = kind
    if isinstance(request.get("parallel_tool_calls"), bool):
        payload["parallel_tool_calls"] = request["parallel_tool_calls"]
    if isinstance(request.get("top_p"), (int, float)):
        payload["top_p"] = request["top_p"]
    return payload


def _responses_to_anthropic(response: dict, model: str) -> dict:
    """Translate one completed OpenAI Responses body to Anthropic Messages."""
    content = []
    for item in response.get("output", []):
        if not isinstance(item, dict):
            continue
        if item.get("type") == "message":
            for part in item.get("content", []):
                if isinstance(part, dict) and part.get("type") in {"output_text", "refusal"}:
                    text = part.get("text") or part.get("refusal") or ""
                    if text:
                        content.append({"type": "text", "text": text})
        elif item.get("type") == "function_call":
            arguments = item.get("arguments") or "{}"
            try:
                tool_input = json.loads(arguments)
            except (TypeError, ValueError):
                tool_input = {"__raw_arguments": arguments}
            if not isinstance(tool_input, dict):
                tool_input = {"value": tool_input}
            content.append({"type": "tool_use", "id": item.get("call_id") or item.get("id", ""),
                            "name": item.get("name", ""), "input": tool_input})
    if not content:
        content.append({"type": "text", "text": ""})

    stop_reason = "tool_use" if any(block["type"] == "tool_use" for block in content) else "end_turn"
    incomplete = response.get("incomplete_details") or {}
    if stop_reason == "end_turn" and incomplete.get("reason") == "max_output_tokens":
        stop_reason = "max_tokens"
    usage = response.get("usage") or {}
    cached = int((usage.get("input_tokens_details") or {}).get("cached_tokens") or 0)
    input_tokens = max(0, int(usage.get("input_tokens") or 0) - cached)
    response_id = str(response.get("id") or uuid.uuid4())
    if response_id.startswith("resp_"):
        response_id = "msg_" + response_id[5:]
    return {"id": response_id, "type": "message", "role": "assistant", "model": model,
            "content": content, "stop_reason": stop_reason, "stop_sequence": None,
            "usage": {"input_tokens": input_tokens,
                      "cache_creation_input_tokens": 0,
                      "cache_read_input_tokens": cached,
                      "output_tokens": int(usage.get("output_tokens") or 0)}}


def _anthropic_error(status: int, body: bytes) -> dict:
    message = "Upstream model gateway failed"
    try:
        document = json.loads(body)
        error = document.get("error") if isinstance(document, dict) else None
        if isinstance(error, dict) and error.get("message"):
            message = str(error["message"])[:1000]
        elif isinstance(document, dict) and document.get("message"):
            message = str(document["message"])[:1000]
    except (TypeError, ValueError):
        pass
    kind = ("rate_limit_error" if status == 429 else
            "authentication_error" if status in {401, 403} else
            "invalid_request_error" if status == 400 else "api_error")
    return {"type": "error", "error": {"type": kind, "message": message}}


def model_server(endpoint: str, key: str, model: str) -> ThreadingHTTPServer:
    """Expose an Anthropic Messages loopback route backed by OpenCode Responses.

    OpenCode's Anthropic translation currently corrupts tool results for
    ``subq-savant-1.4-free``. This proxy translates Claude Messages directly
    to the model's recommended Responses API and keeps credentials inside the
    task container.
    """
    url = urlsplit(endpoint)
    if url.scheme not in {"http", "https"} or not url.hostname or any(
            (url.username, url.password, url.query, url.fragment)):
        raise ValueError("invalid model gateway URL")
    connect = http.client.HTTPSConnection if url.scheme == "https" else http.client.HTTPConnection
    if not key:
        raise ValueError("empty model key")
    session = str(uuid.uuid4())
    upstream_path = url.path.rstrip("/")
    if not upstream_path.endswith("/responses"):
        upstream_path += "/responses"

    def call_upstream(payload: dict) -> tuple[int, dict, bytes]:
        body = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode()
        headers = {"Authorization": "Bearer " + key, "Content-Type": "application/json",
                   "User-Agent": "claude-code/2.1.197", "x-opencode-session": session}
        upstream = connect(url.hostname, url.port, timeout=7200)
        try:
            upstream.request("POST", upstream_path, body, headers)
            response = upstream.getresponse()
            return response.status, dict(response.getheaders()), response.read()
        finally:
            upstream.close()

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def send_json(self, status: int, payload: dict) -> None:
            body = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def send_event(self, name: str, payload: dict) -> None:
            self.wfile.write(f"event: {name}\ndata: "
                             f"{json.dumps(payload, ensure_ascii=False, separators=(',', ':'))}\n\n"
                             .encode())
            self.wfile.flush()

        def do_POST(self):
            path = urlsplit(self.path).path.rstrip("/")
            if path not in {"/v1/messages", "/v1/messages/count_tokens"}:
                self.send_error(404)
                return
            try:
                size = int(self.headers.get("Content-Length", "0"))
                if not 0 < size <= 16 * 1024 * 1024:
                    raise ValueError
                request = json.loads(self.rfile.read(size))
                if request.get("model") != model:
                    raise ValueError
            except (AttributeError, TypeError, ValueError):
                self.send_error(400, "Invalid benchmark model request")
                return
            if path.endswith("/count_tokens"):
                estimate = max(1, len(json.dumps(request, ensure_ascii=False,
                                                separators=(",", ":"))) // 4)
                self.send_json(200, {"input_tokens": estimate})
                return

            payload = _anthropic_to_responses(request)
            if not request.get("stream"):
                try:
                    status, _, body = call_upstream(payload)
                except OSError:
                    self.send_json(502, _anthropic_error(502, b"Upstream unavailable"))
                    return
                if status >= 300:
                    self.send_json(status, _anthropic_error(status, body))
                    return
                try:
                    response = json.loads(body)
                    if response.get("error"):
                        raise ValueError
                    message = _responses_to_anthropic(response, model)
                except (AttributeError, TypeError, ValueError):
                    self.send_json(502, _anthropic_error(502, body))
                    return
                self.send_json(200, message)
                return

            self.close_connection = True
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Cache-Control", "no-cache")
            self.send_header("Connection", "close")
            self.end_headers()
            self.wfile.write(b": opencode-responses-proxy\n\n")
            self.wfile.flush()
            result = {}
            finished = threading.Event()

            def worker() -> None:
                try:
                    result["value"] = call_upstream(payload)
                except Exception as error:  # surfaced as an Anthropic stream error
                    result["error"] = error
                finally:
                    finished.set()

            threading.Thread(target=worker, daemon=True).start()
            while not finished.wait(15):
                self.wfile.write(b": ping\n\n")
                self.wfile.flush()
            if "error" in result:
                self.send_event("error", _anthropic_error(502, b"Upstream unavailable"))
                return
            status, _, body = result["value"]
            if status >= 300:
                self.send_event("error", _anthropic_error(status, body))
                return
            try:
                response = json.loads(body)
                if response.get("error"):
                    raise ValueError
                message = _responses_to_anthropic(response, model)
            except (AttributeError, TypeError, ValueError):
                self.send_event("error", _anthropic_error(502, body))
                return

            self.send_event("message_start", {"type": "message_start", "message": {
                **message, "content": [], "stop_reason": None, "stop_sequence": None,
                "usage": {**message["usage"], "output_tokens": 0}}})
            for index, block in enumerate(message["content"]):
                if block["type"] == "text":
                    self.send_event("content_block_start", {
                        "type": "content_block_start", "index": index,
                        "content_block": {"type": "text", "text": ""}})
                    self.send_event("content_block_delta", {
                        "type": "content_block_delta", "index": index,
                        "delta": {"type": "text_delta", "text": block["text"]}})
                else:
                    self.send_event("content_block_start", {
                        "type": "content_block_start", "index": index,
                        "content_block": {"type": "tool_use", "id": block["id"],
                                          "name": block["name"], "input": {}}})
                    self.send_event("content_block_delta", {
                        "type": "content_block_delta", "index": index,
                        "delta": {"type": "input_json_delta", "partial_json": json.dumps(
                            block["input"], ensure_ascii=False, separators=(",", ":"))}})
                self.send_event("content_block_stop", {
                    "type": "content_block_stop", "index": index})
            self.send_event("message_delta", {
                "type": "message_delta",
                "delta": {"stop_reason": message["stop_reason"], "stop_sequence": None},
                "usage": {"output_tokens": message["usage"]["output_tokens"]}})
            self.send_event("message_stop", {"type": "message_stop"})

    return ThreadingHTTPServer(("127.0.0.1", 0), Handler)


def container_main() -> None:
    remote = Path(REMOTE)
    with (remote / "input.json").open(encoding="utf-8") as handle:
        (remote / "input.json").unlink()
        request = json.load(handle)
    claude = remote / "claude"
    if not claude.is_file():
        with gzip.open(remote / "claude.gz", "rb") as src, claude.open("wb") as dst:
            shutil.copyfileobj(src, dst)
        (remote / "claude.gz").unlink()
    claude.chmod(0o755)
    home = Path(HOME)
    home.mkdir(mode=0o700, exist_ok=True)
    prompt_path = remote / "prompt.md"
    prompt_path.write_text(request["prompt"], encoding="utf-8")
    prompt_path.chmod(0o600)
    model = request["model"]
    gateway = base_url(request["endpoint"])
    if (urlsplit(request["endpoint"]).hostname or "").endswith("opencode.ai"):
        server = model_server(request["endpoint"], request["api_key"], model)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        gateway = f"http://127.0.0.1:{server.server_port}"
    env = {**os.environ, **ANTHROPIC_ENV,
           "HOME": str(home),
           "ANTHROPIC_BASE_URL": gateway,
           "ANTHROPIC_AUTH_TOKEN": request["api_key"],
           "ANTHROPIC_MODEL": model,
           "ANTHROPIC_SMALL_FAST_MODEL": model}
    try:
        version = subprocess.run([str(claude), "--version"], env=env, timeout=60,
                                 capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        version = VERSION
    command = [str(claude), "-p", "--output-format", "stream-json", "--verbose",
               "--permission-mode", "bypassPermissions",
               "--max-turns", str(int(request["max_turns"]))]
    try:
        with (remote / "claude.stdout.jsonl").open("wb") as stdout, \
                (remote / "claude.stderr.log").open("wb") as stderr:
            if len(request["prompt"]) <= 100_000:
                # The canary used the positional prompt form.
                result = subprocess.run(command + [request["prompt"]], cwd="/app", env=env,
                                        stdout=stdout, stderr=stderr,
                                        timeout=request["timeout_sec"], check=False)
            else:
                with prompt_path.open("rb") as stdin:
                    result = subprocess.run(command, cwd="/app", env=env, stdin=stdin,
                                            stdout=stdout, stderr=stderr,
                                            timeout=request["timeout_sec"], check=False)
            code = result.returncode
    except subprocess.TimeoutExpired:
        code = 124
    print(json.dumps({"exit": code, "cwd": "/app", "uid": os.getuid(),
                      "version": version, "gateway": env["ANTHROPIC_BASE_URL"]}))


def read_stream(stdout: Path) -> tuple[dict, dict, str | None, dict]:
    """Aggregate the stream-json transcript: usage, tool calls, failure, meta."""
    usage = {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0,
             "reasoning_tokens": 0}
    tools: dict[str, int] = {}
    meta: dict = {"model": None, "num_turns": 0, "duration_ms": None,
                  "total_cost_usd": None}
    error = None
    completed = False
    prompt = completion = 0
    with stdout.open(encoding="utf-8", errors="replace") as stream:
        for line in stream:
            try:
                event = json.loads(line)
            except ValueError:
                continue
            kind = event.get("type")
            if kind == "system" and event.get("subtype") == "init":
                meta["model"] = event.get("model")
            elif kind == "assistant":
                message = event.get("message") or {}
                for block in message.get("content") or []:
                    if block.get("type") == "tool_use" and block.get("name"):
                        tools[block["name"]] = tools.get(block["name"], 0) + 1
                counts = message.get("usage") or {}
                if not completed:
                    prompt += (int(counts.get("input_tokens") or 0)
                               + int(counts.get("cache_creation_input_tokens") or 0)
                               + int(counts.get("cache_read_input_tokens") or 0))
                    completion += int(counts.get("output_tokens") or 0)
            elif kind == "result":
                completed = True
                if event.get("is_error"):
                    error = str(event.get("result") or event.get("subtype")
                                or "Claude turn failed")[:1000]
                counts = event.get("usage") or {}
                prompt = (int(counts.get("input_tokens") or 0)
                          + int(counts.get("cache_creation_input_tokens") or 0)
                          + int(counts.get("cache_read_input_tokens") or 0))
                completion = int(counts.get("output_tokens") or 0)
                meta["num_turns"] = event.get("num_turns") or 0
                meta["duration_ms"] = event.get("duration_ms")
                meta["total_cost_usd"] = event.get("total_cost_usd")
    usage["prompt_tokens"] = prompt
    usage["completion_tokens"] = completion
    usage["total_tokens"] = prompt + completion
    if not completed and error is None:
        error = "Claude emitted no result"
    return usage, tools, error, meta


async def run_native_claude(*, client, sandbox, model: str, endpoint: str, api_key: str, prompt: str,
                            logs_dir: Path, timeout_sec: int, setup_timeout_sec: int,
                            max_turns: int = 80, gateway: dict | None = None) -> dict:
    from codex_native import start_gateway  # host-only import; the cell runs this file alone
    logs_dir.mkdir(parents=True, exist_ok=True)
    started = time.monotonic()
    setup = await client.exec(sandbox, f"install -d -m 700 {REMOTE}", timeout=20)
    if setup.get("exitCode") != 0:
        raise RuntimeError("native Claude Code requires a root-only sandbox directory")
    if gateway:
        await start_gateway(client=client, sandbox=sandbox, bundle=Path(gateway["bundle"]),
                            api_key=api_key, port=int(gateway["port"]), logs_dir=logs_dir)
    archive = host_archive()
    await client.upload(sandbox, archive, f"{REMOTE}/claude.gz")
    await client.upload(sandbox, Path(__file__), f"{REMOTE}/launch.py")
    with tempfile.TemporaryDirectory(prefix="spcb-claude-native-") as staging:
        request_path = Path(staging) / "request.json"
        request_path.write_text(json.dumps({"model": model, "endpoint": endpoint,
                                            "api_key": api_key, "prompt": prompt,
                                            "timeout_sec": timeout_sec,
                                            "max_turns": max_turns}), encoding="utf-8")
        await client.upload(sandbox, request_path, f"{REMOTE}/input.json")
    result = await client.exec(sandbox, f"python3 {REMOTE}/launch.py",
                               timeout=timeout_sec + setup_timeout_sec)
    if result.get("exitCode") != 0:
        diagnostic = str(result.get("stderr") or result.get("stdout") or "").replace(
            api_key, "<redacted>")
        (logs_dir / "bootstrap.stderr.log").write_text(diagnostic, encoding="utf-8")
        raise RuntimeError("native Claude Code bootstrap failed; see bootstrap.stderr.log")
    receipt = json.loads(str(result["stdout"]).splitlines()[-1])
    (logs_dir / "runtime.json").write_text(json.dumps(receipt) + "\n", encoding="utf-8")
    for name in ("claude.stdout.jsonl", "claude.stderr.log"):
        await client.download(sandbox, f"{REMOTE}/{name}", logs_dir / name)
    usage, tools, error, meta = read_stream(logs_dir / "claude.stdout.jsonl")
    status = "timeout" if receipt["exit"] == 124 else "api_error" if receipt["exit"] or error else "complete"
    return {"status": status,
            "error": error or (f"Claude exited {receipt['exit']}" if receipt["exit"] else None),
            "framework": "claude-native", "agent_version": VERSION,
            "steps": sum(tools.values()), "tool_calls": sum(tools.values()),
            "native_tools": tools, "usage": usage,
            "primary_tool": bool(tools),
            "wall_time_ms": round((time.monotonic() - started) * 1000)}


if __name__ == "__main__":
    container_main()
