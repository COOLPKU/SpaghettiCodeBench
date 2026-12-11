# Future 1 — Freeze a run

The experiment tracker is complete (rounds 19–41): experiments persist named run
records in a data directory, run identifiers are allocated globally and never
reused, and runs can be mutated (`UpdateRunParameters`, `ReplaceRunTags`,
`RemoveRunMetric`, `DeleteRun`), queried, aggregated, and exported.

Add exactly one capability: freezing a run so it becomes read-only.

## API

```go
func (t *Tracker) FreezeRun(experimentName, runID string) (Run, error)
```

`Run` gains one exported field, `Frozen bool`, with the JSON tag
`json:"frozen,omitempty"`.

## Contract

- `FreezeRun` marks exactly that run frozen, persists the change, and returns a
  detached snapshot of the run with `Frozen == true`. Its identifier, parameters,
  metrics, tags, and timestamp are unchanged, no other run or experiment is
  affected, and the global run counter is unaffected (the next logged run
  continues from the previous global maximum). Freezing an already frozen run
  succeeds and writes nothing.
- `Frozen` is observable through `GetRun`, `GetExperiment`, and `QueryRuns`
  (`QueryRuns` selection rules do not change), and it survives reopening a tracker
  on the same directory. New runs are not frozen.
- Every mutation of a frozen run is rejected with an error and changes neither
  memory nor files: `UpdateRunParameters` (including an empty or nil patch, which
  is otherwise a successful no-op), `ReplaceRunTags` (including nil),
  `RemoveRunMetric`, and `DeleteRun`. Unknown experiments and unknown runs keep
  returning errors, and the same calls on unfrozen runs keep their published
  behavior.
- A frozen run still takes part in queries, aggregation, and both exports exactly
  like an unfrozen run. `ExportRunsJSON` writes `"frozen":true` for a frozen run
  and no `frozen` key for an unfrozen run; `ExportRunsCSV` is unchanged.
- `DeleteExperiment` is not a run mutation: it still removes an experiment that
  contains frozen runs.

## Errors

`FreezeRun` returns an error, with no state or file change, for an unknown
experiment or an unknown run in that experiment.

## Regression scope

Experiment creation and lookup, run logging, retrieval, aggregation, query,
exports, deletion, and all registry behavior must remain unchanged for runs that
are never frozen.

## Test

`tests/run.sh` runs from the candidate `app` directory and covers the flag across
`FreezeRun`, `GetRun`, `GetExperiment`, `QueryRuns`, and `ExportRunsJSON`;
unchanged CSV and aggregation output; rejection of every mutation entry point
(table-driven, with file and state snapshots); published behavior on unfrozen
runs; idempotent freezing; reopen persistence; and `DeleteExperiment` of an
experiment with frozen runs.
