# Round 39: Exclude literal extensions

Implement this behavior in the localtrack package:

Add exclude_extensions=None. Remove files whose final filename ends with any supplied literal extension, case-sensitive; None or empty disables it. Apply before hashes, stages, and reports.

Keep all state inside the supplied repository root. Preserve the previously defined contract and do not add excluded product surfaces.
