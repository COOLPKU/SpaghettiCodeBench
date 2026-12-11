"""Minimal async TCloud Sandbox client, parameterized from a sandbox env file.

Endpoint and hygiene rules follow the tcloud-sandbox skill: bearer auth on every
request, no inherited proxy for sandbox traffic (``trust_env=False``), explicit
cluster labels, quota derived from task.toml, and reconciliation of create /
ready / destroy states with repeated observations.
"""
from __future__ import annotations

import asyncio
import json
import re
import shlex
import time
from pathlib import Path
from typing import Any
from urllib.parse import quote, urlsplit

import aiohttp

DEFAULT_NAMESPACE = "tcloud-sandbox-prod"


class TCloudError(RuntimeError):
    """Raised for any sandbox control-plane or exec failure."""


class TCloudClient:
    """Async client for the TCloud Sandbox OpenAPI."""

    def __init__(
        self,
        base_url: str,
        token: str,
        cluster: str,
        owner_list: list[str],
        *,
        timeout_seconds: float = 2400.0,
        connection_limit: int = 40,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.token = token
        self.cluster = cluster
        self.owner_list = owner_list
        self.timeout = aiohttp.ClientTimeout(total=timeout_seconds)
        self.connection_limit = connection_limit
        self.session: aiohttp.ClientSession | None = None

    @property
    def api_base(self) -> str:
        return f"{self.base_url}/api/external/tcloud-sandbox-platform/v1"

    async def __aenter__(self) -> "TCloudClient":
        self.session = aiohttp.ClientSession(
            timeout=self.timeout,
            trust_env=False,
            connector=aiohttp.TCPConnector(
                limit=self.connection_limit,
                limit_per_host=self.connection_limit,
                keepalive_timeout=30,
                force_close=False,
            ),
            headers={"Authorization": f"Bearer {self.token}"},
        )
        return self

    async def __aexit__(self, *_: Any) -> None:
        if self.session is not None:
            await self.session.close()
            self.session = None

    def _api_url(self, path: str) -> str:
        parsed = urlsplit(path)
        if parsed.scheme or parsed.netloc:
            if (parsed.scheme, parsed.netloc) != urlsplit(self.api_base)[:2]:
                raise TCloudError(f"TCloud returned a foreign URL: {path}")
            path = parsed.path
        prefix = "/api/external/tcloud-sandbox-platform/v1/"
        if path.startswith(prefix):
            path = path[len(prefix) - 1 :]
        return f"{self.api_base}/{path.lstrip('/')}"

    async def _request(
        self, method: str, path: str, payload: dict[str, Any] | None = None
    ) -> Any:
        if self.session is None:
            raise RuntimeError("client is not open")
        url = self._api_url(path)
        async with self.session.request(method, url, json=payload) as response:
            body = await response.text()
            if response.status >= 400:
                raise TCloudError(
                    f"{method} {path} HTTP {response.status}: {body[:500]}"
                )
            try:
                data = json.loads(body)
            except json.JSONDecodeError as exc:
                raise TCloudError(
                    f"{method} {path} returned non-JSON: {body[:500]}"
                ) from exc
        if isinstance(data, dict) and data.get("code") not in (0, None):
            raise TCloudError(
                f"{method} {path} API error {data.get('code')}: {data.get('message')}"
            )
        return data.get("result", data) if isinstance(data, dict) else data

    # ------------------------------------------------------------------ lifecycle
    async def list(self, page_size: int = 5000) -> list[dict[str, Any]]:
        page = await self._request(
            "GET", f"sandbox/list/?pageNo=1&pageSize={page_size}"
        )
        rows_key = next(
            (k for k in ("list", "items", "data") if isinstance(page.get(k), list)),
            None,
        )
        if rows_key is None:
            return []
        return list(page[rows_key])

    async def get(self, name: str, namespace: str = DEFAULT_NAMESPACE) -> Any:
        path = (
            f"sandbox/get/?name={quote(name, safe='')}"
            f"&namespace={quote(namespace, safe='')}"
        )
        return await self._request("GET", path)

    async def create(self, payload: dict[str, Any]) -> Any:
        return await self._request("POST", "sandbox/create/", payload)

    async def destroy(self, name: str) -> Any:
        return await self._request("POST", "sandbox/destroy/", {"name": name})

    async def exec(
        self,
        name: str,
        command: str,
        timeout: int = 600,
        *,
        response_timeout: float | None = None,
    ) -> dict[str, Any]:
        # A login shell re-runs /etc/profile, which REPLACES the image's ENV
        # PATH: the project venv (/opt/venv/bin) drops off, so a bare
        # `python` resolves to the base interpreter without the project's
        # dependencies. Six released evaluators call bare `python -m pytest`,
        # and agents run their own tooling the same way, so honour the image
        # environment exactly as built instead of a login shell.
        shell = f"bash -c {shlex.quote(command)}"
        client_wait = timeout + 90 if response_timeout is None else response_timeout
        try:
            result = await asyncio.wait_for(
                self._request(
                    "POST",
                    "sandbox/exec/sync/",
                    {
                        "name": name,
                        "language": "shell",
                        "input": shell,
                        "timeout": timeout,
                    },
                ),
                timeout=client_wait,
            )
        except asyncio.TimeoutError as exc:
            raise TCloudError(
                f"sandbox exec response timed out after {client_wait}s: {name}"
            ) from exc
        if not isinstance(result, dict):
            raise TCloudError(f"unexpected exec result: {result!r}")
        return result

    async def upload(self, name: str, local_path: Path, remote_path: str) -> None:
        if self.session is None:
            raise RuntimeError("client is not open")
        form = aiohttp.FormData()
        form.add_field("name", name)
        form.add_field("filePath", remote_path)
        with local_path.open("rb") as handle:
            form.add_field(
                "file",
                handle,
                filename=local_path.name,
                content_type="application/octet-stream",
            )
            async with self.session.post(
                f"{self.api_base}/sandbox/file/upload/", data=form
            ) as response:
                body = await response.text()
                if response.status >= 400:
                    raise TCloudError(
                        f"upload HTTP {response.status}: {body[:500]}"
                    )
                try:
                    data = json.loads(body)
                except json.JSONDecodeError as exc:
                    raise TCloudError(
                        f"upload returned non-JSON: {body[:500]}"
                    ) from exc
                if isinstance(data, dict) and data.get("code") not in (0, None):
                    raise TCloudError(
                        f"upload API error {data.get('code')}: {data.get('message')}"
                    )

    async def download(self, name: str, remote_path: str, local_path: Path) -> None:
        if self.session is None:
            raise RuntimeError("client is not open")
        payload = {"name": name, "filePath": remote_path}
        async with self.session.post(
            f"{self.api_base}/sandbox/file/download/", json=payload
        ) as response:
            body = await response.read()
            if response.status >= 400:
                raise TCloudError(
                    f"download HTTP {response.status}: "
                    f"{body[:500].decode('utf-8', errors='replace')}"
                )
            content_type = response.headers.get("Content-Type", "")
            if "application/json" in content_type:
                try:
                    data = json.loads(body)
                except json.JSONDecodeError:
                    data = None
                if isinstance(data, dict) and data.get("code") not in (0, None):
                    raise TCloudError(
                        f"download API error {data.get('code')}: {data.get('message')}"
                    )
            local_path.parent.mkdir(parents=True, exist_ok=True)
            local_path.write_bytes(body)

    # ------------------------------------------------------------------- helpers
    async def wait_ready(
        self,
        name: str,
        timeout_seconds: int,
        *,
        interval_seconds: float = 2.0,
        metadata_timeout: float = 60.0,
    ) -> dict[str, Any]:
        """Wait until the sandbox accepts an exec with exit code 0."""
        deadline = time.monotonic() + timeout_seconds
        attempts = 0
        last: str | None = None
        while time.monotonic() < deadline:
            attempts += 1
            try:
                result = await asyncio.wait_for(
                    self.exec(name, "true", timeout=30, response_timeout=45),
                    timeout=metadata_timeout,
                )
                if result.get("exitCode") == 0:
                    return result
                last = f"exec exitCode={result.get('exitCode')!r}"
            except Exception as exc:  # noqa: BLE001 - startup diagnostics
                last = f"exec {type(exc).__name__}: {exc}"
            await asyncio.sleep(interval_seconds)
        raise TCloudError(
            f"sandbox {name} not ready after {timeout_seconds}s "
            f"(attempts={attempts}, last={last})"
        )

    async def wait_destroyed(self, name: str, deadline_seconds: float = 120.0) -> bool:
        deadline = time.monotonic() + deadline_seconds
        while time.monotonic() < deadline:
            try:
                if name not in {row.get("name") for row in await self.list()}:
                    return True
            except Exception:  # noqa: BLE001 - transient list errors tolerated
                pass
            await asyncio.sleep(2)
        return False


def sandbox_names(rows: list[dict[str, Any]]) -> set[str]:
    names: set[str] = set()
    for row in rows:
        if isinstance(row, dict) and isinstance(row.get("name"), str):
            names.add(row["name"])
    return names


def parse_env_file(path: Path) -> dict[str, str]:
    """Parse a shell-style ``export KEY=value`` env file (comments ignored)."""
    env: dict[str, str] = {}
    for raw in Path(path).read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        match = re.match(r"(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)=(.*)$", line)
        if not match:
            continue
        value = match.group(2).strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"'}:
            value = value[1:-1]
        env[match.group(1)] = value
    return env
