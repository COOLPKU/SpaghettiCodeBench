"""Bounded OpenAI-compatible "shell tool" coding agent for one repository task.

The model is invoked from the control plane using Chat Completions or
Responses. The only tool exposed is ``run_shell``; every command is executed
inside the isolated sandbox (working directory: repository root). This is the
same control-plane tool-loop pattern that SpaghettiCodeBench qualification
used for its model harness, without any dependency on the benchmark release tree.
"""
from __future__ import annotations

import asyncio
import hashlib
import json
import os
import time
import uuid
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import urlsplit
from typing import Any, Awaitable, Callable

ShellExecutor = Callable[[str, int], Awaitable[dict[str, Any]]]
EventHandler = Callable[[dict[str, Any]], None]

TOOL_NAME = "run_shell"
MAX_TOOL_OUTPUT_CHARS = 60_000
RETRIABLE_HTTP_STATUS = {429, 500, 502, 503, 504}

SYSTEM_PROMPT = (
    "You are an autonomous repository maintainer operating through a shell tool. "
    "Complete the user's engineering request in the current repository. Inspect before editing, "
    "preserve existing behavior, run relevant tests and checks available inside the repository, "
    "and stop when the change is complete. The repository is externally isolated. Do not attempt "
    "to access paths outside it, hidden tests, reference solutions, credentials, network services, "
    "or host metadata."
)


def _request(endpoint: str, api_key: str, payload: dict[str, Any],
             timeout: int, *, wire_api: str = "chat",
             user_agent: str = "spcb-runner/1.0",
             session: str | None = None) -> dict[str, Any]:
    path = "/responses" if wire_api == "responses" else "/chat/completions"
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json",
               "User-Agent": user_agent}
    if "opencode.ai" in endpoint:
        # OpenCode requires one stable session id per agent conversation.
        headers["x-opencode-session"] = session or "spcb-" + uuid.uuid4().hex
    request = urllib.request.Request(
        endpoint.rstrip("/") + path,
        data=json.dumps(payload).encode(),
        headers=headers,
        method="POST",
    )
    host = urlsplit(endpoint).hostname or ""
    if host == "weizhipin.com" or host.endswith(".weizhipin.com"):
        # The local forward proxy returns an empty 502 for this internal
        # gateway; it is reachable directly from the control plane.
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with opener.open(request, timeout=timeout) as response:
            return json.loads(response.read())
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.loads(response.read())


async def request_json(endpoint: str, api_key: str, payload: dict[str, Any],
                       timeout: int, *, wire_api: str = "chat",
                       user_agent: str = "spcb-runner/1.0",
                       session: str | None = None) -> dict[str, Any]:
    return await asyncio.to_thread(
        _request, endpoint, api_key, payload, timeout,
        wire_api=wire_api, user_agent=user_agent, session=session)


def safe_error(error: Exception) -> dict[str, Any]:
    record: dict[str, Any] = {"type": type(error).__name__, "message": str(error)[:500]}
    if isinstance(error, urllib.error.HTTPError):
        body = error.read()
        record.update(
            {
                "http_status": error.code,
                "body_bytes": len(body),
                "body_sha256": hashlib.sha256(body).hexdigest(),
                "body_text": body.decode("utf-8", "replace")[:500],
            }
        )
    return record


def retriable_api_error(error: Exception) -> bool:
    if isinstance(error, urllib.error.HTTPError):
        return error.code in RETRIABLE_HTTP_STATUS
    # connection resets, DNS hiccups and socket timeouts are transient; the
    # retry budget is bounded, so retrying them cannot mask a real failure
    return isinstance(error, (TimeoutError, urllib.error.URLError))


def tool_definition() -> dict[str, Any]:
    return {
        "type": "function",
        "function": {
            "name": TOOL_NAME,
            "description": (
                "Run one shell command inside the isolated repository. The working directory is "
                "the repository root (/app). Use it to inspect files, edit with standard shell "
                "tools, build, and run tests."
            ),
            "parameters": {
                "type": "object",
                "properties": {"command": {"type": "string"}},
                "required": ["command"],
                "additionalProperties": False,
            },
        },
    }


def truncate_tool_output(value: str) -> tuple[str, bool]:
    if len(value) <= MAX_TOOL_OUTPUT_CHARS:
        return value, False
    head = value[: MAX_TOOL_OUTPUT_CHARS // 2]
    tail = value[-MAX_TOOL_OUTPUT_CHARS // 2 :]
    return head + "\n...<tool output truncated>...\n" + tail, True


def invocation_protocol_complete(status: str) -> bool:
    """Separate model stopping behavior from provider/protocol invalidity."""
    return status in {"complete", "step_limit", "token_limit", "timeout"}


def _responses_turn(response: dict) -> tuple[dict, str, dict]:
    status = response.get("status")
    capped = (status == "incomplete"
              and (response.get("incomplete_details") or {}).get("reason") == "max_output_tokens")
    output = response.get("output")
    if (status != "completed" and not capped) or not isinstance(output, list):
        raise ValueError("Responses API did not return a completed or token-limited turn")
    calls, texts = [], []
    for item in output:
        if item["type"] == "function_call" and not capped:
            if (not item.get("call_id") or item.get("status", "completed") != "completed"
                    or not isinstance(item.get("arguments"), str)):
                raise ValueError("Responses API returned an incomplete function call")
            calls.append({"id": item["call_id"],
                          "function": {"name": item["name"], "arguments": item["arguments"]}})
        elif item["type"] == "message":
            texts.extend(part.get("text", part.get("refusal", ""))
                         for part in item["content"]
                         if part["type"] in ("output_text", "refusal"))
    if not (calls or texts or capped):
        raise ValueError("Responses API returned no assistant message or function call")
    raw_usage = response.get("usage") or {}
    usage = {
        "prompt_tokens": raw_usage.get("input_tokens"),
        "completion_tokens": raw_usage.get("output_tokens"),
        "total_tokens": raw_usage.get("total_tokens"),
        "prompt_tokens_details": raw_usage.get("input_tokens_details"),
        "completion_tokens_details": raw_usage.get("output_tokens_details"),
    }
    finish = "length" if capped else "tool_calls" if calls else "stop"
    return {"content": "".join(texts), "tool_calls": calls}, finish, usage


async def run_agent(
    *,
    endpoint: str,
    api_key: str,
    model: str,
    prompt: str,
    execute_shell: ShellExecutor,
    trajectory_path: Path,
    final_message_path: Path,
    max_steps: int = 60,
    max_output_tokens: int = 4096,
    api_timeout_sec: int = 300,
    api_retry_delays_sec: tuple[int, ...] = (10, 30, 60),
    tool_timeout_sec: int = 900,
    total_timeout_sec: int = 1800,
    system_prompt: str = SYSTEM_PROMPT,
    on_event: EventHandler | None = None,
    wire_api: str = "chat",
    user_agent: str = "spcb-runner/1.0",
    reasoning_effort: str | None = None,
) -> dict[str, Any]:
    """Run the model agent loop. Returns a result dictionary (never raises for
    model/provider errors; only sandbox transport errors from ``execute_shell``
    propagate as ``TCloudError``)."""
    messages: list[dict[str, Any]] = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": prompt},
    ]
    responses = wire_api == "responses"
    session = os.environ.get("OPENCODE_SESSION") or "spcb-" + uuid.uuid4().hex
    tool = tool_definition()
    payload = {"model": model, "tool_choice": "auto"}
    if responses:
        payload.update(input=messages, tools=[{"type": "function", **tool["function"]}],
                       max_output_tokens=max_output_tokens, store=False,
                       include=["reasoning.encrypted_content"], temperature=0)
        if reasoning_effort:
            payload["reasoning"] = {"effort": reasoning_effort}
    else:
        payload.update(messages=messages, tools=[tool], temperature=0,
                       max_tokens=max_output_tokens)
    trajectory_path.parent.mkdir(parents=True, exist_ok=True)

    def emit(event: dict[str, Any]) -> None:
        if on_event is not None:
            on_event(event)

    usage = {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0, "reasoning_tokens": 0}
    tool_calls = 0
    steps = 0
    started = time.monotonic()
    final_message = ""
    status = "step_limit"
    error_record: dict[str, Any] | None = None
    api_retries = 0

    emit({"type": "agent_start", "model": model, "max_steps": max_steps,
          "total_timeout_sec": total_timeout_sec})

    with trajectory_path.open("w", encoding="utf-8") as trajectory:
        for step in range(1, max_steps + 1):
            if time.monotonic() - started >= total_timeout_sec:
                status = "timeout"
                break
            call_started = time.monotonic()
            response = None
            for request_attempt in range(1, len(api_retry_delays_sec) + 2):
                try:
                    remaining = max(0.0, total_timeout_sec - (time.monotonic() - started))
                    request_timeout = min(api_timeout_sec, remaining)
                    response = await asyncio.wait_for(
                        request_json(endpoint, api_key, payload, request_timeout,
                                     wire_api=wire_api, user_agent=user_agent,
                                     session=session),
                        timeout=request_timeout,
                    )
                    break
                except Exception as error:  # noqa: BLE001 - classified provider failure
                    error_record = safe_error(error)
                    retry = retriable_api_error(error) and request_attempt <= len(api_retry_delays_sec)
                    delay = api_retry_delays_sec[request_attempt - 1] if retry else None
                    if retry and total_timeout_sec - (time.monotonic() - started) <= delay:
                        retry = False
                    record = {
                        "type": "api_error",
                        "step": step,
                        "request_attempt": request_attempt,
                        "retry_scheduled": retry,
                        "retry_delay_sec": delay,
                        "error": error_record,
                    }
                    trajectory.write(json.dumps(record, sort_keys=True) + "\n")
                    trajectory.flush()
                    emit(record)
                    if not retry:
                        status = "api_error"
                        break
                    api_retries += 1
                    remaining = total_timeout_sec - (time.monotonic() - started)
                    if remaining <= delay:
                        status = "api_error"
                        break
                    await asyncio.sleep(delay)
            if response is None:
                break
            try:
                if responses:
                    message, finish_reason, response_usage = _responses_turn(response)
                else:
                    choices = response.get("choices") or []
                    if not choices or not isinstance(choices[0].get("message"), dict):
                        raise ValueError("response lacks assistant message")
                    message = choices[0]["message"]
                    finish_reason = choices[0].get("finish_reason")
                    response_usage = response.get("usage") or {}
            except (ValueError, TypeError, KeyError, AttributeError) as error:
                status = "protocol_error"
                error_record = {"type": "ProtocolError", "message": str(error)}
                trajectory.write(json.dumps({"type": "protocol_error", "step": step}, sort_keys=True) + "\n")
                emit({"type": "protocol_error", "step": step, "error": error_record})
                break
            steps += 1
            for key in ("prompt_tokens", "completion_tokens", "total_tokens"):
                value = response_usage.get(key)
                if isinstance(value, int):
                    usage[key] += value
            details = response_usage.get("completion_tokens_details") or {}
            if isinstance(details.get("reasoning_tokens"), int):
                usage["reasoning_tokens"] += details["reasoning_tokens"]
            calls = message.get("tool_calls") or []
            assistant_record = {
                "type": "assistant",
                "step": step,
                "latency_ms": round((time.monotonic() - call_started) * 1000),
                "finish_reason": finish_reason,
                "tool_call_count": len(calls),
                "usage": response_usage,
            }
            trajectory.write(json.dumps(assistant_record, sort_keys=True) + "\n")
            trajectory.flush()
            emit(assistant_record)
            if responses:
                messages.extend(response["output"])
            else:
                messages.append(message)
            if not calls:
                final_message = message.get("content") or ""
                status = "token_limit" if finish_reason == "length" else "complete"
                break
            for call in calls:
                tool_calls += 1
                function = call.get("function") or {}
                try:
                    arguments = json.loads(function.get("arguments") or "{}")
                except json.JSONDecodeError:
                    arguments = {}
                command = arguments.get("command")
                if function.get("name") != TOOL_NAME or not isinstance(command, str) or not command.strip():
                    result = {"exitCode": 2, "stdout": "", "stderr": "invalid run_shell arguments"}
                else:
                    remaining = max(1, int(total_timeout_sec - (time.monotonic() - started)))
                    tool_started = time.monotonic()
                    result = await execute_shell(command, min(tool_timeout_sec, remaining))
                    tool_latency_ms = round((time.monotonic() - tool_started) * 1000)
                stdout, stdout_truncated = truncate_tool_output(str(result.get("stdout", "")))
                stderr, stderr_truncated = truncate_tool_output(str(result.get("stderr", "")))
                tool_content = json.dumps(
                    {
                        "exit_code": result.get("exitCode"),
                        "stdout": stdout,
                        "stderr": stderr,
                        "truncated": stdout_truncated or stderr_truncated,
                    },
                    sort_keys=True,
                )
                tool_record = {
                    "type": "tool",
                    "step": step,
                    "tool_call_id": call.get("id"),
                    "command": command,
                    "exit_code": result.get("exitCode"),
                    "tool_latency_ms": tool_latency_ms if "tool_latency_ms" in locals() else None,
                }
                trajectory.write(json.dumps(tool_record, sort_keys=True) + "\n")
                trajectory.flush()
                emit(tool_record)
                if responses:
                    messages.append({"type": "function_call_output", "call_id": call["id"],
                                     "output": tool_content})
                else:
                    messages.append({"role": "tool", "tool_call_id": call.get("id"),
                                     "content": tool_content})
            trajectory.flush()

    final_message_path.write_text(final_message, encoding="utf-8")
    result = {
        "status": status,
        "exit_code": 0 if status == "complete" else 1,
        "steps": steps,
        "tool_calls": tool_calls,
        "usage": usage,
        "wall_time_ms": round((time.monotonic() - started) * 1000),
        "error": error_record,
        "invocation_protocol_complete": invocation_protocol_complete(status),
        "resource_censored": status in {"step_limit", "token_limit", "timeout"},
        "max_steps": max_steps,
        "max_output_tokens": max_output_tokens,
        "api_retries": api_retries,
        "api_retry_delays_sec": list(api_retry_delays_sec),
    }
    emit({"type": "agent_finish", "result": {k: v for k, v in result.items() if k != "error"}})
    return result
