# Round 11: Skip missing targets

Implement this behavior in the localtrack package:

Add skip_missing=False. When true discard missing targets before preview/add; when false preserve the R3 missing-target error. Boundary validation still applies to inspected paths.

Keep all state inside the supplied repository root. Preserve the previously defined contract and do not add excluded product surfaces.
