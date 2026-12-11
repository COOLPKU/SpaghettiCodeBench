# Round 25: Return read-only preview paths

Implement this behavior in the localtrack package:

Add preview=False. With preview=True return selected repository-relative paths and perform no stage, cache, or source mutation; selection reports may still be enabled in later rounds.

Keep all state inside the supplied repository root. Preserve the previously defined contract and do not add excluded product surfaces.
