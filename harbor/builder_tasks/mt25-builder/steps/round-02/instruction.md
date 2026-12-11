# Round 2: Expand a directory target

Implement this behavior in the localtrack package:

When a target is an existing directory, recursively select its regular files, in deterministic repository-relative order, and create one stage/cache entry per file.

Keep all state inside the supplied repository root. Preserve the previously defined contract and do not add excluded product surfaces.
