# Round 27: Add SHA-256 preview details

Implement this behavior in the localtrack package:

Add preview_hashes=False. With preview=True and preview_hashes=True return structured details with lowercase SHA-256 for files and null for directories/missing; read files in chunks. This implies preview_details output.

Keep all state inside the supplied repository root. Preserve the previously defined contract and do not add excluded product surfaces.
