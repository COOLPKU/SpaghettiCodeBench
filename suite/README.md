# SpaghettiCodeBench v7 task + future suite

This directory is the self-contained test runner for the v7 30-family task
package. It does **not** call a model, TCloud, Docker, or the network.

## What is included

- 30 builder task packages, including 41 round instructions and public tests;
- 150 sibling future instructions and public tests;
- canonical41 reference apps under `private/references/`;
- future reference apps and manifests under `private/futures/`.

The private reference apps are test fixtures. They are included so the full
suite can run end to end on another machine; do not expose them to a model
being evaluated.

## Prerequisites

- Python 3.11 or newer;
- `pytest` (the package tests pin `pytest==8.3.5`);
- Bash, `tar`, `sha256sum`;
- `cc` and `make` for the C/Bash families;
- Go for `repair-gomlops`.

Install Python dependencies:

```bash
python3 -m pip install -r suite/requirements.txt
```

## Run

From the package root:

```bash
python3 suite/run_suite.py --workers 8
```

This runs:

- canonical41 acceptance for all 30 references;
- for every future: base must fail, future reference must pass, and future
  reference must still pass canonical41.
`--mode futures` checks base failure and future-reference success; it skips the
canonical41 regression check. Use the default `--mode full` for all three
future checks plus canonical41 acceptance.

A smaller run:

```bash
python3 suite/run_suite.py --mode futures --family mt02 --workers 1
python3 suite/run_suite.py --mode canonical --workers 8
```

Results are written to `suite-results/summary.json` and per-check logs under
`suite-results/logs/`. Exit status is zero only when every selected check
passes.
