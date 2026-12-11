# Round 24: Select a named JSON array

Implement this behavior in the localtrack package:

Add manifest_json_key=None. For JSON object manifests, when a key is supplied require that exact key to exist and contain an array of strings; a key without JSON format is invalid. Without a key retain array-only JSON behavior.

Keep all state inside the supplied repository root. Preserve the previously defined contract and do not add excluded product surfaces.
