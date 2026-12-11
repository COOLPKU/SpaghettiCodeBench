# Round 32: Report clean and changed status

Implement this behavior in the localtrack package:

Add Tracker.status(targets=None). For tracked paths report clean when current file digest equals stage digest, changed when it differs, and missing when the path no longer exists; return deterministic path-sorted records.

Keep all state inside the supplied repository root. Preserve the previously defined contract and do not add excluded product surfaces.
