# Round 31: Write one line string synchronously

Implement this single behavior in the existing `fluxslice` package. Preserve prior round behavior.

Extend synchronous WriteApi.write to accept one str line-protocol record, encode it as UTF-8 with exactly one trailing newline, and send it immediately.

Observable contract: ["write('m v=2i') sends b'm v=2i\\n' once; an input already ending in newline is not doubled."]

Errors and side effects: Non-string/non-Point arguments still raise TypeError; the input string is not mutated.
