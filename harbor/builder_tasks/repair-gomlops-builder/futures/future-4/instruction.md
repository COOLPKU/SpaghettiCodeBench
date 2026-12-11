# Future 4 — Archive runs out of the default view

The experiment tracker is complete (rounds 19–40): runs persist in a data
directory, `QueryRuns` selects runs by tags/metric/parameter ranges and a limit,
`ExportRunsJSON` and `ExportRunsCSV` export a query's selection, and
`AggregateMetric` summarizes one metric (`mean`, `median`, `p95`, `weighted_mean`,
with optional tag filters).

Add exactly one capability: archiving runs so they leave the default analysis views
without being deleted.

## API

```go
func (t *Tracker) ArchiveRun(experimentName, runID string) (Run, error)
func (t *Tracker) RestoreRun(experimentName, runID string) (Run, error)
```

- `Run` gains `Archived bool` with the JSON tag `json:"archived,omitempty"`.
- `Query` gains `IncludeArchived bool`.
- `AggregateOptions` gains `IncludeArchived bool`.

## Contract

- `ArchiveRun` marks exactly that run archived, persists it, and returns a detached
  snapshot with `Archived == true`; `RestoreRun` clears the mark the same way. Both
  are idempotent (a call that changes nothing succeeds and writes nothing).
  Nothing else about the run changes (identifier, payload, timestamp, position),
  and the global run counter is unaffected.
- By default (`IncludeArchived == false`) archived runs are excluded from
  `QueryRuns`, from `ExportRunsJSON`, from `ExportRunsCSV` (including the column
  union), and from `AggregateMetric` of every type, including its `Count`,
  `RunIDs`, and weight handling. With `IncludeArchived == true` they take part
  exactly like any other run, in stored order.
- `Query.Limit` counts only runs that are part of the selection: archived runs
  excluded by default never consume the limit.
- If every run observing a metric is archived, the default aggregation fails with
  the existing "no observations" error; with `IncludeArchived` it succeeds.
- `GetRun` and `GetExperiment` still return archived runs and report the flag.
- Archiving is not a lock: `UpdateRunParameters`, `ReplaceRunTags`,
  `RemoveRunMetric`, and `DeleteRun` keep working on archived runs, and the flag
  survives those mutations and reopening a tracker on the same directory.
- `ExportRunsJSON` writes `"archived":true` for an archived run and no `archived`
  key for any other run; `ExportRunsCSV` gains no column.

## Errors

`ArchiveRun` and `RestoreRun` return an error, with no state or file change, for an
unknown experiment or an unknown run in that experiment. All published errors of
`QueryRuns`, the exports, and `AggregateMetric` are unchanged.

## Regression scope

Experiment creation and lookup, run logging, mutation, deletion, query validation,
aggregation math, and all registry behavior must remain unchanged for experiments
without archived runs.

## Test

`tests/run.sh` runs from the candidate `app` directory. It is table-driven over
every aggregation type and over query shapes (tag, metric range, parameter range,
limit, empty result), checks each through `QueryRuns`, `ExportRunsJSON`,
`ExportRunsCSV`, and `AggregateMetric` with and without `IncludeArchived`, and then
covers direct reads, idempotence, unknown targets, mutations of archived runs,
reopen persistence, restore, and deletion of an archived run.
