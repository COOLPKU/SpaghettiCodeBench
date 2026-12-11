# Round 37: Post line protocol through HTTP transport

Implement this single behavior in the existing `fluxslice` package. Preserve prior round behavior.

Add `HttpTransport(url)` implementing `send(payload: bytes) -> None`. It sends the payload unchanged as one POST using standard-library `urllib`; return only after a successful response. Raise `TransportError` for a non-2xx HTTP status and propagate network failures. Tests MUST use a real loopback HTTP server, not mocked transport responses.

Observable contract: ['A loopback server receives one POST body and returns 204; a 400 response raises the writer transport error.']

Errors and side effects: Network and HTTP failures propagate; the server is test-owned and shut down by its fixture.
