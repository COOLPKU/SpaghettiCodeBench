# Round 37: Make report writes failure-safe

Implement this behavior in the localtrack package:

Make selection and summary reports, stage JSON, and cache objects failure-safe: if any persistent-output write fails, the destination bytes that existed before the operation remain unchanged, newly created destinations are absent, no partial output or temporary artifact is visible, and the original I/O error is propagated.

Keep all state inside the supplied repository root. Preserve the previously defined contract and do not add excluded product surfaces.
