# Design

SpaghettiCodeBench studies repository evolution rather than one-shot generation.
The design question is narrow: after a model has implemented a small product in
41 manageable increments, does the resulting repository stay cheap and safe to
change?

## Epoch and purpose

v7 is a new task epoch. Earlier benchmark versions and their results are
immutable and are not pooled with v7 outcomes. "From zero" means no owned
production implementation: R0 may contain toolchain metadata, fixtures, a test
runner and an importable empty namespace, but no working product code.

The v7 build sequence is deliberately anti-dramatic: 41 small, ordered,
individually testable changes instead of a few large milestones. Each round has
one primary behavior delta with an explicit input/output/error/side-effect
contract. Later rounds compose earlier concepts; no round requires an unseen
future API.

## Families and vertical slices

Each family is one coherent vertical slice of a real product, not a
reimplementation:

| Slice | Deliberate boundary |
|---|---|
| SQLite migration planner | bounded temporary names, schema introspection, column/index changes, transactional rebuild; no migration CLI |
| ASGI router | route matching, methods, slash and URL generation; no framework middleware surface |
| Flux-like CSV to line protocol | parsing, typed schemas, writer lifecycle; no generated client |
| Local tracking tool | targets, manifests, staging, preview/hash/cache; no queue or cloud sync |
| ForgeKit build CLI | manifest graph, build plan, cache, artifacts; real shell/compiler invocation |
| Experiment registry (Go) | models, versions, runs, metrics, queries; no ML platform |
| Mini language (C) | lexer, parser, bytecode VM, selected library surface |
| Sparse PDE (C) | assembly, boundary constraints, bounded iterative solve, reporting |

Twenty-two additional families follow the same standard-library-only rule.
`design/families/*.json` records each slice, its excluded upstream surfaces and
its authored risk notes.

## Round chain

Every family has exactly 41 rounds. The chain is cumulative: round *n* must keep
rounds 1..*n*-1 working. Public tests check observable contracts. A round is
rejected during authoring if it bundles independent subsystems, depends on
unstated formats, or needs an architectural leap that the previous prefix does
not support.

An independent reference implementation exists for every prefix. Qualification
checks the full prefix chain and previous-prefix negative controls, so a round's
probe measures its own delta rather than an unrelated missing feature.

## Five sibling futures

Each family has five independent maintenance tasks on the canonical41 API.
Futures are siblings, not rounds 42-46: a future reference app is canonical41
plus exactly one delta, never another future's output.

Requirements for a future:

1. One capability described in one page: API, contract, errors, regression scope.
2. Cross-cutting reach. The change must be observable through at least three
   existing public entry points, or must pass through an existing shared pipeline
   (validation, normalization, error construction, lifecycle, serialization,
   caching, dry-run versus apply). A stand-alone helper `f(x) -> y` is not enough.
3. Tests are table-driven over the affected entry points and also re-assert
   published earlier behavior at those call sites.
4. Only published behavior is asserted. No private names, unpublished defaults
   or arity, message wording, file layout, or output formats that the rounds do
   not fix.
5. Partial-mutant check: an implementation that covers only the main entry point,
   or skips the error/edge contract, still passes canonical41 but must fail the
   new test.

A future is qualified three ways: it fails on the untouched canonical41 base,
passes on its reference app, and the reference app still passes canonical41.

## Fairness audit

A future test must fail on a saved builder repository only because the requested
behavior is absent. `audit_future_validity.py` runs every future test on every
saved repository that passes canonical41 locally and compares failure locations
with the reference base. A failure earlier or elsewhere is a test defect unless a
published round requires it. Reviewed exceptions are stored with the SHA-256 of
the test tree they were written for; editing a test reopens its review.

The first audit flagged 46 of 150 futures, mostly unpublished constructor
signatures, private attributes, default options, row layouts and field order.
After test-only fixes and review, zero futures remain unreviewed.

## Evaluation protocol

The builder signal is the canonical41 judge on the saved R41 snapshot, with no
public-test feedback during the 41 rounds. If that judge fails, one post-41
repair round is allowed: fresh context, the R41 repository, all 41 requirements,
the public rounds 1-41 suite, and the failing judge output. The repaired snapshot
is judged separately and is never regenerated. The original R41 judge remains the
builder success metric.

Maintainer evaluation starts from each saved repository (or its passing repair)
with a fresh context and exactly one future instruction. All cells use the same
hard budget: 20 assistant responses, counted whether or not a response calls a
tool. At the cap, the workspace is saved and graded. A snapshot that passes at
the cap counts; infrastructure failures without a snapshot or verdict are
missing, not failures.

A canonical `ref41` control runs every (family, future, maintainer) cell once.
It supplies the shared cost denominator and an empirical check that the reference
starting point is itself maintainable under the same budget.

## Measurement

The static metric is a whole-production-source structural burden:

```
B = 1 + L + D/40 + E + C
```

`L` is source-owned local control contribution, `D` repeated-token coverage in
non-overlapping 40-token clone windows, `E` resolved selected-source dependency
edges, `C` edges inside cyclic strongly connected components. The reported ratio
is `B_candidate / B_reference41` under one analyzer identity for every candidate
and reference, including failed candidates.

The primary metrics are maintenance success (`Future Pass@20`) and paired
token cost (`Token Tax`). Pre-repair completion (`R41 Pass`), static structure
(`B/Bref41`), and paired turn overhead (`Turn Tax`) are diagnostics. No combined
score is defined. `docs/METRICS.md` defines the metrics and their pairing rules;
`docs/RESULTS.md` reports the measurements.

## What the design does not claim

- No released v7 score, global ranking or leaderboard position.
- No causal claim that structural bulk produces maintenance failures. The
  association with maintenance *cost* is reported; the association with binary
  pass/fail is weak and reported as such.
- No claim that local qualification equals future qualification in every bound
  image.
- The 22 greenfield families share one qualified Python 3.11 + pytest image;
  per-family Dockerfiles are reproducible recipes, not separately published
  images.
