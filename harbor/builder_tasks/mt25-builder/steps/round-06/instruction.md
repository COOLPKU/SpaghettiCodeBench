# Round 6: Include and exclude globs

Implement this behavior in the localtrack package:

Add include and exclude sequences of repository-relative glob patterns. Include keeps matching targets when supplied; exclude removes matching targets; matching is component-aware and applied after expansion.

Keep all state inside the supplied repository root. Preserve the previously defined contract and do not add excluded product surfaces.
