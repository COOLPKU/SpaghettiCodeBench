# Round 10: Honor point timestamps

Implement this single behavior in the existing `fluxslice` package. Preserve prior round behavior.

Allow Point.time(value, precision) and serialize integer or datetime timestamps at the requested ns/us/ms/s precision, preserving timezone-aware datetime conversion.

Observable contract: ["time(42,'s') ends with 42; a UTC datetime at millisecond precision emits its epoch milliseconds."]

Errors and side effects: Unsupported precision or naive/invalid timestamp raises ValueError; point remains unchanged on error.
