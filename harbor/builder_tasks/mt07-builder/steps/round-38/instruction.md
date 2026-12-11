# Round 38: Encode writer request metadata

Implement this single behavior in the existing `fluxslice` package. Preserve prior round behavior.

Extend the constructor to `HttpTransport(url, *, bucket=None, org=None, precision=None)`. Metadata mode activates when any of these options is supplied; then `bucket` and `org` are required together, while `precision` is optional. Incomplete metadata raises `ValueError` before network I/O. Omitting all metadata preserves the R37 bare-URL behavior. Encode configured values as deterministic query parameters.

Observable contract: ['A request includes bucket=b, org=o, precision=ms and body lines remain ordered.']

Errors and side effects: Missing required bucket or organization raises ValueError before network I/O; query values are URL-encoded once.
