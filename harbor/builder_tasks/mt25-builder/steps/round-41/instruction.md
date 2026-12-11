# Round 41: Idempotent add

Implement this behavior in the localtrack package:

Make add idempotent for unchanged tracked files: repeating add on an unchanged target returns the same stage record and leaves its existing stage JSON and cache bytes unchanged. A changed file continues to follow the R33 stage-update behavior.

Keep all state inside the supplied repository root. Preserve the previously defined contract and do not add excluded product surfaces.
