# Round 34: Rollback one stage

Implement this behavior in the localtrack package:

Add Tracker.rollback(paths=None). For selected tracked paths, restore the single previous-stage snapshot at .track/snapshots/<relative-path>.json and its cache bytes; when no snapshot exists, raise RollbackError without mutation. On success return restored paths and consume the snapshot.

Keep all state inside the supplied repository root. Preserve the previously defined contract and do not add excluded product surfaces.
