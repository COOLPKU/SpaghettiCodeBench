# Task and future format

Every family is one directory under `harbor/builder_tasks/`; every family also
has a private future set under `private/futures/`.

```
harbor/builder_tasks/<id>/
  task.toml                  Harbor task metadata, resources, 41 steps
  provenance.json            source lineage for this family
  environment/
    Dockerfile
    app/                     R0: empty namespace plus toolchain metadata
  steps/round-N/instruction.md
  tests/
    preflight.sh|py          R0 scaffold/runtime check
    round-N/                 public test for round N
    acceptance/              canonical41 acceptance suite
    test.sh                  container entrypoint for public tests
  futures/future-N/
    instruction.md
    tests/run.sh             public, deterministic, offline
private/
  references/<id>/round-N/app/   reference prefix after round N
  futures/<family>/
    manifest.json
    future-N/app/            canonical41 plus exactly one future delta
```

## Registry (`tasks.json`)

`schema_version = spaghetticodebench.package_registry.v1`. Each family entry
names the `family`, task `id`, `test_kind` (`pytest`, `python`, `shell`, `go`),
bound `runtime_image`, R0 `preflight` path and the ordered 41 `steps`
(round + instruction path).

`binding.json` maps task ids to runtime images. All 30 families run as one
panel; `--family` narrows a run to explicit family names or package ids. The
offline suite always checks all 30 families.

## Round instruction

One primary behavior delta per round, written as a short contract:

- what to add or change, in the product namespace;
- an observable input/output contract with concrete examples;
- errors and side effects, including ordering and non-mutation;
- "preserve earlier published behavior" plus any regression scope that matters.

Public tests live in `tests/rounds/round-N/`. Acceptance runs every round test
against the final tree.

## Future instruction

A future is a maintenance task on the finished canonical41 API, not a round 42.
It states:

- the starting API elements it relies on;
- exactly one new capability, with its API and observable contract;
- error and boundary behavior;
- regression scope, naming the earlier behavior a correct change must not break.

The tests are table-driven over the affected entry points and assert published
behavior only. A future must fail on the untouched canonical41 base, pass on its
reference app, and leave the reference app passing canonical41.

## Future manifest

`private/futures/<family>/manifest.json` records, per future:

| Field | Content |
|---|---|
| `future` | 1..5 |
| `requirement` | one-sentence contract |
| `independent_behavior` | why this future does not overlap its siblings |
| `app` | reference app path (canonical41 plus one delta) |
| `test` | public test entrypoint |
| `base_fails`, `reference_passes`, `canonical41_passes` | qualification outcomes |
| `contract_revision` | optional clarification history |
| `test_revisions` | test-only corrections with reasons |
| `redesign` | optional replacement record: old requirement and reason |

## Authored contracts (`design/families/*.json`)

Per-family design record: namespace, vertical slice, excluded upstream surfaces,
risk notes, source lineage, 41 rounds and five futures. These files are the
written design record; the executable contracts are the instructions and tests.

## Reference trees

`private/references/<id>/round-N/app` is the reference implementation after round
N. `round-41/app` is canonical41. Future reference apps copy canonical41 exactly
and add one delta; they are never built on another future's output. Reference
trees are evaluator-private and must not be visible to a model under evaluation.
`suite/run_suite.py` and `qualify_futures.py` explain how they are used.
