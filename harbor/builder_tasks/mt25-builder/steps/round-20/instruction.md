# Round 20: Require a nonempty match

Implement this behavior in the localtrack package:

Add require_matches=False. When true, raise SelectionError if final selection is empty, before stage/cache/report writes; false permits an empty result.

Keep all state inside the supplied repository root. Preserve the previously defined contract and do not add excluded product surfaces.
