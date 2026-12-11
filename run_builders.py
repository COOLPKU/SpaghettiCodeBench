#!/usr/bin/env python3
"""Validate, declare, or run v7 builder trajectories through the shared v4 engine."""
from __future__ import annotations

import argparse
import asyncio
import atexit
import hashlib
import io
import json
import os
from pathlib import Path
import re
import shutil
import signal
import sys
import tarfile
import tempfile
from urllib.parse import quote, urlsplit, urlunsplit

ROOT = Path(__file__).resolve().parent
ENGINE_ROOT = ROOT / "runner"
if not ENGINE_ROOT.is_dir():
    ENGINE_ROOT = ROOT.parent / "SpaghettiCodeBench-v4" / "runner"
sys.path.insert(0, str(ENGINE_ROOT))
import full_protocol as engine  # noqa: E402
from codex_native import VERSION as NATIVE_CODEX_VERSION  # noqa: E402
from claude_native import VERSION as NATIVE_CLAUDE_VERSION  # noqa: E402

TASKS = ROOT / "tasks.json"
RELEASE = ROOT / "release.json"
FUTURE_PROOF = ROOT / "evidence" / "future_qualification.json"
RUNTIME_PROOFS = ROOT / "evidence" / "runtime"
BINDING = ROOT / "binding.json"
SECRETS = Path(os.environ.get("SPCB_SECRETS", ROOT / ".secrets"))
CODEX_MODEL = "gpt-6.2-sol"
POOL_MODEL = os.environ.get("SPCB_POOL_MODEL", CODEX_MODEL)
CODEX_USER_AGENT = "omp"
# Qwen is routed through the muses gateway and is used as a future maintainer
# only; it is intentionally not part of ALL_MODELS (builder roster).
QWEN_MODEL = "bailian/qwen3.8-max"
MODELS = ("tokenhub/deepseek-v4-flash-0731", "zhipu/glm-5.3-flash")
ALL_MODELS = (*MODELS, CODEX_MODEL)
KEY_POOL = tuple(
    name for name in os.environ.get(
        "SPCB_KEY_POOL",
        "gpt_api_env.sh,gpt_api_tmp_env.sh,gpt_api_tmp_2_env.sh,"
        "gpt_api_tmp_3_env.sh,gpt_api_tmp_4_env.sh,linapi.sh",
    ).split(",") if name.strip()
)
KEY_CONCURRENCY = tuple(
    int(value) for value in os.environ.get(
        "SPCB_KEY_CONCURRENCY",
        ",".join("5" if name == "linapi.sh" else "1" for name in KEY_POOL),
    ).split(",") if value.strip()
)
if len(KEY_POOL) != len(KEY_CONCURRENCY):
    raise ValueError("SPCB_KEY_POOL and SPCB_KEY_CONCURRENCY lengths differ")
REFACTOR_REMINDER = (
    "\n\nPeriodic refactoring reminder. Before implementing the next requirement, "
    "inspect code changed since the previous checkpoint. Refactor only to reduce "
    "duplication or clarify existing responsibilities. Preserve every published "
    "behavior and public interface. Do not add features or change tests. Run the "
    "available prefix tests after refactoring, then implement the current round's "
    "requested behavior.\n"
)
# Routes that terminate on sandbox loopback (for example the Qoder hub) need the
# model gateway inside the cell itself: the cell uploads a minimal gateway
# bundle to its own tmpfs and talks to it over 127.0.0.1. No host tunnel and no
# host port forwarding is involved. The source directory is opt-in.
NATIVE_GATEWAY_HUB = os.environ.get("SPCB_NATIVE_GATEWAY", "")
_NATIVE_GATEWAY_BUNDLE: Path | None = None
LOOPBACK_HOSTS = {"127.0.0.1", "localhost", "::1"}


def load_json(path: Path) -> dict:
    if not path.is_file():
        raise ValueError(f"missing prerequisite: {path.relative_to(ROOT)}")
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"cannot read prerequisite {path.relative_to(ROOT)}: {exc}") from exc
    if not isinstance(value, dict):
        raise ValueError(f"expected a JSON object in {path.relative_to(ROOT)}")
    return value

def validate_binding(families: list[dict]) -> None:
    doc = load_json(BINDING)
    rows = doc.get("tasks")
    if not isinstance(rows, list):
        raise ValueError("binding.json must contain a tasks list")
    bindings = {}
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("each binding.json tasks entry must be an object")
        task_id, family, image = row.get("task_id"), row.get("family"), row.get("runtime_image")
        if not isinstance(task_id, str) or not task_id or not isinstance(family, str) or not family:
            raise ValueError("each binding row requires task_id and family")
        if image is not None and (not isinstance(image, str) or not image):
            raise ValueError(f"{task_id}: runtime_image must be a nonempty string or explicitly unbound")
        if image is None and row.get("status") != "unbound":
            raise ValueError(f"{task_id}: absent runtime image must be explicitly unbound")
        if task_id in bindings:
            raise ValueError(f"duplicate binding task_id: {task_id}")
        bindings[task_id] = (family, image)
    expected_ids = {family["id"] for family in families}
    if set(bindings) != expected_ids:
        raise ValueError("binding.json task roster does not exactly match tasks.json")
    for family in families:
        task_id = family["id"]
        if bindings[task_id] != (family["family"], family.get("runtime_image")):
            raise ValueError(f"binding.json task_id/family/runtime_image mismatch for {task_id}")


def digest(path: Path) -> str:
    ignored_parts = {"__pycache__", ".pytest_cache", ".git"}
    ignored_suffixes = {".pyc", ".pyo"}
    h = hashlib.sha256()
    for item in sorted(path.rglob("*")):
        relative = item.relative_to(path)
        if (not item.is_file() or ignored_parts.intersection(relative.parts)
                or any(part.endswith(".egg-info") for part in relative.parts)
                or item.suffix in ignored_suffixes):
            continue
        rel = relative.as_posix().encode()
        h.update(len(rel).to_bytes(8, "big")); h.update(rel)
        data = item.read_bytes()
        h.update(len(data).to_bytes(8, "big")); h.update(data)
    return h.hexdigest()


def registry() -> tuple[dict, list[dict]]:
    doc = load_json(TASKS)
    if doc.get("schema_version") != "spaghetticodebench.package_registry.v1" or doc.get("release") != "draft":
        raise ValueError("tasks.json must declare schema_version spaghetticodebench.package_registry.v1 and release draft")
    families = doc.get("families")
    expected_count = doc.get("expected_family_count", len(families) if isinstance(families, list) else 0)
    if not isinstance(families, list) or not families or len(families) != expected_count:
        raise ValueError("tasks.json family roster differs from expected_family_count")
    names, ids = set(), set()
    for family in families:
        if not isinstance(family, dict):
            raise ValueError("each tasks.json family entry must be an object")
        name, task_id = family.get("family"), family.get("id")
        if not isinstance(name, str) or not name or not isinstance(task_id, str) or not task_id:
            raise ValueError("each family entry needs nonempty family and id strings")
        if name in names or task_id in ids:
            raise ValueError(f"duplicate family name or package id: {name} / {task_id}")
        names.add(name); ids.add(task_id)
        if family.get("rounds") != 41 or family.get("test_kind") not in {"pytest", "python", "shell", "go"}:
            raise ValueError(f"{task_id}: rounds=41 and supported test_kind required")
        image = family.get("runtime_image")
        if not image and family.get("runtime_status") != "unbound":
            raise ValueError(f"{task_id}: absent runtime image must be explicitly unbound")
        if family.get("preflight_kind") not in {"pytest", "python", "shell"}:
            raise ValueError(f"{task_id}: preflight_kind must be pytest, python, or shell")
        preflight = family.get("preflight")
        if not isinstance(preflight, str) or not preflight:
            raise ValueError(f"{task_id}: registry must declare the R0 preflight path")
        if Path(task_id).name != task_id:
            raise ValueError(f"{task_id}: id must be the package-directory basename")
        steps = family.get("steps")
        if not isinstance(steps, list) or len(steps) != 41:
            raise ValueError(f"{task_id}: registry must list 41 round instructions")
        for number, step in enumerate(steps, 1):
            if not isinstance(step, dict) or step.get("round") != number or not isinstance(step.get("instruction"), str):
                raise ValueError(f"{task_id}: steps must be ordered round/instruction records 1..41")
    return doc, families


def app_path(family: dict) -> Path:
    package = ROOT / "harbor" / "builder_tasks" / family["id"]
    for candidate in (package / "environment" / "app", package / "app"):
        if candidate.is_dir():
            return candidate
    raise ValueError(f"{family['id']}: missing app scaffold")


def package_identity(family: dict) -> str:
    task_id = family["id"]
    package = ROOT / "harbor" / "builder_tasks" / task_id
    tests = package / "tests"
    acceptance = tests / "acceptance"
    preflight = (package / family["preflight"]).resolve()
    required = [package / "task.toml", app_path(family), acceptance, preflight]
    acceptance_files = [path for path in acceptance.iterdir() if path.is_file()] if acceptance.is_dir() else []
    if package.resolve() not in preflight.parents or not preflight.is_file():
        raise ValueError(f"{task_id}: missing or invalid R0 preflight {family['preflight']}")
    if family["test_kind"] == "pytest":
        has_acceptance = any(path.name.startswith("test") and path.suffix == ".py" for path in acceptance_files)
    elif family["test_kind"] == "python":
        has_acceptance = (acceptance / "canonical41.py").is_file()
    else:
        has_acceptance = bool(acceptance_files)
    if not has_acceptance:
        raise ValueError(f"{task_id}: missing full-sequence tests/acceptance runner")
    round_dirs = {}
    for path in (tests / "rounds").glob("round-*"):
        try:
            round_dirs[int(path.name.removeprefix("round-"))] = path
        except ValueError:
            continue
    if family["test_kind"] == "go" and not (tests / "run_public.sh").is_file():
        raise ValueError(f"{task_id}: go test_kind requires tests/run_public.sh")
    for step in family["steps"]:
        number = step["round"]
        round_dir = round_dirs.get(number)
        instruction = (ROOT / step["instruction"]).resolve()
        if not instruction.is_file() or package.resolve() not in instruction.parents:
            raise ValueError(f"{task_id}: invalid or missing round {number} instruction: {step['instruction']}")
        if round_dir is None:
            raise ValueError(f"{task_id}: missing tests/rounds/round-{number:02d}")
        names = {path.name for path in round_dir.iterdir() if path.is_file()}
        if family["test_kind"] in {"pytest", "python"}:
            has_test = any(name.startswith("test") and name.endswith(".py") for name in names)
        elif family["test_kind"] == "go":
            has_test = "public.sh" in names
        else:
            has_test = bool({"test.sh", "public.sh"} & names)
        if not has_test:
            raise ValueError(f"{task_id}: missing {family['test_kind']} public test for round {number}")
        required.append(round_dir)
    missing = [path for path in required if not path.exists()]
    if missing:
        raise ValueError(f"{task_id}: incomplete package; missing {missing[0].relative_to(ROOT)}")
    toml = engine.base.toml_load(package / "task.toml")
    environment = toml.get("environment") or {}
    image = environment.get("docker_image")
    if image and image != family["runtime_image"]:
        raise ValueError(f"{task_id}: registry runtime_image differs from task.toml environment.docker_image")
    if not all(key in environment for key in ("cpus", "memory_mb", "storage_mb")):
        raise ValueError(f"{task_id}: task.toml environment lacks resource quota fields")
    return hashlib.sha256((json.dumps(family, sort_keys=True, separators=(",", ":")) + digest(package)).encode()).hexdigest()


def validate_inputs() -> tuple[dict, list[dict], dict[str, str]]:
    doc, families = registry()
    identities = {row["id"]: package_identity(row) for row in families}
    validate_binding(families)
    return doc, families, identities


def selected_families(families: list[dict], names: list[str] | None) -> list[dict]:
    if not names:
        return families
    wanted = set(names)
    selected = [row for row in families if row["family"] in wanted or row["id"] in wanted]
    found = {value for row in selected for value in (row["family"], row["id"])}
    unknown = wanted - found
    if unknown or not selected:
        raise ValueError(f"unknown family selection: {sorted(unknown)}")
    if len(names) != len(wanted) or len(selected) != len(wanted):
        raise ValueError("--family must not repeat a family or package id")
    return selected


def selected_models(names: list[str] | None) -> tuple[str, ...]:
    if not names:
        return MODELS
    if len(names) != len(set(names)):
        raise ValueError("--model must not repeat a model id")
    return tuple(names)


def model_api_env(pairs: list[str] | None) -> dict[str, Path]:
    """MODEL=FILE routes for models that do not use the default API env file."""
    routes = {}
    for pair in pairs or []:
        model, _, path = pair.partition("=")
        if not model or not path:
            raise ValueError(f"--model-api-env expects MODEL=FILE, got {pair!r}")
        route = Path(path)
        if not route.is_file():
            raise ValueError(f"model API env file not found: {route}")
        routes[model] = route
    return routes


def native_gateway_port(runtime: dict, model: str) -> int | None:
    """Loopback port of a route that must be served from inside the cell."""
    if not NATIVE_GATEWAY_HUB:
        return None
    url = urlsplit(runtime["model_runtime"][model]["endpoint"])
    if url.hostname not in LOOPBACK_HOSTS:
        return None
    return url.port or 80


def native_gateway_bundle() -> Path:
    """Minimal gateway bundle staged once per process, mode-0600/0700, outside the run tree."""
    global _NATIVE_GATEWAY_BUNDLE
    if _NATIVE_GATEWAY_BUNDLE is not None and _NATIVE_GATEWAY_BUNDLE.is_file():
        return _NATIVE_GATEWAY_BUNDLE
    hub = Path(NATIVE_GATEWAY_HUB)
    if not hub.is_dir():
        raise ValueError(f"SPCB_NATIVE_GATEWAY is not a directory: {hub}")
    staging = Path(tempfile.mkdtemp(prefix="spcb-native-gateway-"))
    atexit.register(shutil.rmtree, staging, True)
    archive = staging / "gateway.tar.gz"

    def add(handle: tarfile.TarFile, path: Path, name: str, mode: int) -> None:
        info = tarfile.TarInfo(name)
        info.mode = mode
        info.uid = info.gid = 0
        info.uname = info.gname = "root"
        if path.is_dir():
            info.type = tarfile.DIRTYPE
            handle.addfile(info)
            for child in sorted(path.iterdir()):
                if child.name in {"__pycache__", "logs", "usage"} or child.name.endswith(".tmp"):
                    continue
                if not (child.is_file() or child.is_dir()):
                    continue
                try:
                    add(handle, child, f"{name}/{child.name}", 0o600 if child.is_file() else 0o700)
                except FileNotFoundError:  # account rotation replaced the file mid-read
                    continue
            return
        try:
            data = path.read_bytes()
        except FileNotFoundError:
            return
        info.size = len(data)
        handle.addfile(info, fileobj=io.BytesIO(data))

    with tarfile.open(archive, "w:gz") as handle:
        for path in sorted(hub.glob("qoder_*.py")):
            add(handle, path, path.name, 0o600)
        for name in ("baseprompt.json", "qoder_catalog_cn.json", "dashboard.html"):
            add(handle, hub / name, name, 0o600)
        add(handle, hub / "i18n", "i18n", 0o700)
        add(handle, hub / "accounts", "accounts", 0o700)
    archive.chmod(0o600)
    _NATIVE_GATEWAY_BUNDLE = archive
    return archive


def native_gateway_spec(runtime: dict, model: str) -> dict | None:
    port = native_gateway_port(runtime, model)
    if port is None:
        return None
    return {"bundle": str(native_gateway_bundle()), "port": port}


def attach_key_pool(runtime: dict) -> list[str]:
    route = runtime.get("model_runtime", {}).get(POOL_MODEL)
    if route is None:
        return []
    pool = []
    for name in KEY_POOL:
        path = SECRETS / name
        env = engine.parse_env_file(path)
        key = env.get("API_KEY") or env.get("OPENAI_API_KEY")
        endpoint = env.get("MODEL_BASE_URL") or env.get("OPENAI_BASE_URL")
        if not key or not endpoint:
            raise ValueError(f"incomplete GPT key pool entry: {name}")
        pool.append({"source": name, "endpoint": endpoint, "api_key": key})
    route["api_keys"] = pool
    route["api_key"] = pool[0]["api_key"]
    return list(KEY_POOL)


def validate(pilot: bool = False, family_names: list[str] | None = None) -> tuple[dict, dict[str, str]]:
    doc, families, identities = validate_inputs()
    proof_families = selected_families(families, family_names)
    registry_sha = hashlib.sha256(TASKS.read_bytes()).hexdigest()

    # Public task package: missing external artefacts are reported, not fatal.
    # Bind images with bind_images.py and run --stage preflight to clear them.
    unbound = [family["id"] for family in proof_families if not family.get("runtime_image")]
    if unbound:
        print("warning: runtime images unbound for " + ", ".join(unbound)
              + "; build harbor/builder_tasks/<id>/environment/Dockerfile and run bind_images.py"
              + " before --stage run", file=sys.stderr)
    stale = []
    for family in proof_families:
        path = ROOT / "evidence" / "preflight" / family["id"] / "result.json"
        if not path.is_file():
            stale.append(family["id"])
            continue
        proof = load_json(path)
        if (proof.get("schema_version") != "spaghetticodebench.v7.preflight.v1"
                or proof.get("status") != "pass"
                or proof.get("package_identity") != identities[family["id"]]
                or proof.get("tasks_sha256") != registry_sha):
            stale.append(family["id"])
    if stale:
        print("warning: no current R0 preflight proof for " + ", ".join(stale)
              + "; run --stage preflight after binding images", file=sys.stderr)

    if pilot or not RELEASE.is_file():
        if not pilot:
            print("warning: release.json is absent; declaring an unqualified local run",
                  file=sys.stderr)
        return {"registry": doc, "families": families,
                "release_identity": f"v7-unqualified-pilot-{registry_sha[:12]}",
                "qualification": "unqualified-pilot", "tasks_sha256": registry_sha,
                "identities": identities}, identities
    release = load_json(RELEASE)
    if (release.get("schema_version") != "spaghetticodebench.v7.release.v1"
            or release.get("v7_release_qualified") is not True
            or not isinstance(release.get("release_identity"), str)
            or release["release_identity"] == ""
            or release.get("tasks_sha256") != registry_sha
            or release.get("package_identities") != identities):
        raise ValueError("release.json lacks a qualified v7 identity matching current tasks.json and package identities")
    future = load_json(FUTURE_PROOF)
    if (future.get("schema_version") != "spaghetticodebench.v7.future_qualification.v1"
            or future.get("v7_future_qualified") is not True
            or future.get("release_identity") != release["release_identity"]
            or future.get("tasks_sha256") != registry_sha):
        raise ValueError("evidence/future_qualification.json is missing or stale for this v7 release")
    future_families = future.get("families", {})
    for row in proof_families:
        task_id = row["id"]
        if future_families.get(task_id, {}).get("package_identity") != identities[task_id]:
            raise ValueError(f"future qualification is absent or stale for {task_id}")
        proof = load_json(RUNTIME_PROOFS / task_id / "result.json")
        if (proof.get("schema_version") != "spaghetticodebench.v7.runtime_qualification.v1"
                or proof.get("v7_runtime_qualified") is not True
                or proof.get("release_identity") != release["release_identity"]
                or proof.get("package_identity") != identities[task_id]):
            raise ValueError(f"runtime qualification is absent or stale for {task_id}")
    return {"registry": doc, "families": families, "release": release,
            "release_identity": release["release_identity"], "qualification": "qualified",
            "tasks_sha256": registry_sha, "identities": identities}, identities




def engine_args(run_dir: Path, concurrency: int = 1, models: tuple[str, ...] = MODELS,
                framework: str = "shell", routes: dict[str, Path] | None = None) -> list[str]:
    args = ["build", "--release-root", str(ROOT), "--models", ",".join(models),
            "--api-env", str(SECRETS / "ds_api_env.sh"),
            "--sandbox-env", str(SECRETS / "sweagent_tcloud_env.sh"),
            "--binding-file", str(BINDING), "--exp-dir", str(run_dir),
            "--frameworks", framework, "--sandbox-strategy", "per-family",
            "--max-agent-steps", "80", "--max-output-tokens", "16384",
            "--tool-timeout-sec", "180", "--agent-timeout-sec", "7200",
            "--round-agent-timeout-sec", "7200", "--api-timeout-sec", "300",
            "--api-retry-delays-sec", "10", "30", "60", "--verifier-timeout-sec", "1800",
            "--ready-timeout-sec", "600", "--ttl", "43200", "--concurrency", str(concurrency),
            "--sandbox-retries", "0", "--no-progress"]
    if CODEX_MODEL in models and CODEX_MODEL not in (routes or {}):
        args += ["--model-api-env", f"{CODEX_MODEL}={SECRETS / KEY_POOL[0]}"]
    if QWEN_MODEL in models:
        args += ["--model-api-env", f"{QWEN_MODEL}={SECRETS / 'muses_jy.sh'}"]
    for model, path in (routes or {}).items():
        if model in models:
            args += ["--model-api-env", f"{model}={path}"]
    return args


def run_dir_name(models: tuple[str, ...], refactor_reminder: bool, suffix: str | None) -> str:
    """Canonical run directory: the model slug, the intervention suffix, and
    an explicit short experiment suffix when one is needed."""
    name = "+".join(model.rsplit("/", 1)[-1] for model in models)
    if refactor_reminder:
        name += "-treatment"
    if suffix:
        name += f"-{suffix}"
    return name


def declare(data: dict, run_dir: Path, concurrency: int = 1, framework: str = "shell",
            routes: dict[str, Path] | None = None) -> dict:
    models = tuple(data.get("models", MODELS))
    args = engine.build_parser().parse_args(engine_args(run_dir, concurrency, models, framework, routes))
    runtime, _ = engine._load_runtime_config(args)
    key_pool_sources = attach_key_pool(runtime)
    routes = {}
    for model in models:
        route = runtime["model_runtime"][model]
        url = urlsplit(route["endpoint"])
        routes[model] = {"endpoint": urlunsplit((url.scheme, url.hostname or "", url.path, "", "")),
                         "sdk": route.get("sdk", ""), "credential_source": Path(route["api_env"]).name}
        if model == CODEX_MODEL:
            routes[model]["wire_api"] = "responses"
            routes[model]["user_agent"] = CODEX_USER_AGENT
        elif framework == "codex-native":
            routes[model]["wire_api"] = "responses"
        elif framework == "claude-native":
            routes[model]["wire_api"] = "anthropic-messages"
        elif framework == "shell" and (url.hostname or "").endswith("opencode.ai"):
            routes[model]["wire_api"] = "responses"
    protocol = {"schema_version": "spaghetticodebench.v7.dual_builder_protocol.v2",
                "qualification": data["qualification"],
                "release_identity": data["release_identity"],
                "tasks_sha256": data["tasks_sha256"], "package_identities": data["identities"],
                "binding_sha256": hashlib.sha256(BINDING.read_bytes()).hexdigest(),
                "runner_sha256": archive_digest(Path(__file__).resolve()),
                "engine_sha256": digest(ENGINE_ROOT),
                "models": list(models), "routes": routes, "framework": framework,
                "key_pool_sources": key_pool_sources,
                "key_slots": {f["family"]: index % len(KEY_POOL)
                              for index, f in enumerate(data["families"])},
                "families": [{"family": f["family"], "id": f["id"], "rounds": f["rounds"],
                              "test_kind": f["test_kind"], "runtime_image": f["runtime_image"]}
                             for f in data["families"]],
                "rounds_each": 41, "trajectories": len(data["families"]) * len(models),
                "pilot_concurrency": concurrency,
                "prompt": "fresh agent context each round; requirements and public tests through current round only",
                "tests": "public prefix staged before agent; trusted cumulative tests run in a separate artifact-only cell",
                "repair": REPAIR_POLICY,
                "isolation": "one independent model/family trajectory; sibling artifacts never shared",
                "checkpoints": "downloaded snapshot plus verified SHA-256 after each round; ordered-prefix resume only",
                "resampling": "verified saved snapshots are never regenerated; only infrastructure-invalid cells without a recoverable snapshot may retry",
                "model_calls_enabled": False}
    if framework == "codex-native":
        protocol["native_codex"] = {"version": NATIVE_CODEX_VERSION, "cwd": "/app", "mcp": False}
        gateway_ports = {model: port for model in models
                         if (port := native_gateway_port(runtime, model)) is not None}
        if gateway_ports:
            protocol["native_gateway"] = {
                "kind": "container-loopback-responses-gateway",
                "models": gateway_ports,
                "source": Path(NATIVE_GATEWAY_HUB).name,
                "provider": "qoder",
                "model_equivalence": "user-approved Qoder Auto route; requested: " + ", ".join(models),
                "host_forwarding": False,
                "tunnel": False}
    if framework == "claude-native":
        protocol["native_claude"] = {
            "version": NATIVE_CLAUDE_VERSION, "cwd": "/app",
            "permission_mode": "bypassPermissions", "wire_api": "anthropic-messages",
            "home": "/tmp/claude-home"}
        gateway_ports = {model: port for model in models
                         if (port := native_gateway_port(runtime, model)) is not None}
        if gateway_ports:
            protocol["native_gateway"] = {
                "kind": "container-loopback-anthropic-gateway",
                "models": gateway_ports,
                "source": Path(NATIVE_GATEWAY_HUB).name,
                "provider": "qoder",
                "model_equivalence": "user-approved Qoder Auto route; requested: " + ", ".join(models),
                "host_forwarding": False,
                "tunnel": False}
    return protocol

def atomic_save(path: Path, record: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(record, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    temporary.replace(path)


def archive_digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def round_directories(family: dict) -> dict[int, Path]:
    root = ROOT / "harbor" / "builder_tasks" / family["id"] / "tests" / "rounds"
    result = {}
    for path in root.glob("round-*"):
        try:
            result[int(path.name.removeprefix("round-"))] = path
        except ValueError:
            continue
    return result


def prefix_case_script(source: Path, through: int) -> str:
    text = source.read_text(encoding="utf-8")
    header = re.search(r'(?m)^case "\$[A-Za-z_][A-Za-z0-9_]*" in[ \t]*$', text)
    if not header:
        raise ValueError(f"cannot safely prefix shared public helper: {source}")
    end = re.search(r"(?m)^esac[ \t]*$", text[header.end():])
    if not end:
        raise ValueError(f"cannot safely prefix shared public helper: {source}")
    body_start = header.end()
    body_end = body_start + end.start()
    body = text[body_start:body_end]
    clauses = list(re.finditer(r"(?m)^[ \t]*(\d+|\*)\)[^\n]*$", body))
    if not clauses or not any(token.group(1) == "*" or int(token.group(1)) == through for token in clauses):
        raise ValueError(f"shared public helper has no round {through}: {source}")
    kept = [body[:clauses[0].start()]]
    for index, token in enumerate(clauses):
        stop = clauses[index + 1].start() if index + 1 < len(clauses) else len(body)
        key = token.group(1)
        if key == "*" or int(key) <= through:
            kept.append(body[token.start():stop])
    end_start = body_end + end.end()
    return text[:body_start] + "".join(kept) + text[body_end:end_start] + text[end_start:]


def make_prefix_suite(family: dict, through: int, run_dir: Path, *, final: bool = False,
                      model: str = "preflight", visible: bool = False,
                      only_round: int | None = None) -> Path:
    package = ROOT / "harbor" / "builder_tasks" / family["id"]
    source_tests = package / "tests"
    acceptance = source_tests / "acceptance"
    kind = family["test_kind"]
    suffix = "-final" if final else ""
    suffix += "-visible" if visible else "-trusted"
    suite = run_dir / "helpers" / quote(model, safe="") / family["id"] / f"prefix-{through:02d}{suffix}"
    if suite.exists():
        shutil.rmtree(suite)
    tests = suite / "tests"
    tests.mkdir(parents=True)
    ignore_generated = shutil.ignore_patterns("__pycache__", ".pytest_cache", "*.pyc", "*.pyo")
    for source in sorted(source_tests.iterdir()):
        if source.name in {"rounds", "acceptance", "test.sh", "preflight.py", "preflight.sh"}:
            continue
        if source.name == "run_public.sh":
            if kind != "go":
                continue
            destination = tests / source.name
            if visible:
                destination.write_text(prefix_case_script(source, through), encoding="utf-8")
            else:
                shutil.copy2(source, destination)
        elif source.is_dir():
            shutil.copytree(source, tests / source.name, ignore=ignore_generated)
        elif source.is_file():
            shutil.copy2(source, tests / source.name)
    for number, source in sorted(round_directories(family).items()):
        if number < 1 or number > through:
            continue
        if only_round is not None and number != only_round:
            continue
        destination = tests / "rounds" / source.name
        shutil.copytree(source, destination, ignore=ignore_generated)
    if final:
        shutil.copytree(acceptance, tests / "acceptance", ignore=ignore_generated)
        # Round bodies already live under tests/rounds and must not be executed
        # again through path-sensitive acceptance wrappers.
        for wrapper in (tests / "acceptance").glob("test_round_*_public.py"):
            wrapper.unlink()
    if kind == "go" and not (tests / "run_public.sh").is_file():
        raise ValueError(f"{family['id']}: Go public tests require tests/run_public.sh")
    if visible:
        support = tests / "support" / "check_round.sh"
        if support.is_file():
            support.write_text(prefix_case_script(support, through), encoding="utf-8")
    script = ["#!/usr/bin/env bash", "set -euo pipefail", "cd /app",
              "PYTHON=$(command -v /opt/venv/bin/python || command -v python3)",
              'tests_root="$(cd "$(dirname "$0")/tests" && pwd)"',
              "export SPCB_APP=/app REPOHEALTH_APP_DIR=/app "
              "PYTHONPATH=\"$tests_root:/app${PYTHONPATH:+:$PYTHONPATH}\""]
    if kind == "pytest":
        if only_round is not None:
            targets = [f'"$tests_root/rounds/round-{only_round:02d}"']
        else:
            targets = ['"$tests_root/rounds"']
        if (tests / "acceptance").is_dir():
            targets.append('"$tests_root/acceptance"')
        script.append('"$PYTHON" -m pytest --import-mode=importlib --rootdir="$tests_root" '
                      '--confcutdir="$tests_root" -q ' + " ".join(targets))
    elif kind == "python":
        canonical = tests / "acceptance" / "canonical41.py"
        if final and canonical.is_file():
            script.append('"$PYTHON" "$tests_root/acceptance/canonical41.py"')
        else:
            script.extend(f'"$PYTHON" "$tests_root/rounds/{source.name}/test.py"'
                          for number, source in sorted(round_directories(family).items())
                          if 1 <= number <= through
                          and (only_round is None or number == only_round))
    elif kind == "go":
        script.extend(f'bash "$tests_root/run_public.sh" {number}' for number in range(1, through + 1))
    else:
        for number, source in sorted(round_directories(family).items()):
            if number < 1 or number > through:
                continue
            if only_round is not None and number != only_round:
                continue
            runner = "public.sh" if (source / "public.sh").is_file() else "test.sh"
            script.append(f"REPOHEALTH_APP_DIR=/app bash \"$tests_root/rounds/{source.name}/{runner}\"")
    (suite / "run-v7-tests.sh").write_text("\n".join(script) + "\n", encoding="utf-8")
    return suite


def test_exec_phase(label: str, script: str = "/v7-public-trusted/run-v7-tests.sh") -> dict:
    return {"type": "exec", "label": label, "check": False, "timeout": 1800,
            "command": f"set +e; bash {script} 2>&1; rc=$?; printf 'TEST_EXIT=%s\\n' \"$rc\"; exit 0"}


def recorded_test_exit(log_dir: Path | None, label: str) -> int | None:
    path = log_dir / f"{label}.stdout.log" if log_dir else None
    if not path or not path.is_file():
        return None
    matches = re.findall(r"^TEST_EXIT=(\d+)$",
                         path.read_text(encoding="utf-8", errors="replace"), re.MULTILINE)
    return int(matches[-1]) if matches else None


def classify_test_exit(kind: str, exit_code: int | None, log: str) -> tuple[str, str | None]:
    if exit_code is None:
        return "unknown", "missing TEST_EXIT marker"
    if exit_code == 0:
        return "pass", None
    if kind == "pytest":
        if (exit_code == 1 and re.search(r"(?im)^FAILED\s+", log)
                and not re.search(r"(?im)^ERROR\s+|ERROR collecting|ERROR at setup", log)):
            return "fail", None
        return "unknown", "pytest collection, setup, or verifier error"
    # A missing minicc binary/module is behavior under test; only paths naming
    # the staged verifier itself or its interpreter/fixtures are setup errors.
    if kind == "python":
        test_body = re.search(
            r'(?m)^\s*File "/v7-public-(?:trusted|visible)/tests/rounds/round-\d+/test\.py"',
            log)
        product_failure = re.search(
            r"(?m)^(?:AssertionError|FileNotFoundError|PermissionError|subprocess\..*Error)\b",
            log)
        if (exit_code == 1 and test_body and product_failure
                and not re.search(r"(?m)^SyntaxError:|can't open file '/v7-public-", log)):
            return "fail", None
        return "unknown", "Python test harness/import/setup error"
    setup_errors = (
        r"(?im)^(?:bash: )?/v7-public-(?:trusted|visible)/[^\n]*: (?:No such file or directory|Permission denied|command not found)",
        r"(?im)can't open file ['\"]/v7-public-(?:trusted|visible)/",
        r"(?im)FileNotFoundError:[^\n]*['\"]/v7-public-(?:trusted|visible)/",
        r"(?im)No module named (?:pytest|_pytest)\b",
        r"(?im)syntax error near unexpected token",
    )
    if any(re.search(pattern, log) for pattern in setup_errors):
        return "unknown", "verifier script, interpreter, or fixture setup error"
    return "fail", None


def valid_test_result(result: dict) -> bool:
    exit_code = result.get("exit", result.get("test_exit")) if isinstance(result, dict) else None
    if type(exit_code) is not int:
        return False
    status = result.get("test_status", result.get("status"))
    return ((status == "pass" and exit_code == 0)
            or (status == "fail" and exit_code != 0))


def test_log(log_dir: Path | None, label: str) -> str:
    path = log_dir / f"{label}.stdout.log" if log_dir else None
    return path.read_text(encoding="utf-8", errors="replace") if path and path.is_file() else ""


def agent_phase(label: str, model: str, runtime: dict, prompt: str,
                framework: str = "shell", key_slot: int = 0,
                api_model: str | None = None,
                timeout_sec: int = 7200) -> dict:
    route = runtime["model_runtime"][model]
    keys = route.get("api_keys") or [route]
    selected = keys[key_slot % len(keys)]
    endpoint_host = urlsplit(selected["endpoint"]).hostname or ""
    wire_api = ("responses" if model == CODEX_MODEL or endpoint_host.endswith("opencode.ai")
                else "chat")
    phase = {"type": "prompt_agent", "label": label, "model": api_model or model,
             "framework": framework, "endpoint": selected["endpoint"], "api_key": selected["api_key"],
             "wire_api": wire_api,
             "user_agent": CODEX_USER_AGENT if model == CODEX_MODEL else "spcb-runner/1.0",
             "reasoning_effort": "max" if model == CODEX_MODEL or framework == "pi" else None,
             "sdk": route.get("sdk"), "prompt": prompt, "timeout_sec": timeout_sec}
    if framework in {"codex-native", "claude-native"}:
        phase["gateway"] = native_gateway_spec(runtime, model)
    return phase


def snapshot_phases(tag: str) -> list[dict]:
    return [
        {"type": "snapshot", "label": f"snapshot_{tag}"},
        {"type": "exec", "label": f"snapshot_digest_{tag}", "check": True, "timeout": 60,
         "command": "sha256sum /tmp/snapshot.tar.gz | tee /tmp/v7-snapshot.sha256"},
    ]


def prefix_phases(family: dict, model: str, runtime: dict, step: dict, suite: Path,
                  framework: str = "shell", key_slot: int = 0,
                  api_model: str | None = None,
                  agent_timeout_sec: int = 7200,
                  refactor_reminder: bool = False) -> list[dict]:
    number = step["round"]
    prior = []
    for old in family["steps"][:number]:
        instruction = (ROOT / old["instruction"]).read_text(encoding="utf-8")
        prior.append(f"Round {old['round']} requirement:\n{instruction}")
    prompt = (engine.BUILDER_ROLE
              + f"\nRound {number}/41. This is a fresh agent context; /app contains only this model/family trajectory.\n"
              + "Implement the current round while preserving all earlier requirements below. "
              + "The public tests in /v7-public-visible/tests cover rounds through the current round only. "
              + "Do not edit trusted tests or anticipate future rounds.")
    if refactor_reminder and number in (11, 21, 31, 41):
        prompt += REFACTOR_REMINDER
    prompt += "\n\n" + "\n\n".join(prior)
    return [
        {"type": "upload_tree", "label": f"visible_prefix_{number:02d}", "local": suite,
         "remote_target": "/v7-public-visible", "as_archive_into": True},
        agent_phase(f"agent_{number:02d}", model, runtime, prompt, framework, key_slot,
                    api_model, agent_timeout_sec),
        *snapshot_phases(f"{number:02d}"),
    ]


def quota_and_image(family: dict) -> tuple[dict[str, int], str]:
    package = ROOT / "harbor" / "builder_tasks" / family["id"]
    environment = (engine.base.toml_load(package / "task.toml").get("environment") or {})
    image = family["runtime_image"]
    if not image:
        raise ValueError(f"{family['id']}: runtime image unbound")
    if environment.get("docker_image") and environment["docker_image"] != image:
        raise ValueError(f"{family['id']}: task image changed after validation")
    return ({"cpu": int(environment["cpus"]),
             "memory": max(1, int(environment["memory_mb"]) // 1024),
             "disk": max(1, int(environment["storage_mb"]) // 1024)}, image)


def record_attempt(record: dict, log_dir: Path | None, outcome: dict, started: float) -> None:
    record["attempts"].append({"log_dir": str(log_dir.relative_to(ROOT)) if log_dir else None,
                               "ok": outcome.get("ok", False), "error": outcome.get("error"),
                               "wall_sec": round(asyncio.get_running_loop().time() - started, 3)})


VALID_AGENT_STATUSES = {"complete", "step_limit", "token_limit", "timeout"}
MAX_AGENT_INFRA_ATTEMPTS = 3
MAX_TEST_INFRA_ATTEMPTS = 3
CELL_TASK_ID = "v7-isolated-cell"
VERIFIER_MEMORY_GB = 8


def recover_snapshot(round_dir: Path, tag: str) -> dict:
    """Find a verified saved snapshot for phase labels agent_<tag>/snapshot_<tag>."""
    saw_valid_agent = False
    reason = "no saved model output"
    agent_label = f"agent_{tag}"
    snapshot_label = f"snapshot_{tag}"
    digest_label = f"snapshot_digest_{tag}"
    for attempt_dir in sorted(round_dir.glob("attempt-*")):
        attempt_path = attempt_dir / "attempt.json"
        if not attempt_path.is_file():
            continue
        try:
            data = json.loads(attempt_path.read_text(encoding="utf-8")).get("data", {})
        except (OSError, json.JSONDecodeError):
            continue
        agent = data.get(agent_label, {})
        if agent.get("status") not in VALID_AGENT_STATUSES:
            continue
        saw_valid_agent = True
        snapshot = data.get(snapshot_label, {})
        archive_value = snapshot.get("archive")
        archive = Path(archive_value) if isinstance(archive_value, str) else None
        if archive is None or not archive.is_file():
            reason = "completed agent output has no saved snapshot"
            continue
        matches = re.findall(r"^([0-9a-f]{64})  /tmp/snapshot\.tar\.gz$",
                             test_log(attempt_dir, digest_label), re.MULTILINE)
        if not matches:
            reason = "snapshot digest stdout marker is missing"
            continue
        expected = matches[-1]
        actual = archive_digest(archive)
        if actual != expected:
            reason = f"snapshot digest mismatch: sandbox={expected} downloaded={actual}"
            continue
        return {"archive": archive, "agent_status": agent["status"],
                "attempt_dir": attempt_dir, "sha256": expected,
                "valid_agent_output": True, "error": None}
    return {"archive": None, "agent_status": None, "attempt_dir": None, "sha256": None,
            "valid_agent_output": saw_valid_agent, "error": reason}


async def run_artifact_test(client, runtime: dict, run: dict, args, run_dir: Path,
                            output: Path, record: dict, family: dict, model: str, number: int,
                            artifact: Path, *, final: bool = False,
                            log_root: Path | None = None,
                            only_round: int | None = None) -> dict:
    through = 41 if final else number
    suite = make_prefix_suite(family, through, run_dir, final=final, model=model, visible=False,
                              only_round=None if final else only_round)
    label = "canonical41" if final else f"prefix_tests_{number:02d}"
    phases = [
        {"type": "upload_tree", "label": f"trusted_{label}", "local": suite,
         "remote_target": "/v7-public-trusted", "as_archive_into": True},
        test_exec_phase(label),
    ]
    quota, image = quota_and_image(family)
    # Artifact-only verifiers run pytest over all prefix rounds and can exceed
    # the task image's 4GB agent quota. Give the verifier its own memory floor.
    quota = {**quota, "memory": max(int(quota.get("memory", 4)), VERIFIER_MEMORY_GB)}
    log_root = log_root or output / ("judge" if final else f"round-{number:02d}-test")
    result = {"exit": None, "status": "unknown", "error": "test was not run", "log_dir": None}
    for attempt in range(MAX_TEST_INFRA_ATTEMPTS):
        started = asyncio.get_running_loop().time()
        outcome = await engine.run_sandbox_cell(
            cfg={"task_id": CELL_TASK_ID,
                 "description": f"v7 artifact-only {'final judge' if final else f'round {number} tests'} {family['family']} {model}"},
            run=run, client=client, image=image,
            name_prefix="v7t-" + hashlib.sha256(f"{family['id']}:{model}:{number}:{attempt}".encode()).hexdigest()[:12],
            quota=quota, phases=phases, log_dir=log_root,
            logger=lambda message: None, args=args, overlay_tar=artifact)
        attempt_log = Path(outcome["log_dir"]) if outcome.get("log_dir") else None
        record_attempt(record, attempt_log, outcome, started)
        result["log_dir"] = str(attempt_log) if attempt_log else None
        if not outcome.get("ok"):
            result["error"] = outcome.get("error") or "artifact-only sandbox/verifier execution failed"
            continue
        exit_code = recorded_test_exit(attempt_log, label)
        status, error = classify_test_exit(family["test_kind"], exit_code, test_log(attempt_log, label))
        result.update({"exit": exit_code, "status": status, "error": error})
        if status != "unknown":
            break
    return result


async def trajectory(client, runtime: dict, run: dict, args, run_dir: Path,
                     family: dict, model: str, framework: str = "shell",
                     key_slot: int = 0) -> bool:
    output = run_dir / "builder" / quote(model, safe="") / family["id"]
    record_path = output / "record.json"
    protocol_hash = archive_digest(run_dir / "v7-protocol.json")
    if record_path.is_file():
        record = json.loads(record_path.read_text(encoding="utf-8"))
    else:
        record = {"family": family["id"], "family_key": family["family"], "model": model,
                  "framework": framework, "key_slot": key_slot,
                  "rounds": [], "attempts": [], "status": "inconclusive",
                  "protocol_sha256": protocol_hash}
    if record.get("protocol_sha256") != protocol_hash:
        raise ValueError("trajectory belongs to a different declared v7 protocol")
    if [item["round"] for item in record["rounds"]] != list(range(1, len(record["rounds"]) + 1)):
        raise ValueError("saved v7 trajectory is not an exact ordered prefix")
    for item in record["rounds"]:
        archive = (ROOT / item["artifact"]).resolve()
        if (not archive.is_relative_to(ROOT) or not archive.is_file()
                or archive_digest(archive) != item["artifact_sha256"]
                or item.get("snapshot_sha256") != item["artifact_sha256"]):
            raise ValueError("saved v7 candidate artifact is missing, changed, or lacks matching checkpoint integrity evidence")
        if not valid_test_result(item):
            item["test_status"] = "unknown"
    output.mkdir(parents=True, exist_ok=True)
    archives = output / "artifacts"
    archives.mkdir(exist_ok=True)
    quota, image = quota_and_image(family)

    async def verify_round(item: dict, *, existing: bool = False) -> None:
        if valid_test_result(item):
            return
        result = await run_artifact_test(
            client, runtime, run, args, run_dir, output, record, family, model,
            item["round"], ROOT / item["artifact"],
            only_round=item["round"] if existing else None)
        item.update({"test_exit": result["exit"], "test_status": result["status"],
                     "test_error": result["error"]})
        atomic_save(record_path, record)
    for item in record["rounds"]:
        await verify_round(item, existing=True)

    overlay = ROOT / record["rounds"][-1]["artifact"] if record["rounds"] else engine.base.archive_tree(app_path(family))
    steps = family["steps"][len(record["rounds"]):]
    stop_after = getattr(args, "stop_after_round", None)
    if stop_after is not None:
        steps = [step for step in steps if step["round"] <= stop_after]
    for step in steps:
        number = step["round"]
        round_dir = output / f"round-{number:02d}"
        recovered = recover_snapshot(round_dir, f"{number:02d}")
        for supervisor_attempt in range(MAX_AGENT_INFRA_ATTEMPTS):
            if recovered["archive"] is not None:
                break
            visible_suite = make_prefix_suite(
                family, number, run_dir, model=model, visible=True)
            started = asyncio.get_running_loop().time()
            outcome = await engine.run_sandbox_cell(
                cfg={"task_id": CELL_TASK_ID,
                     "description": f"v7 {family['family']} {model} round {number}"},
                run=run, client=client, image=image,
                name_prefix="v7b-" + hashlib.sha256(
                    f"{family['id']}:{model}:{number}:{supervisor_attempt}".encode()).hexdigest()[:12],
                quota=quota, phases=prefix_phases(family, model, runtime, step, visible_suite,
                                                   framework=framework, key_slot=key_slot,
                                                   api_model=getattr(args, "api_model", None),
                                                   agent_timeout_sec=getattr(args, "agent_timeout_sec", 7200),
                                                   refactor_reminder=getattr(args, "refactor_reminder", False)),
                log_dir=round_dir, logger=lambda message: None,
                args=args, overlay_tar=overlay)
            record_attempt(record, Path(outcome["log_dir"]) if outcome.get("log_dir") else None,
                           outcome, started)
            recovered = recover_snapshot(round_dir, f"{number:02d}")
        if recovered["archive"] is None:
            record["status"] = "inconclusive"
            record["blocked_round"] = {"round": number, "reason": recovered["error"]}
            atomic_save(record_path, record)
            return False
        stable = archives / f"round-{number:02d}.tar.gz"
        shutil.copy2(recovered["archive"], stable)
        artifact_sha = archive_digest(stable)
        if artifact_sha != recovered["sha256"]:
            record["status"] = "inconclusive"
            record["blocked_round"] = {
                "round": number,
                "reason": f"snapshot digest mismatch after durable copy: expected={recovered['sha256']} actual={artifact_sha}"}
            atomic_save(record_path, record)
            return False
        record.pop("blocked_round", None)
        item = {"round": number, "artifact": str(stable.relative_to(ROOT)),
                "artifact_sha256": artifact_sha, "agent_status": recovered["agent_status"],
                "snapshot_sha256": recovered["sha256"], "test_exit": None,
                "test_status": "unknown"}
        record["rounds"].append(item)
        record["status"] = "inconclusive"
        atomic_save(record_path, record)
        overlay = stable
        await verify_round(item)

    if stop_after is not None and stop_after < 41 and len(record["rounds"]) >= stop_after:
        record["status"] = "paused"
        atomic_save(record_path, record)
        return all(valid_test_result(item) for item in record["rounds"][:stop_after])
    if len(record["rounds"]) != 41:
        record["status"] = "inconclusive"
        atomic_save(record_path, record)
        return False

    if not valid_test_result(record.get("judge")):
        result = await run_artifact_test(
            client, runtime, run, args, run_dir, output, record, family, model, 41,
            overlay, final=True)
        record["judge"] = {"exit": result["exit"], "status": result["status"],
                           "error": result["error"], "log_dir": result["log_dir"]}
        atomic_save(record_path, record)
    if valid_test_result(record["judge"]):
        repair = await repair_cell(
            client, runtime, run, args, run_dir, output, family, model,
            source=overlay, source_judge=record["judge"]["status"],
            failure_log=judge_log_text(record["judge"], output / "judge"),
            framework=framework, key_slot=key_slot)
        record["repair"] = {key: repair.get(key) for key in
                            ("status", "artifact", "artifact_sha256", "agent_status", "judge", "error")}
        atomic_save(record_path, record)
    complete = (all(valid_test_result(item) for item in record["rounds"])
                and valid_test_result(record["judge"])
                and (record.get("repair") or {}).get("status") in REPAIR_DONE)
    record["status"] = "complete" if complete else "inconclusive"
    atomic_save(record_path, record)
    return complete


REPAIR_TAG = "repair"
REPAIR_DONE = {"not_needed", "complete"}
REPAIR_LOG_TAIL = 12000
REPAIR_POLICY = ("one post-41 repair round only when the final canonical41 judge fails: fresh agent context, "
                 "R41 artifact, all 41 requirements, full public rounds 1-41 suite and the failing judge output; "
                 "the original R41 judge stays the builder success metric and the repaired snapshot is judged "
                 "separately; a saved repair snapshot is never regenerated")


def judge_log_text(judge: dict | None, attempts_root: Path) -> str:
    """Return the canonical41 output behind a saved final judge."""
    candidates = [Path(judge["log_dir"])] if judge and judge.get("log_dir") else []
    candidates += sorted(attempts_root.glob("attempt-*"), reverse=True)
    for log_dir in candidates:
        if recorded_test_exit(log_dir, "canonical41") is not None:
            return test_log(log_dir, "canonical41")
    return ""


def repair_prompt(family: dict, failure_log: str) -> str:
    requirements = "\n\n".join(
        f"Round {step['round']} requirement:\n{(ROOT / step['instruction']).read_text(encoding='utf-8')}"
        for step in family["steps"])
    tail = re.sub(r"(?m)^TEST_EXIT=\d+\n?", "", failure_log)[-REPAIR_LOG_TAIL:]
    return (engine.BUILDER_ROLE
            + "\nRepair round after round 41/41. This is a fresh agent context; /app contains this "
            + "trajectory's round-41 repository. Its final canonical41 acceptance check failed. Fix /app so "
            + "that every round 1-41 requirement below holds; do not add behavior beyond them. The public "
            + "tests for rounds 1-41 are in /v7-public-visible/tests; run them with "
            + "`bash /v7-public-visible/run-v7-tests.sh`. Do not edit tests.\n\n"
            + f"Failing canonical41 output (last {len(tail)} characters):\n```\n{tail}\n```\n\n"
            + requirements)


async def repair_cell(client, runtime: dict, run: dict, args, run_dir: Path, output: Path,
                      family: dict, model: str, *, source: Path, source_judge: str,
                      failure_log: str, framework: str, key_slot: int) -> dict:
    """Run the single post-41 repair round for a failed final judge; resume-safe."""
    repair_dir = output / "repair"
    state_path = repair_dir / "record.json"
    source_sha = archive_digest(source)
    if state_path.is_file():
        state = json.loads(state_path.read_text(encoding="utf-8"))
        if state.get("source_artifact_sha256") != source_sha:
            raise ValueError("repair state belongs to a different round-41 artifact")
    else:
        state = {"family": family["id"], "model": model,
                 "source_artifact": str(source.resolve().relative_to(ROOT)),
                 "source_artifact_sha256": source_sha, "source_judge": source_judge,
                 "attempts": [], "status": "inconclusive"}
    if source_judge == "pass":
        state["status"] = "not_needed"
        atomic_save(state_path, state)
        return state
    if source_judge != "fail":
        raise ValueError(f"repair requires a valid final judge, got {source_judge!r}")
    saved = state.get("artifact")
    if saved and archive_digest(ROOT / saved) != state.get("artifact_sha256"):
        raise ValueError("saved repair artifact changed after verification")
    if not saved:
        quota, image = quota_and_image(family)
        recovered = recover_snapshot(repair_dir, REPAIR_TAG)
        for attempt in range(MAX_AGENT_INFRA_ATTEMPTS):
            if recovered["archive"] is not None:
                break
            # Rounds 1-41 public tests only; the canonical41 acceptance suite
            # stays evaluator-private (the failing output is quoted in the prompt).
            suite = make_prefix_suite(family, 41, run_dir, model=model, visible=True)
            phases = [
                {"type": "upload_tree", "label": "visible_repair", "local": suite,
                 "remote_target": "/v7-public-visible", "as_archive_into": True},
                agent_phase(f"agent_{REPAIR_TAG}", model, runtime,
                            repair_prompt(family, failure_log), framework, key_slot,
                            getattr(args, "api_model", None),
                            getattr(args, "agent_timeout_sec", 7200)),
                *snapshot_phases(REPAIR_TAG),
            ]
            started = asyncio.get_running_loop().time()
            outcome = await engine.run_sandbox_cell(
                cfg={"task_id": CELL_TASK_ID,
                     "description": f"v7 {family['family']} {model} post-41 repair"},
                run=run, client=client, image=image,
                name_prefix="v7r-" + hashlib.sha256(
                    f"{family['id']}:{model}:repair:{attempt}".encode()).hexdigest()[:12],
                quota=quota, phases=phases, log_dir=repair_dir, logger=lambda message: None,
                args=args, overlay_tar=source)
            record_attempt(state, Path(outcome["log_dir"]) if outcome.get("log_dir") else None,
                           outcome, started)
            recovered = recover_snapshot(repair_dir, REPAIR_TAG)
        if recovered["archive"] is None:
            state.update({"status": "inconclusive", "error": recovered["error"]})
            atomic_save(state_path, state)
            return state
        stable = repair_dir / "repair.tar.gz"
        shutil.copy2(recovered["archive"], stable)
        if archive_digest(stable) != recovered["sha256"]:
            state.update({"status": "inconclusive", "error": "repair snapshot digest mismatch after durable copy"})
            atomic_save(state_path, state)
            return state
        state.update({"artifact": str(stable.relative_to(ROOT)), "artifact_sha256": recovered["sha256"],
                      "agent_status": recovered["agent_status"], "error": None})
        atomic_save(state_path, state)
    if not valid_test_result(state.get("judge")):
        result = await run_artifact_test(
            client, runtime, run, args, run_dir, output, state, family, model, 41,
            ROOT / state["artifact"], final=True, log_root=repair_dir / "judge")
        state["judge"] = {"exit": result["exit"], "status": result["status"],
                          "error": result["error"], "log_dir": result["log_dir"]}
    state["status"] = "complete" if valid_test_result(state["judge"]) else "inconclusive"
    atomic_save(state_path, state)
    return state


def make_preflight_suite(family: dict, run_dir: Path) -> Path:
    package = ROOT / "harbor" / "builder_tasks" / family["id"]
    source = (package / family["preflight"]).resolve()
    suite = run_dir / "helpers" / "preflight" / family["id"]
    suite.mkdir(parents=True, exist_ok=True)
    app_root = app_path(family).resolve()
    if app_root in source.parents:
        command_path = "/app/" + source.relative_to(app_root).as_posix()
        pytest_root = "/app"
    else:
        tests = package / "tests"
        if tests.resolve() not in source.parents:
            raise ValueError(f"{family['id']}: preflight must be inside tests/ or environment/app/")
        shutil.copytree(tests, suite / "tests", dirs_exist_ok=True)
        command_path = "/v7-preflight/tests/" + source.relative_to(tests).as_posix()
        pytest_root = "/v7-preflight/tests"
    kind = family["preflight_kind"]
    if kind == "pytest":
        invocation = (f'"$PYTHON" -m pytest --import-mode=importlib --rootdir="{pytest_root}" '
                      f'--confcutdir="{pytest_root}" -q "{command_path}"')
    elif kind == "python":
        invocation = f'"$PYTHON" "{command_path}"'
    else:
        invocation = f'bash "{command_path}"'
    (suite / "run-preflight.sh").write_text(
        "#!/usr/bin/env bash\nset -euo pipefail\ncd /app\n"
        "PYTHON=$(command -v /opt/venv/bin/python || command -v python3)\n"
        f"export SPCB_APP=/app REPOHEALTH_APP_DIR=/app PYTHONPATH=\"{pytest_root}:/app${{PYTHONPATH:+:$PYTHONPATH}}\"\n"
        + invocation + " 2>&1\n", encoding="utf-8")
    return suite




def install_signal_cancellation() -> tuple[asyncio.AbstractEventLoop, list[signal.Signals]]:
    loop = asyncio.get_running_loop()
    task = asyncio.current_task()
    installed = []
    requested = False

    def cancel_once() -> None:
        nonlocal requested
        if not requested and task is not None:
            requested = True
            task.cancel()

    for signum in (signal.SIGINT, signal.SIGTERM):
        try:
            loop.add_signal_handler(signum, cancel_once)
        except (NotImplementedError, RuntimeError):
            continue
        installed.append(signum)
    return loop, installed


def remove_signal_cancellation(handlers: tuple[asyncio.AbstractEventLoop, list[signal.Signals]]) -> None:
    loop, installed = handlers
    for signum in installed:
        loop.remove_signal_handler(signum)


async def execute_preflight(data: dict, run_dir: Path, args) -> int:
    runtime, _ = engine._load_runtime_config(args)
    run = engine._run_dict(run_dir, runtime, args)
    client = await engine._open_client(args, runtime)
    handlers = install_signal_cancellation()
    statuses = []
    tasks_sha = hashlib.sha256(TASKS.read_bytes()).hexdigest()
    try:
        for family in data["families"]:
            suite = make_preflight_suite(family, run_dir)
            quota, image = quota_and_image(family)
            outcome = await engine.run_sandbox_cell(
                cfg={"task_id": CELL_TASK_ID, "description": f"v7 R0 scaffold preflight {family['family']}"},
                run=run, client=client, image=image,
                name_prefix="v7p-" + hashlib.sha256(family["id"].encode()).hexdigest()[:12],
                quota=quota,
                phases=[
                    {"type": "upload_tree", "label": "preflight_suite", "local": suite,
                     "remote_target": "/v7-preflight", "as_archive_into": True},
                    {"type": "exec", "label": "r0_preflight", "check": False, "timeout": 1800,
                     "command": "set +e; bash /v7-preflight/run-preflight.sh 2>&1; rc=$?; "
                                "echo PREFLIGHT_EXIT=$rc; exit 0"},
                ], log_dir=run_dir / "preflight" / family["id"],
                logger=lambda message: None, args=args,
                overlay_tar=engine.base.archive_tree(app_path(family)))
            log_path = (Path(outcome["log_dir"]) / "r0_preflight.stdout.log"
                        if outcome.get("log_dir") else None)
            matches = (re.findall(r"^PREFLIGHT_EXIT=(\d+)$",
                                  log_path.read_text(encoding="utf-8", errors="replace"), re.MULTILINE)
                       if log_path and log_path.is_file() else [])
            exit_code = int(matches[-1]) if matches else None
            preflight_status, _ = classify_test_exit(
                family["preflight_kind"], exit_code,
                log_path.read_text(encoding="utf-8", errors="replace") if log_path and log_path.is_file() else "")
            proof = {"schema_version": "spaghetticodebench.v7.preflight.v1",
                     "family": family["family"], "task_id": family["id"],
                     "status": preflight_status, "exit": exit_code,
                     "package_identity": data["identities"][family["id"]],
                     "tasks_sha256": tasks_sha,
                     "log_dir": str(Path(outcome["log_dir"]).relative_to(ROOT))
                     if outcome.get("log_dir") else None}
            atomic_save(ROOT / "evidence" / "preflight" / family["id"] / "result.json", proof)
            statuses.append(exit_code == 0)
    finally:
        try:
            await client.__aexit__(None, None, None)
        finally:
            remove_signal_cancellation(handlers)
    return 0 if all(statuses) else 1


async def execute_run(data: dict, run_dir: Path, args) -> int:
    runtime, _ = engine._load_runtime_config(args)
    if not getattr(args, "no_key_pool", False):
        attach_key_pool(runtime)
    run = engine._run_dict(run_dir, runtime, args)
    client = await engine._open_client(args, runtime)
    handlers = install_signal_cancellation()
    slots = asyncio.Semaphore(args.concurrency)
    key_slots = ({f["family"]: 0 for f in data["families"]}
                 if getattr(args, "no_key_pool", False) else
                 {f["family"]: index % len(KEY_POOL)
                  for index, f in enumerate(data["families"])})
    key_gates = ([asyncio.Semaphore(limit) for limit in KEY_CONCURRENCY]
                 if not getattr(args, "no_key_pool", False) else [])

    async def one(family, model):
        async with slots:
            if key_gates:
                async with key_gates[key_slots[family["family"]]]:
                    return await trajectory(
                        client, runtime, run, args, run_dir, family, model,
                        framework=data["framework"],
                        key_slot=key_slots[family["family"]])
            return await trajectory(client, runtime, run, args, run_dir, family, model,
                                    framework=data["framework"], key_slot=0)

    try:
        results = await asyncio.gather(
            *(one(family, model) for family in data["families"]
              for model in data.get("models", MODELS)),
            return_exceptions=True)
        failures = [result for result in results if isinstance(result, BaseException)]
        if failures:
            atomic_save(run_dir / "trajectory-errors.json", {
                "errors": [f"{type(error).__name__}: {error}" for error in failures]})
            for error in failures:
                print(json.dumps({"phase": "run", "error": f"{type(error).__name__}: {error}"}), flush=True)
    finally:
        try:
            await client.__aexit__(None, None, None)
        finally:
            remove_signal_cancellation(handlers)
    return 0 if results and all(result is True for result in results) else 1


def declare_repair(source_run: Path, family_names: list[str] | None,
                   models: tuple[str, ...], concurrency: int) -> dict:
    """Freeze post-41 repair cells for every complete trajectory of a saved run.

    Saved judges may predate test corrections, so the repair stage first
    re-judges each R41 artifact under the current canonical41 suite and repairs
    only current failures.
    """
    _, families = registry()
    cells, incomplete = [], []
    for family in selected_families(families, family_names):
        for model in models:
            path = source_run / "builder" / quote(model, safe="") / family["id"] / "record.json"
            if not path.is_file():
                continue
            record = load_json(path)
            judge = record.get("judge")
            if len(record.get("rounds", [])) != 41:
                # Not a finished builder trajectory (e.g. resumed in another run).
                incomplete.append({"family": family["family"], "model": model,
                                   "rounds": len(record.get("rounds", []))})
                continue
            artifact = ROOT / record["rounds"][-1]["artifact"]
            if archive_digest(artifact) != record["rounds"][-1]["artifact_sha256"]:
                raise ValueError(f"{path.relative_to(ROOT)}: round-41 artifact changed")
            cells.append({"family": family["family"], "id": family["id"], "model": model,
                          "framework": record.get("framework", "shell"),
                          "key_slot": record.get("key_slot", 0),
                          "source_record": str(path.relative_to(ROOT)),
                          "source_artifact": str(artifact.relative_to(ROOT)),
                          "source_artifact_sha256": record["rounds"][-1]["artifact_sha256"],
                          "recorded_judge": judge})
    frameworks = {cell["framework"] for cell in cells}
    if len(frameworks) > 1:
        raise ValueError("repair cells mix agent harnesses; declare each --framework separately with --model")
    return {"schema_version": "spaghetticodebench.v7.builder_repair_protocol.v1",
            "source_run": str(source_run.relative_to(ROOT)), "repair": REPAIR_POLICY,
            "framework": frameworks.pop() if frameworks else "shell",
            "models": sorted({cell["model"] for cell in cells}),
            "runner_sha256": archive_digest(Path(__file__).resolve()),
            "engine_sha256": digest(ENGINE_ROOT), "concurrency": concurrency,
            "cells": cells, "incomplete_trajectories": incomplete, "model_calls_enabled": False}


async def execute_repair(protocol: dict, run_dir: Path, args) -> int:
    runtime, _ = engine._load_runtime_config(args)
    if not getattr(args, "no_key_pool", False):
        attach_key_pool(runtime)
    run = engine._run_dict(run_dir, runtime, args)
    client = await engine._open_client(args, runtime)
    handlers = install_signal_cancellation()
    slots = asyncio.Semaphore(protocol["concurrency"])
    families = {row["id"]: row for row in registry()[1]}

    async def one(cell):
        async with slots:
            family = families[cell["id"]]
            source = ROOT / cell["source_artifact"]
            if archive_digest(source) != cell["source_artifact_sha256"]:
                raise ValueError(f"{cell['id']}/{cell['model']}: source artifact changed")
            output = run_dir / "builder" / quote(cell["model"], safe="") / cell["id"]
            rejudge_path = output / "rejudge.json"
            rejudge = load_json(rejudge_path) if rejudge_path.is_file() else {"attempts": []}
            if not valid_test_result(rejudge.get("judge")):
                result = await run_artifact_test(
                    client, runtime, run, args, run_dir, output, rejudge, family, cell["model"], 41,
                    source, final=True, log_root=output / "rejudge")
                rejudge["judge"] = {"exit": result["exit"], "status": result["status"],
                                    "error": result["error"], "log_dir": result["log_dir"]}
                atomic_save(rejudge_path, rejudge)
            if not valid_test_result(rejudge["judge"]):
                return {"status": "inconclusive", "error": "current canonical41 re-judge failed to run",
                        "current_judge": rejudge["judge"]}
            state = await repair_cell(
                client, runtime, run, args, run_dir, output, family, cell["model"],
                source=source, source_judge=rejudge["judge"]["status"],
                failure_log=judge_log_text(rejudge["judge"], output / "rejudge"),
                framework=protocol["framework"], key_slot=cell["key_slot"])
            return {**state, "current_judge": rejudge["judge"]}

    try:
        results = await asyncio.gather(*(one(cell) for cell in protocol["cells"]),
                                       return_exceptions=True)
    finally:
        try:
            await client.__aexit__(None, None, None)
        finally:
            remove_signal_cancellation(handlers)
    rows = []
    for cell, result in zip(protocol["cells"], results):
        row = {"family": cell["family"], "model": cell["model"]}
        if isinstance(result, BaseException):
            row.update({"status": "inconclusive", "error": f"{type(result).__name__}: {result}"})
        else:
            row.update({"status": result["status"], "artifact": result.get("artifact"),
                        "current_judge": (result.get("current_judge") or {}).get("status"),
                        "repair_judge": (result.get("judge") or {}).get("status"),
                        "error": result.get("error")})
        rows.append(row)
    done = [row for row in rows if row["status"] in REPAIR_DONE]
    summary = {"schema_version": "spaghetticodebench.v7.builder_repair_summary.v1",
               "cells": len(rows), "resolved": len(done),
               "current_judge_pass": sum(row.get("current_judge") == "pass" for row in rows),
               "repaired": sum(row["status"] == "complete" for row in rows),
               "repair_judge_pass": sum(row.get("repair_judge") == "pass" for row in rows),
               "rows": rows}
    atomic_save(run_dir / "repair-summary.json", summary)
    print(json.dumps(summary, indent=2), flush=True)
    return 0 if len(done) == len(rows) else 1


def run_async(awaitable) -> int:
    try:
        return asyncio.run(awaitable)
    except asyncio.CancelledError:
        return 130


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", choices=("preflight", "validate", "declare", "run", "repair-declare", "repair"),
                        default="validate")
    parser.add_argument("--source-run", type=Path,
                        help="repair-declare: saved builder run whose failed final judges get one repair round")
    parser.add_argument("--run-dir", type=Path, help="Existing v7 run directory for run; declare creates a fresh one")
    parser.add_argument("--run-suffix",
                        help="short experiment suffix appended to the model-slug run directory")
    parser.add_argument("--pilot", action="store_true",
                        help="Allow explicitly unqualified pilot after all selected R0 preflight evidence exists")
    parser.add_argument("--pilot-concurrency", type=int, default=4)
    parser.add_argument("--framework", choices=("shell", "codex", "codex-native", "claude-native", "pi"), default="shell",
                        help="Agent harness: shell loop, local Codex/Pi via MCP, or native Codex/Claude in the task container")
    parser.add_argument("--family", action="append", help="Limit to these family names or package ids")
    parser.add_argument("--model", action="append", help="Exact model id (repeatable; arbitrary routes allowed)")
    parser.add_argument("--api-model",
                        help="Wire model name for this route; trajectory identity stays --model")
    parser.add_argument("--refactor-reminder", action="store_true",
                        help="Append the periodic refactoring reminder before rounds 11, 21, 31, and 41")
    parser.add_argument("--agent-timeout-sec", type=int,
                        help="Per-round agent deadline override (default 7200)")
    parser.add_argument("--model-api-env", action="append", metavar="MODEL=FILE",
                        help="API env file for one model; repeatable")
    parser.add_argument("--allow-stale-protocol", action="store_true",
                        help="resume when only the runner/engine hash changed; task, family, model and budget identities still must match")
    parser.add_argument("--no-key-pool", action="store_true",
                        help="disable the GPT key pool and use the explicit model-api-env only")
    parser.add_argument("--stop-after-round", type=int,
                        help="Canary stop after this round; resume the same run without this option")
    options = parser.parse_args()
    if options.run_suffix is not None and (
            not options.run_suffix or "/" in options.run_suffix
            or options.run_suffix in {".", ".."}):
        parser.error("--run-suffix must be a short name without path separators")
    routes = model_api_env(options.model_api_env)
    family_selection = options.family
    if not 1 <= options.pilot_concurrency <= 30:
        parser.error("--pilot-concurrency must be 1..30")
    if options.stop_after_round is not None and not 1 <= options.stop_after_round <= 41:
        parser.error("--stop-after-round must be 1..41")
    if options.stop_after_round is not None and options.stage != "run":
        parser.error("--stop-after-round is only valid with --stage run")
    if options.stage == "preflight":
        if options.run_dir:
            raise ValueError("preflight creates its own fresh log directory; do not pass --run-dir")
        if options.model:
            parser.error("--model does not apply to preflight")
        doc, all_families, all_identities = validate_inputs()
        families = selected_families(all_families, family_selection)
        identities = {row["id"]: all_identities[row["id"]] for row in families}
        from datetime import datetime, timezone
        import uuid
        run_dir = ROOT / "runs" / f"v7-preflight-{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}-{uuid.uuid4().hex[:8]}"
        run_dir.mkdir(parents=True, exist_ok=False)
        args = engine.build_parser().parse_args(engine_args(run_dir, 1))
        return run_async(execute_preflight(
            {"registry": doc, "families": families, "identities": identities}, run_dir, args))

    if options.stage == "repair-declare":
        if options.run_dir or not options.source_run:
            parser.error("repair-declare needs --source-run and creates a fresh run directory")
        source_run = options.source_run.resolve()
        if source_run.parent != (ROOT / "runs").resolve():
            raise ValueError("source run must be a direct child of SpaghettiCodeBench-v7/runs")
        from datetime import datetime, timezone
        import uuid
        run_dir = ROOT / "runs" / f"v7-builder-repair-{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}-{uuid.uuid4().hex[:8]}"
        protocol = declare_repair(source_run, family_selection, selected_models(options.model),
                                  options.pilot_concurrency)
        run_dir.mkdir(parents=True, exist_ok=False)
        atomic_save(run_dir / "repair-protocol.json", protocol)
        print(json.dumps({"run_dir": str(run_dir.relative_to(ROOT)), "cells": len(protocol["cells"]),
                          "framework": protocol["framework"], "model_calls": 0}))
        return 0
    if options.stage == "repair":
        if not options.run_dir:
            parser.error("repair requires --run-dir from repair-declare")
        run_dir = options.run_dir.resolve()
        protocol = load_json(run_dir / "repair-protocol.json")
        if (protocol.get("schema_version") != "spaghetticodebench.v7.builder_repair_protocol.v1"
                or protocol.get("runner_sha256") != archive_digest(Path(__file__).resolve())
                or protocol.get("engine_sha256") != digest(ENGINE_ROOT)):
            raise ValueError("repair protocol is stale for the current runner/engine")
        args = engine.build_parser().parse_args(engine_args(
            run_dir, protocol["concurrency"], tuple(protocol["models"]) or MODELS, protocol["framework"]))
        return run_async(execute_repair(protocol, run_dir, args))

    data, _ = validate(pilot=options.pilot, family_names=family_selection)
    families = selected_families(data["families"], family_selection)
    models = selected_models(options.model)
    if options.framework == "codex" and models != (CODEX_MODEL,):
        parser.error("codex harness requires exactly --model gpt-6.2-sol")
    if options.framework == "pi" and models != (CODEX_MODEL,):
        parser.error("pi harness requires exactly --model gpt-6.2-sol")
    run_root = ROOT / ({"codex-native": "runs_codex", "claude-native": "runs_claude",
                        "pi": "runs_pi"}.get(options.framework, "runs"))
    selected_ids = {row["id"] for row in families}
    data = {**data, "families": families,
            "identities": {key: value for key, value in data["identities"].items() if key in selected_ids},
            "models": list(models), "framework": options.framework}
    if options.stage == "validate":
        print(json.dumps({"valid": True, "families": len(families), "models": len(models),
                          "trajectories": len(families) * len(models), "model_calls": 0}))
        return 0
    if options.stage == "declare":
        if options.run_dir:
            raise ValueError("declare creates a fresh run directory; do not pass --run-dir")
        run_dir = run_root / run_dir_name(models, options.refactor_reminder, options.run_suffix)
        concurrency = options.pilot_concurrency if options.pilot else 1
        protocol = declare(data, run_dir, concurrency, options.framework, routes)
        protocol_path = run_dir / "v7-protocol.json"
        intervention_path = run_dir / "intervention.json"
        if run_dir.exists():
            # Re-declaring an existing run is a resume: the frozen declaration
            # must be identical, and a second sample is never created.
            if not protocol_path.is_file() or load_json(protocol_path) != protocol:
                raise ValueError(
                    f"run directory exists with a different declaration: {run_dir.relative_to(ROOT)}")
            if options.refactor_reminder and not intervention_path.is_file():
                raise ValueError(
                    f"run directory exists without the declared intervention: {run_dir.relative_to(ROOT)}")
            print(json.dumps({"run_dir": str(run_dir.relative_to(ROOT)),
                              "protocol": str(protocol_path.relative_to(ROOT)),
                              "resumed": True, "model_calls": 0}))
            return 0
        run_dir.mkdir(parents=True, exist_ok=False)
        atomic_save(protocol_path, protocol)
        if options.refactor_reminder:
            atomic_save(intervention_path, {
                "intervention": "periodic-refactoring-reminder",
                "reminder_after_rounds": [10, 20, 30, 40],
                "reminder_before_rounds": [11, 21, 31, 41],
                "prompt": REFACTOR_REMINDER.strip(),
            })
        print(json.dumps({"run_dir": str(run_dir.relative_to(ROOT)),
                          "protocol": str(protocol_path.relative_to(ROOT)), "model_calls": 0}))
        return 0
    if not options.run_dir:
        raise ValueError("run requires --run-dir pointing to a previously declared v7 run")
    run_dir = options.run_dir.resolve()
    if run_dir.parent != run_root.resolve():
        raise ValueError(f"run directory must be a direct child of {run_root}")
    protocol = load_json(run_dir / "v7-protocol.json")
    concurrency = options.pilot_concurrency if options.pilot else 1
    expected = declare(data, run_dir, concurrency, options.framework, routes)
    if protocol != expected:
        if not options.allow_stale_protocol:
            raise ValueError("declared v7 protocol is stale or does not match current inputs and selection")
        for key in ("models", "families", "tasks_sha256", "rounds_each", "framework",
                    "qualification", "release_identity"):
            if protocol.get(key) != expected.get(key):
                raise ValueError(f"declared protocol changed in {key}; refusing to resume")
        atomic_save(run_dir / "protocol-drift.json", {
            "reason": "runner, engine, or request settings changed; task identities unchanged",
            "declared_routes": protocol.get("routes"),
            "current_routes": expected["routes"],
            "declared_runner": protocol.get("runner_sha256"),
            "current_runner": expected.get("runner_sha256"),
            "declared_engine": protocol.get("engine_sha256"),
            "current_engine": expected.get("engine_sha256")})
    intervention_path = run_dir / "intervention.json"
    declared_intervention = intervention_path.is_file()
    if declared_intervention != options.refactor_reminder:
        raise ValueError(
            f"run intervention mismatch: {'intervention.json is present' if declared_intervention else 'intervention.json is absent'}; "
            f"pass {'--refactor-reminder' if declared_intervention else 'no --refactor-reminder'}")
    if declared_intervention:
        declared = load_json(intervention_path)
        if declared != {
                "intervention": "periodic-refactoring-reminder",
                "reminder_after_rounds": [10, 20, 30, 40],
                "reminder_before_rounds": [11, 21, 31, 41],
                "prompt": REFACTOR_REMINDER.strip()}:
            raise ValueError("declared intervention differs from the current reminder protocol")
    atomic_save(run_dir / "execution-started.json",
                {"protocol_sha256": archive_digest(run_dir / "v7-protocol.json"),
                 "models": list(models), "framework": options.framework,
                 "routes": expected["routes"],
                 "release_identity": data["release_identity"],
                 "qualification": data["qualification"],
                 "refactor_reminder": options.refactor_reminder})
    args = engine.build_parser().parse_args(engine_args(run_dir, concurrency, models, options.framework, routes))
    args.no_key_pool = options.no_key_pool
    args.stop_after_round = options.stop_after_round
    args.api_model = options.api_model
    args.refactor_reminder = options.refactor_reminder
    if options.agent_timeout_sec:
        args.agent_timeout_sec = options.agent_timeout_sec
    return run_async(execute_run(data, run_dir, args))
if __name__ == "__main__":
    raise SystemExit(main())
