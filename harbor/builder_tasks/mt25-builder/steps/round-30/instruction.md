# Round 30: Define stage records

Implement this behavior in the localtrack package:

Make each stage JSON contain version=1, path, hash algorithm 'sha256', digest, size, and cache path, with stable JSON serialization and repository-relative paths; existing identical stage records are valid.

Keep all state inside the supplied repository root. Preserve the previously defined contract and do not add excluded product surfaces.
