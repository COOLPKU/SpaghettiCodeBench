# Round 31: Reuse content-addressed cache

Implement this behavior in the localtrack package:

Store each regular file once at .track/cache/<sha256>; if another path has the same digest, reuse the existing cache object without rewriting it. Stage records still identify each path.

Keep all state inside the supplied repository root. Preserve the previously defined contract and do not add excluded product surfaces.
