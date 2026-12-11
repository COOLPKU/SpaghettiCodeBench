# Future 5 — Metric gate for production promotion

The model registry is complete (rounds 1–18, 41): versions move through
`development → staging → production` with `PromoteVersion`, a promotion to
production archives the previous production version in the same atomic update,
undeclared transitions are rejected without mutation, version metrics can be
patched with `UpdateVersionMetrics`, and every model persists to the data directory,
reloads in `NewRegistry`, and exports through `ExportJSON`.

Add exactly one capability: a per-model promotion gate that production promotions
must pass.

## API

```go
func (r *Registry) SetPromotionGate(modelName, metricName string, minValue float64) error
func (r *Registry) ClearPromotionGate(modelName string) error
```

No other exported API is required; how the gate is stored or whether it is visible
in `Model` values or in `ExportJSON` is up to the implementation.

## Contract

- While a model has a gate, `PromoteVersion` to `StageProduction` succeeds only if
  the version carries `metricName` and its value is **at least** `minValue`
  (inclusive). A missing metric never passes, whatever `minValue` is, exactly as
  missing metrics never match a metric filter (round 8).
- The gate is evaluated at promotion time against the version's current metrics, so
  a later `UpdateVersionMetrics` can make a previously rejected version pass.
- A promotion rejected by the gate fails with an error and changes nothing: no
  stage changes, in particular the current production version is **not** archived,
  and no file changes. Transitions to staging and every other published lifecycle
  rule are unaffected by the gate, and versions already in production are not
  touched when a gate is set.
- `SetPromotionGate` replaces any previous gate of that model. The gate belongs to
  one model only. It persists in the data directory and applies after reopening a
  registry, and it must keep applying after any other write to the model
  (`CreateVersion`, `UpdateVersionMetrics`, `UpdateVersionTags`,
  `UpdateVersionConfig`, other promotions, registering other models).
- `ClearPromotionGate` removes the gate (persistently); clearing a model that has
  no gate succeeds and writes nothing.
- `DeleteModel` removes the gate with the model: registering the same name again
  starts without a gate, also after reopening.
- `ExportJSON` keeps its published contract: repeated exports are byte-identical, and
  an export taken after reopening the registry equals the export taken before.

## Errors

`SetPromotionGate` returns an error, with no state or file change (an existing gate
stays in force), for an unknown model, an empty `metricName`, or a `minValue` that is
NaN or infinite. `ClearPromotionGate` returns an error for an unknown model.

## Regression scope

Registration, version creation and retrieval, listing, lifecycle rules, exclusivity
of production, metric/tag/config updates, model deletion, and the entire experiment
tracker must remain unchanged for models without a gate.

## Test

`tests/run.sh` runs from the candidate `app` directory. A table covers thresholds
(above, exactly at, below, missing metric with positive/zero/negative minimum,
negative values) and checks stages, files, and reopen after each decision. A second
table applies every other kind of write between configuring the gate and promoting
(with and without reopen), and a third test covers configuration errors,
replacement, clearing, export stability, and deletion plus re-registration.
