# Future 1 — Offer response media types per call and per schema

The canonical app ships the `mediaforge` package. Its response helpers
(`make_json_response`, `success_response`, `make_validated_response`) can only
answer with `application/json`: the offered representation list is fixed, so a
client sending `Accept: application/vnd.api+json` gets a `ValueError`.
Negotiation itself (`negotiate_content_type`, `require_response_type`) already
ranks offers by quality, then specificity, then offered order.

This future adds exactly one capability: the representations a JSON response
may be sent as become configurable, per call and per registered schema, and
every response helper must negotiate over them with the existing machinery.

## Required behavior

- `make_json_response(value, accept, offers=("application/json",))` and
  `success_response(value, accept, offers=("application/json",))` take an
  `offers` argument: a non-empty list or tuple of concrete media types without
  parameters. The selected offer is chosen exactly as
  `require_response_type(offers, accept)` chooses it (quality, then
  specificity, then offered order; `Accept=None` behaves as `*/*`, so the first
  offer wins). `make_json_response` returns `(selected_offer, body)`;
  `success_response` returns `200` with `Content-Type` equal to the selected
  offer and the canonical `Content-Length`. The body is the same compact UTF-8
  JSON for every offer. With the default `offers` both helpers behave exactly
  as before.
- `SchemaRegistry.register(name, schema, media_type=None)` takes an optional
  `media_type` (a concrete media type without parameters) and still returns the
  registry. The new method `SchemaRegistry.media_type(name)` returns the media
  type registered for `name`, or `None` when none was given; an unknown name
  raises `KeyError`.
- `make_validated_response(value, registry, schema_name, accept)`: for a value
  that passes the schema, a schema registered with a `media_type` is answered
  by negotiating over `(media_type, "application/json")` in that order; a
  schema without one behaves exactly as before. The response is the canonical
  `success_response` shape with the selected `Content-Type`. A value that
  fails the schema still produces the canonical `400` `application/json`
  error response; `accept` is not consulted for it.

## Errors

- An empty `offers` raises `ValueError`. An `offers` that is not a list or
  tuple (a bare string included), and any offer or `media_type` that is not a
  string, raises `TypeError`. An offer or `media_type` that is a wildcard
  range, is malformed, or carries parameters (`application/json;
  charset=utf-8`) raises `ValueError`. These checks happen before
  negotiation.
- A `register` that fails for any reason (duplicate name, invalid name,
  non-object schema, invalid `media_type`) stores nothing: afterwards `get` and
  `media_type` raise `KeyError` for that name unless it was registered before,
  and the name can still be registered later.
- When no offer is acceptable the helpers raise `ValueError`, exactly as
  today.

## Regression scope

Unchanged canonical behavior: negotiation ranking and `q` grammar,
`error_response`, the default (`application/json`) responses of all three
helpers including body bytes and `Content-Length`, `register` returning the
registry, duplicate/invalid registration errors, schema isolation, schema
diagnostics and every media-header helper.
