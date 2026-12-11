# Round 35: Flush one pending batch

Implement this single behavior in the existing `fluxslice` package. Preserve prior round behavior.

Implement WriteApi.flush() for batching writers to send all currently queued records once and clear them only after success; flush on a synchronous writer is a no-op.

Observable contract: ['One queued record is delivered by flush; a second flush sends nothing; synchronous flush adds no payload.']

Errors and side effects: A transport failure leaves queued records available for a later explicit flush; the call returns only after the send completes.
