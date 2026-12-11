# Round 30: Write one Point synchronously

Implement this single behavior in the existing `fluxslice` package. Preserve prior round behavior.

Add `WriteApi(transport, batch_size=1)` with one synchronous `write(Point)` path that serializes one Point to line protocol and sends it immediately to the configured transport. The transport contract is `transport.send(payload: bytes) -> None`: it completes synchronously or raises its transport error before returning. The constructor's batch-size default is one; batching behavior is added in R33. R30 accepts only Points; raw strings and bytes are added in later rounds.

Observable contract: ["write(Point('m').field('v', 2)) sends exactly the bytes for 'm v=2i\\n' before write returns."]

Errors and side effects: A non-Point argument raises TypeError; transport errors propagate and no batch state is retained.
