# Round 33: Update changed stages

Implement this behavior in the localtrack package:

When add tracks a path already staged, replace its stage digest/size and add the new cache object if bytes changed. Before replacement, save exactly one previous-stage snapshot at .track/snapshots/<relative-path>.json with {version:1,path,digest,size,cache_path}; retain that snapshot and its cache object until the next successful update or rollback, then replace the snapshot with the newly superseded stage. Unchanged re-add is idempotent and does not create a new snapshot.

Keep all state inside the supplied repository root. Preserve the previously defined contract and do not add excluded product surfaces.
