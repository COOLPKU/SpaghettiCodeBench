# Round 33: Configure batch size

Implement this single behavior in the existing `fluxslice` package. Preserve prior round behavior.

Add a positive integer batch_size option to WriteApi while retaining synchronous mode as the default; store the validated value for later batching.

Observable contract: ['WriteApi(transport, batch_size=2) exposes batch_size == 2; batch_size=0 and batch_size=True raise ValueError.']

Errors and side effects: Invalid construction performs no transport I/O; the default batch_size remains one immediate record.
