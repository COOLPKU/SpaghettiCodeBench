# Round 35: Rollback all selected stages atomically

Implement this behavior in the localtrack package:

Extend rollback(paths=None) so a multi-path rollback preflights every selected snapshot and cache, then restores all selected source/stage pairs as one all-or-nothing operation; if any restore fails, every selected source and stage retains its exact pre-call bytes and no temporary artifact remains.

Keep all state inside the supplied repository root. Preserve the previously defined contract and do not add excluded product surfaces.
