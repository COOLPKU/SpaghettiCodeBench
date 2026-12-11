# Round 26: Return preview details

Implement this behavior in the localtrack package:

Add preview_details=False. With preview=True and preview_details=True return entries {path, kind, size}; kind is file, directory, or missing and size is file bytes or null. The default preview list remains unchanged.

Keep all state inside the supplied repository root. Preserve the previously defined contract and do not add excluded product surfaces.
