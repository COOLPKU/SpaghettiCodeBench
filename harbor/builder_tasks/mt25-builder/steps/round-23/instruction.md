# Round 23: Apply a manifest root

Implement this behavior in the localtrack package:

Add manifest_root=None. Resolve manifest entries relative to this in-root directory, reject absolute/traversal roots and entries escaping root, and preserve repository-relative output paths.

Keep all state inside the supplied repository root. Preserve the previously defined contract and do not add excluded product surfaces.
