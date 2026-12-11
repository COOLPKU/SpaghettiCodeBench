# Round 3: Reject missing targets

Implement this behavior in the localtrack package:

A missing explicit target raises MissingTargetError (or documented ValueError subtype) before any stage or cache write; one invalid target must leave all prior tracking state unchanged.

Keep all state inside the supplied repository root. Preserve the previously defined contract and do not add excluded product surfaces.
