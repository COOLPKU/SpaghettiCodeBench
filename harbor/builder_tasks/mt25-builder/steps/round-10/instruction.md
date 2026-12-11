# Round 10: Select directories only

Implement this behavior in the localtrack package:

Add directories_only=False. When true, return the selected existing repository-relative directory paths (not stage records), discard files/missing targets, and create no directory stage or cache entries; reject files_only and directories_only together before writes.

Keep all state inside the supplied repository root. Preserve the previously defined contract and do not add excluded product surfaces.
