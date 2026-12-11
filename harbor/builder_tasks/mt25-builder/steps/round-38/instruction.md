# Round 38: Exclude hidden targets

Implement this behavior in the localtrack package:

Add exclude_hidden=False. When true discard any selected path whose relative components begin with '.', including hidden descendants; never exclude .track internals by accidentally scanning them.

Keep all state inside the supplied repository root. Preserve the previously defined contract and do not add excluded product surfaces.
