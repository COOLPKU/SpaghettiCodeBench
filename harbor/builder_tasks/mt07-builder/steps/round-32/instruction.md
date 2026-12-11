# Round 32: Write one bytes-like record synchronously

Implement this single behavior in the existing `fluxslice` package. Preserve prior round behavior.

Extend synchronous WriteApi.write to accept one bytes, bytearray, or memoryview line-protocol record, normalize it to immutable bytes with exactly one trailing newline, and send it immediately.

Observable contract: ["write(bytearray(b'm v=2i')) sends b'm v=2i\\n'; a memoryview is snapshotted before the call returns."]

Errors and side effects: Unsupported objects raise TypeError; mutable byte inputs are copied and later mutation cannot alter the sent payload.
