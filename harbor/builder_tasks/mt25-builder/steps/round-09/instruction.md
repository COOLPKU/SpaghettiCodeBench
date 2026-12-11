# Round 9: Select regular files only

Implement this behavior in the localtrack package:

Add files_only=False. When true, keep existing regular files and discard directories and missing targets after safe resolution; preview remains read-only.

Keep all state inside the supplied repository root. Preserve the previously defined contract and do not add excluded product surfaces.
