# Future 3 — Record every version stage change

The model registry is complete (rounds 1–18, 41): versions move through
`development → staging → production` with `PromoteVersion`, promoting a version to
production archives the previous production version in the same atomic update,
undeclared transitions are rejected without mutation, and everything persists to the
data directory, reloads in `NewRegistry`, and exports through `ExportJSON`.

Add exactly one capability: a persisted audit trail of each version's stage changes.

## API

```go
type StageChange struct {
	From      Stage
	To        Stage
	Automatic bool
}

func (r *Registry) StageHistory(modelName string, versionNum int) ([]StageChange, error)
```

`StageChange` is exported with exactly these three fields; JSON tags and struct
layout beyond that are up to the implementation.

## Contract

- A newly created version has an empty history. Creating versions and updating a
  version's metrics, tags, or configuration never add history entries.
- Every successful `PromoteVersion` appends one entry
  `{From: previous stage, To: target stage, Automatic: false}` to the promoted
  version's history.
- When a promotion to production archives the previous production version, that
  version gets one entry `{From: StageProduction, To: StageArchived, Automatic: true}`.
  Both histories are written by the same atomic persisted update as the stage
  changes themselves. Versions that were already archived or not in production
  gain no entry.
- Rejected promotions (undeclared transition, unknown stage, unknown version,
  unknown model) record nothing and change no file.
- `StageHistory` returns the entries oldest first as a detached, non-nil slice
  (empty when the version never changed stage). Mutating the returned slice never
  affects later reads.
- The history survives reopening a registry on the same directory, and entries
  keep accumulating afterward. Deleting a model deletes its histories; registering
  the same name again starts with empty histories.
- `ExportJSON` keeps its published contract (models by name, versions descending,
  canonical and byte-identical for equivalent registries): repeated exports are
  identical, and an export taken after reopening the registry is byte-identical to
  the export taken before. Whether the history appears in the export is not
  specified.

## Errors

`StageHistory` returns an error for an unknown model or an unknown version.

## Regression scope

Registration, version creation and retrieval, listing, lifecycle rules and
exclusivity of production, `GetVersionByStage`, metric/tag/config updates, model
deletion, and the entire experiment tracker must remain unchanged.

## Test

`tests/run.sh` runs from the candidate `app` directory. A table of promotion steps
(valid, undeclared, unknown stage, unknown version, automatic archival) checks the
histories of every version after each step and that rejected steps leave files
untouched. Further tests check that other mutations add nothing, detached returns,
reopen persistence with continued accumulation, byte-identical exports across
reopen, and deletion plus re-registration of a model.
