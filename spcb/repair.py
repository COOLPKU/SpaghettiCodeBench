#!/usr/bin/env python3
"""Repeat post-41 repair rounds for one saved trajectory until canonical41 passes.

Each attempt starts from the previous best snapshot (R41, then the last repair),
feeds the failing judge output and all 41 requirements, and is judged on its own
artifact. Completed attempts are never regenerated. Snapshots, judges and logs
live under <task>/repair-NN/; the first passing attempt is selected in
the trajectory record without replacing any earlier snapshot.

Usage:
  python3 repeat_repair.py --run-dir runs/<builder-run> \
      --family repair-forgekit --model minimax/minimax-m3.1-flash \
      --model-api-env minimax/minimax-m3.1-flash=/code_nbg/liangqiliang/.secrets/openrouter_api_env.sh \
      --max-rounds 3
"""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import shutil
import sys
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "runner"))
import full_protocol as engine  # noqa: E402
import run_builders as rb  # noqa: E402

# The sandbox exec/sync channel does not outlive ~52-101 min. A 7200 s agent
# deadline therefore always loses the model workspace before it can be
# snapshotted; round 1 already used 1800 s and produced a judged snapshot.
REPAIR_AGENT_TIMEOUT_SEC = 1800


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


async def repair(run_dir: Path, family: dict, model: str, routes: dict[str, Path],
                 rounds: int, max_output_tokens: int, start_round: int = 1,
                 api_model: str | None = None, framework: str = "shell") -> dict:
    task = run_dir / "builder" / quote(model, safe="") / family["id"]
    record_path = task / "record.json"
    record = json.loads(record_path.read_text())
    if len(record.get("rounds", [])) != 41:
        raise SystemExit(f"trajectory is not complete: {record_path}")

    state = record.get("repair") or {}
    if start_round > 1 and not state.get("artifact"):
        raise ValueError("missing earlier repair snapshot")
    if state.get("artifact"):
        source = (ROOT / state["artifact"]).resolve()
        judge = state.get("judge")
        failure = rb.judge_log_text(judge, task / "repair" / "judge")
    else:
        source = (ROOT / record["rounds"][-1]["artifact"]).resolve()
        judge = record.get("judge")
        failure = rb.judge_log_text(judge, task / "judge")
    if not rb.valid_test_result(judge):
        return {"status": "inconclusive", "error": "source has no valid canonical41 verdict"}
    if judge["status"] == "pass":
        print(json.dumps({"result": "already-passing", "artifact": str(source)}))
        return {"status": "pass", "artifact": str(source)}

    argv = [str(x) for x in rb.engine_args(run_dir, 1, (model,), framework, routes)]
    args = engine.build_parser().parse_args(argv)
    args.max_output_tokens = max_output_tokens

    async def run() -> dict:
        nonlocal source, failure
        runtime, _ = engine._load_runtime_config(args)
        run = engine._run_dict(run_dir, runtime, args)
        client = await engine._open_client(args, runtime)
        quota, image = rb.quota_and_image(family)
        try:
            for number in range(start_round, rounds + 1):
                tag = f"repair{number:02d}"
                work = task / f"repair-{number:02d}"
                work.mkdir(parents=True, exist_ok=True)
                state_path = work / "record.json"
                attempt = json.loads(state_path.read_text()) if state_path.is_file() else {
                    "round": number, "source_artifact": str(source),
                    "source_sha256": sha(source), "attempts": [], "status": "inconclusive"}
                attempt.setdefault("agent_timeout_sec", REPAIR_AGENT_TIMEOUT_SEC)
                if not attempt.get("artifact"):
                    recovered = rb.recover_snapshot(work, tag)
                    for _ in range(rb.MAX_AGENT_INFRA_ATTEMPTS):
                        if recovered["archive"] is not None:
                            break
                        suite = rb.make_prefix_suite(family, 41, run_dir, model=model, visible=True)
                        phases = [
                            {"type": "upload_tree", "label": f"visible_{tag}", "local": suite,
                             "remote_target": "/v7-public-visible", "as_archive_into": True},
                            rb.agent_phase(f"agent_{tag}", model, runtime,
                                           rb.repair_prompt(family, failure), framework, 0,
                                           api_model=api_model,
                                           timeout_sec=REPAIR_AGENT_TIMEOUT_SEC),
                            *rb.snapshot_phases(tag),
                        ]
                        started = asyncio.get_running_loop().time()
                        outcome = await engine.run_sandbox_cell(
                            cfg={"task_id": rb.CELL_TASK_ID,
                                 "description": f"{family['family']} {model} repair {number}"},
                            run=run, client=client, image=image,
                            name_prefix="v7rp-" + hashlib.sha256(
                                f"{run_dir.name}:{family['id']}:{model}:{number}".encode()).hexdigest()[:12],
                            quota=quota, phases=phases, log_dir=work,
                            logger=lambda message: None, args=args, overlay_tar=source)
                        rb.record_attempt(attempt, Path(outcome["log_dir"]) if outcome.get("log_dir") else None,
                                           outcome, started)
                        rb.atomic_save(state_path, attempt)
                        recovered = rb.recover_snapshot(work, tag)
                    if recovered["archive"] is None:
                        attempt.update({"status": "inconclusive", "error": recovered["error"]})
                        rb.atomic_save(state_path, attempt)
                        return attempt
                    stable = work / "repair.tar.gz"
                    shutil.copy2(recovered["archive"], stable)
                    if rb.archive_digest(stable) != recovered["sha256"]:
                        attempt.update({"status": "inconclusive", "error": "digest mismatch"})
                        rb.atomic_save(state_path, attempt)
                        return attempt
                    attempt.update({"artifact": str(stable.relative_to(ROOT)),
                                    "artifact_sha256": recovered["sha256"],
                                    "agent_status": recovered["agent_status"]})
                    agent = rb.load_json(recovered["attempt_dir"] / "attempt.json")["data"][f"agent_{tag}"]
                    attempt["agent_cost"] = {k: agent[k] for k in ("steps", "tool_calls", "usage", "wall_time_ms")}
                    rb.atomic_save(state_path, attempt)
                stable = ROOT / attempt["artifact"]
                if not rb.valid_test_result(attempt.get("judge")):
                    result = await rb.run_artifact_test(
                        client, runtime, run, args, run_dir, work, attempt, family, model, 41,
                        stable, final=True, log_root=work / "judge")
                    attempt["judge"] = {"exit": result["exit"], "status": result["status"],
                                        "error": result["error"], "log_dir": result["log_dir"]}
                    attempt["status"] = ("complete" if rb.valid_test_result(attempt["judge"])
                                         else "inconclusive")
                    attempt["error"] = result["error"]
                    rb.atomic_save(state_path, attempt)
                status = (attempt.get("judge") or {}).get("status")
                print(json.dumps({"attempt": number, "status": status,
                                  "artifact": attempt.get("artifact")}), flush=True)
                if not rb.valid_test_result(attempt["judge"]):
                    return attempt
                if status == "pass":
                    target = task / "repair" / "record.json"
                    first = target.with_name("first-record.json")
                    if target.is_file() and not first.is_file():
                        rb.atomic_save(first, json.loads(target.read_text()))
                    promoted = dict(attempt)
                    promoted["status"] = "complete"
                    # Keep the invariant used by futures: a repair derives from R41.
                    promoted["source_artifact"] = record["rounds"][-1]["artifact"]
                    promoted["source_sha256"] = record["rounds"][-1]["artifact_sha256"]
                    promoted["source_artifact_sha256"] = record["rounds"][-1]["artifact_sha256"]
                    promoted["repair_round"] = number
                    promoted["previous_repair"] = attempt.get("source_artifact")
                    rb.atomic_save(target, promoted)
                    record["repair"] = {k: promoted.get(k) for k in
                                        ("status", "artifact", "artifact_sha256", "agent_status",
                                         "judge", "error", "source_artifact_sha256", "repair_round")}
                    rb.atomic_save(record_path, record)
                    return promoted
                source = (ROOT / attempt["artifact"]).resolve()
                judge = attempt["judge"]
                failure = rb.judge_log_text(judge, work / "judge")
            return {"status": "fail", "error": f"{rounds} repair rounds exhausted"}
        finally:
            await client.__aexit__(None, None, None)

    return await run()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-dir", required=True, type=Path)
    parser.add_argument("--family", required=True)
    parser.add_argument("--model", required=True)
    parser.add_argument("--api-model", help="wire model name for this route")
    parser.add_argument("--framework", choices=("shell", "codex", "codex-native", "claude-native", "pi"),
                        default="shell", help="agent harness (default: shell)")
    parser.add_argument("--model-api-env", action="append", default=[])
    parser.add_argument("--max-rounds", type=int, default=3,
                        help="total repair rounds allowed, including existing ones")
    parser.add_argument("--existing-rounds", type=int, default=0,
                        help="repair rounds already recorded under <task>/repair/")
    parser.add_argument("--max-output-tokens", type=int, default=16384)
    parser.add_argument("--secrets", type=Path,
                        default=Path(rb.os.environ.get("SPCB_SECRETS", ROOT / ".secrets")))
    options = parser.parse_args()
    if not 0 <= options.existing_rounds < options.max_rounds <= 3:
        parser.error("require 0 <= existing rounds < max rounds <= 3")

    rb.SECRETS = options.secrets
    routes = {model: Path(path) for model, _, path in
              (pair.partition("=") for pair in options.model_api_env) if model and path}
    registry = {row["family"]: row for row in rb.registry()[1]}
    family = registry[options.family]
    result = asyncio.run(repair(options.run_dir.resolve(), family, options.model, routes,
                                options.max_rounds, options.max_output_tokens,
                                options.existing_rounds + 1, options.api_model,
                                options.framework))
    print(json.dumps(result, indent=2)[:2000])
    return 0 if result.get("status") == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
