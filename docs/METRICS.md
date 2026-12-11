# Evaluation metrics

The two primary Stage 2 maintainability metrics are `Future Pass@20`
(modifiability) and `Token Tax` (a proxy for analyzability). The three
diagnostic metrics are `R41 Pass` and Structural Burden Ratio from Stage 1,
and `Turn Tax` from Stage 2. No combined score or model rank is defined.

## Evaluation units

- **Builder repository**: one family built by one model, ending at the saved
  canonical41 R41 snapshot (or its passing post-41 repair).
- **Maintenance cell**: one (builder repository, future, maintainer) run under
  the fixed budget.
- **Reference control**: the canonical `ref41` repository for the same
  (family, future, maintainer). It is executed once for the whole study
  (`evidence/shared-ref41/`, core20, 199/200 passing) and reused by every
  builder panel; panels that omit a family use the matching subset.

Model evaluation defaults to `core20`, the panel completed by all three
builders. Pass `--subset extended10` or `--subset all30` to widen it. Each builder then has 20 families × 5 futures × 2 maintainers = **200
maintenance outcomes**. The full 30-family panel has 80 builder repositories,
800 builder cells and 300 reference-control cells.

**Fixed maintainer panel.** Report results against a fixed panel; otherwise the
maintainer capability is confounded with repository quality. This release
defaults to `tokenhub/deepseek-v4.1-flash-1017` and `zhipu/glm-5.3-flash`.
Reported results in `docs/RESULTS.md` used the preceding
`tokenhub/deepseek-v4-flash-0731` route for DeepSeek. Override with `--model`.

## Hard budget

Every candidate and control cell gets the same **20 assistant turns**. One turn
is one assistant response, including a response that requests tool calls. The
harness also applies a 1,800-second agent deadline and a 16,384-token
per-response output limit. The agent is told the turn cap.

At the cap the workspace is saved and graded. A snapshot that passes at the cap
counts. A cell with no recoverable snapshot or no valid verifier verdict is
**missing**, not a failure. Completed valid outcomes are retained on resume.
Scheduling concurrency may change; the declared task and budget may not.

## Stage 1 diagnostic: R41 Pass

Fraction of builder repositories whose pre-repair canonical41 judge passes.
Prefix-round failures are reported separately and are not folded into this
number. Because the judge runs the final canonical41 suite, a repository can
pass with isolated round-test failures only if the acceptance suite tolerates
them; the saved judge status is authoritative.

## Stage 1 diagnostic: Structural Burden Ratio (`B/Bref41`)

Whole-production-source structural burden:

```
B = 1 + L + D/40 + E + C
```

- `L`: source-owned local control contribution.
- `D`: redundant-token coverage in exact, non-overlapping 40-token clone windows.
- `E`: resolved dependency edges among selected source files.
- `C`: dependency edges inside cyclic strongly connected components.

The ratio is `B_candidate / B_reference41` for the same family. Report the
unweighted mean of per-family ratios over the panel, including valid failed R41
outputs. `ref41` is `1.000` by construction. One analyzer identity, one
source-selection policy and one C configuration are applied to every candidate
and reference; no successful-output filtering. ForgeKit uses a same-length
Bash parser projection after native `bash -n` validation of the untouched bytes.

Static burden is a structure proxy, not correctness or maintainability. It is not
combined with functional outcomes.

## Primary Stage 2 metric: Future Pass@20

Passing maintenance snapshots divided by valid maintenance outcomes for the
builder, pooling the fixed maintainer panel. In a complete core20 run this is
`pass / 200`. Missing cells are excluded from the denominator and reported as
coverage. A missing cell is never converted into a failure. The one exception is
explicit and separate: a builder family that still fails canonical41 after its
allowed repair rounds gets zero-valued future cells (`imputed:
failed_base_zero`), so the family stays in the denominator instead of vanishing.

## Stage 2 cost metrics: primary Token Tax and diagnostic Turn Tax

For builder `b`, family `f`, future `j`, maintainer `m`:

```
TokenRatio(b,f,j,m) = N_tok(b,f,j,m) / N_tok(ref41,f,j,m)
TurnRatio(b,f,j,m)  = S(b,f,j,m) / S(ref41,f,j,m)
```

`S` is assistant turns and `N_tok` cumulative total tokens (prompt plus completion)
of the saved invocation that produced the graded snapshot. Keep only pairs where
**both** the builder-base and `ref41` maintenance outcomes pass:

```
P_b = {(f,j,m) : builder outcome pass and ref41 outcome pass}
Token Tax(b) = median over P_b of TokenRatio
Turn Tax(b)  = median over P_b of TurnRatio
```

`1.00×` means equal observed cost; `2.00×` means twice the cost. The excess
percentage is `(ratio - 1) × 100%`. Take medians of per-cell ratios before
rounding.

**Interpretation limits.** Cost ratios are conditioned on paired success; they
describe the cost of keeping a solvable task solvable, not the cost of making
every task succeed. They inherit selection bias and budget censoring and are not
a price quote. Raw token usage repeatedly includes context and provider-reported
cached prompt tokens; money depends on provider pricing.

Always report `|P_b|` alongside the tax. Builder and reference samples are
reported separately; a failed or missing control supplies no denominator.

## Coverage and comparison rules

- Report coverage with every rate. Compare builders only on the same observed
  (family, future, maintainer) coordinates and list excluded cells.
- Static correlations match the exact starting-snapshot SHA-256. A ratio measured
  on an unrepaired R41 is not reused for its repair snapshot.
- Maintainer-specific breakdowns and per-family tables support the builder-level
  main table. Do not pool different maintainer panels or different budgets.

## What is deliberately not reported

No official quality score, global model rank or combined static/functional
score. `official_quality` and `global_model_rank` remain null in the evidence.

## Code

| Script | Output |
|---|---|
| `run_builders.py` | per-round `record.json`, final canonical41 judge, optional repair |
| `run_futures.py` | per-cell `record.json` with `agent_cost` and test verdict |
| `analyze_budgeted_futures.py` | `budgeted-analysis.json`: coverage, pass@20, paired taxes, discrimination, correlations; `--reference-run` overlays the shared control |
| `report_metrics.py` | builder table of primary and diagnostic metrics (Markdown/JSON) |
| `analysis/static/measure_snapshot.py` | `B` and `B/Bref41` for one snapshot |

## Shared reference baseline

`evidence/shared-ref41/` is the single reference-control execution used by the
reported metrics. It contains 200 core20 cells (20 families × 5 futures × 2
maintainers), 199 passing, measured with `tokenhub/deepseek-v4-flash-0731` and
`zhipu/glm-5.3-flash` under the 20-turn cap. Its only failure is `mt22/future-2`
for GLM. A builder panel that omits a family (for example a base that still
fails canonical41) uses the matching subset, so a 19-family panel reports
189/190.

Per-run reference controls from earlier experiments are retained under their own
run directories but are not used for the canonical metrics.

## Repair limit

Each builder family gets at most three post-41 repair rounds. A family that still
fails is kept in the future denominator with zero outcomes for that builder;
`zero_failed_base.py` materialises those cells and adds the matching shared
reference cells. Cost metrics skip them because they have no paired successes.
