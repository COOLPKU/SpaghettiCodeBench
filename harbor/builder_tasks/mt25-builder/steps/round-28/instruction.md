# Round 28: Write selection manifests atomically

Implement this behavior in the localtrack package:

Add selection_manifest=None. After successful selection (including preview and empty selection), write UTF-8 JSON {targets:[relative paths]} as one all-or-nothing report update; on validation or operation failure the destination keeps its previous bytes and no partial report or leftover temporary artifact is visible.

Keep all state inside the supplied repository root. Preserve the previously defined contract and do not add excluded product surfaces.
