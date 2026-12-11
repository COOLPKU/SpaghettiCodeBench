# Round 36: Close a batching writer

Implement this single behavior in the existing `fluxslice` package. Preserve prior round behavior.

Implement WriteApi.close() for batching writers to flush pending records once, mark the writer closed after success, and make repeated close calls safe.

Observable contract: ['close() sends one partial batch and a second close sends nothing.']

Errors and side effects: Successful close prevents later writes; a failed close leaves pending data and the writer retryable.
