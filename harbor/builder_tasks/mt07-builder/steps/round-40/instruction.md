# Round 40: Flush one pending batch over loopback

Implement this single behavior in the existing `fluxslice` package. Preserve prior round behavior.

Exercise batching WriteApi.flush() with the real HTTP transport: one partial pending batch is POSTed once and cleared after a successful response.

Observable contract: ['With batch_size=2, one point remains pending and flush produces exactly one loopback request containing that point.']

Errors and side effects: A failed request leaves that one batch pending; a repeated successful flush sends nothing.
