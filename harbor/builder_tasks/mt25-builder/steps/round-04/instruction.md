# Round 4: Enforce repository boundaries

Implement this behavior in the localtrack package:

Resolve every selected path against root and reject absolute outside paths, '..' escapes, and symlinks resolving outside root with PathError before reading or writing any state; in-root symlinks are allowed only when their resolved file is in root.

Keep all state inside the supplied repository root. Preserve the previously defined contract and do not add excluded product surfaces.
