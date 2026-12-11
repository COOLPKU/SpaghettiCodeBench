# Round 21: Read text manifests

Implement this behavior in the localtrack package:

Add manifest=<path>, manifest_format='text'. Read nonblank, non-comment UTF-8 lines as target paths and combine them with explicit targets before normal selection; manifest path itself is not a target.

Keep all state inside the supplied repository root. Preserve the previously defined contract and do not add excluded product surfaces.
