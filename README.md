# SpaghettiCodeBench — task package

[Paper (arXiv:2612.25624)](https://arxiv.org/abs/2612.25624) · [Dataset (Hugging Face)](https://huggingface.co/datasets/COOLPKU/SpaghettiCodeBench)

SpaghettiCodeBench measures whether a coding model can build a repository
through 41 cumulative requirements, and whether the repositories it leaves
behind are cheap and safe for a later model to maintain.

This repository is the public task package: the 30 task packages, the family
registry, the evaluator reference implementations, the offline verifier, the
execution engine and the evaluation entry points.

Paper: *Solving Tasks or Building Spaghetti Repositories? SpaghettiCodeBench:
Benchmarking Repository Maintainability Beyond Task Completion.*

## What is measured

**Builder track.** A model starts from an empty product namespace and implements
41 ordered, individually testable behavior changes. Each round must preserve
earlier behavior. The final repository is judged by canonical41 acceptance.

**Maintainer track.** Five independent futures are defined on the finished
canonical41 API. A maintainer model starts from a saved builder repository, gets
one future instruction and a hard budget (20 assistant turns). Its final
workspace is graded by the future's public test.

## Roster

30 families × 41 rounds = 1,230 builder requirements, plus 150 futures. All 30
families form one panel.

## Layout

```
harbor/builder_tasks/<id>/   task packages: task.toml, environment/ (app
                             scaffold + Dockerfile), steps/ (41 round
                             instructions), tests/ (public round tests and
                             canonical41 acceptance tests), futures/,
                             provenance.json
design/families/*.json       authored vertical-slice contracts and futures
private/references/<id>/     canonical41 reference implementations (evaluator)
private/futures/<family>/    future reference apps and manifests
tasks.json, binding.json     family registry and runtime image binding
suite/                       offline canonical/future verifier
runner/                      sandbox + agent execution engine
analysis/static/             B/Bref41 structural analyzer
docs/                        DESIGN.md, METRICS.md, TASKS.md

run_builders.py              builder registry, runs, judging, repair
run_futures.py               maintainer runs and budgeted matrix
spcb/                        helper CLIs (python3 -m spcb <command>):
                             qualify, audit, analyze, report, repair, zero,
                             pack, bind
```

## Requirements

Python 3.11+, `pytest==8.3.5`, Bash, `tar`, `sha256sum`, `cc`, `make`, and Go
for `repair-gomlops` (set `SPCB_GOROOT` or put `go` on `PATH`). Static
measurement additionally needs `requirements.txt`:

```bash
python3 -m pip install -r requirements.txt
```

Model runs additionally need a TCloud sandbox account and OpenAI-compatible
model routes. Secrets are read from `SPCB_SECRETS` (default `./.secrets`,
containing `ds_api_env.sh` and `sweagent_tcloud_env.sh`). The sandbox owner
comes from `TCLOUD_SANDBOX_OWNER_LIST`.

## Offline checks (no model calls)

```bash
python3 run_builders.py --stage validate     # registry gate, all 30 families
python3 suite/run_suite.py --workers 8       # 30 canonical41 + 150 future checks
python3 -m spcb qualify --family mt02        # one family, three-way future check
```

`validate` prints `{"valid": true, "families": 30, ...}`. The suite verifies
that every canonical41 reference passes, that every future test fails on the
untouched base, that it passes on the future reference, and that the future
reference still passes canonical41. Results go to `suite-results/summary.json`.

Runtime images ship unbound; bind them as shown in
[Running a model evaluation](#running-a-model-evaluation) before any
`--stage run`.

## Running a model evaluation

```bash
# 0. Bind the images you built; --stage run needs them.
python3 -m spcb bind --registry ghcr.io/<you>/spcb

# 1. Builder: validate, declare, then execute 41 rounds per family.
python3 run_builders.py --stage validate
python3 run_builders.py --stage declare --pilot-concurrency 4
python3 run_builders.py --stage run --run-dir runs/<builder-run>

# 2. Futures: 20-turn hard cap, reference control, one budget per maintainer.
python3 run_futures.py --stage declare \
    --builder-run runs/<builder-run> \
    --max-agent-steps 20 --reference-control --concurrency 20
python3 run_futures.py --stage run --run-dir runs/<future-run> --canary --concurrency 4
python3 run_futures.py --stage run --run-dir runs/<future-run> --per-model-concurrency 50
python3 -m spcb analyze runs/<future-run>
python3 -m spcb report runs/<future-run> --markdown table.md --json metrics.json

# 3. Static structural burden for a saved snapshot.
python3 analysis/static/measure_snapshot.py --family mt02 --model <name> \
    --candidate <snapshot.tar.gz> --reference private/references/mt02-builder/round-41/app
```

`--reference-control` executes the canonical `ref41` control inside the run;
`--reference-run <dir>` instead copies cells from an existing reference run.

## Metrics

| Tier | Metric | Meaning | Direction |
|---|---|---|---|
| Primary, Stage 2 | Future Pass@20 | maintenance success under the 20-turn cap across the fixed maintainer panel | higher |
| Primary, Stage 2 | Token Tax | median token ratio to matched `ref41` on paired successes | lower |
| Diagnostic, Stage 1 | R41 Pass | builder repositories passing the final canonical41 judge before repair | higher |
| Diagnostic, Stage 1 | Structural Burden Ratio (`B/Bref41`) | static burden `B = 1 + L + D/40 + E + C` relative to the family's `ref41` | lower |
| Diagnostic, Stage 2 | Turn Tax | median paired assistant-turn ratio to matched `ref41` | lower |

`Token Tax` and `Turn Tax` use only paired successes, so they measure the cost of
keeping a task solvable, not the cost of forcing a failing task through; report
the paired sample size with them. Definitions, formulas and caveats:
`docs/METRICS.md`.

## Caveats

- Runtime images ship unbound — see
  [Offline checks](#offline-checks-no-model-calls). 26 of the 30 task packages
  carry the `environment/Dockerfile` that builds their image; `mt01`, `mt05`,
  `mt25` and `repair-minicc` rely on a shared clean Python image described in
  `runtime_note`.

## License

MIT — see [`LICENSE`](LICENSE).
