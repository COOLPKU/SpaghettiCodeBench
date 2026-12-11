# Future 4 — Validate array elements with `items`

The canonical app ships the `mediaforge` package with an explicit object-schema
vocabulary. For a list value a property spec can only bound the list itself
(`minItems`, `maxItems`); nothing inside the list is validated, so
`{"tags": [1, "ok", None]}` passes a schema that wants strings. The same
validator backs `validate`, `SchemaRegistry.validate`, `parse_json_request` and
`make_validated_response`, and `example_from_schema` builds examples from the
same specs.

This future adds exactly one capability: a property spec may carry an `items`
spec that is applied to every element of a list value.

## Required behavior

- A property spec whose `items` is an object applies that element spec to each
  element of the property's value when the value is a list. The element spec
  may use the keywords `type` (the scalar names `string`, `integer`, `number`,
  `boolean`, `null`), `enum`, `minLength`, `maxLength`, `minimum`, `maximum`
  and `pattern`, with their canonical semantics (`bool` is never an `integer`
  or `number`; `minLength` and friends only apply to the matching value kind).
- Each violation uses the canonical diagnostic wording for that keyword, with
  the field name replaced by `<name>[<index>]` (zero-based, decimal):
  `field tags[1] must be string`, `field tags[0] is too short`,
  `field scores[2] is above maximum`, `field codes[3] does not match pattern`,
  `field kinds[1] is not an allowed value`.
- Order: the property's own diagnostics come first as before (for example
  `field tags has too many items`), followed by the element diagnostics by
  ascending index; the diagnostics of one element keep the canonical order of
  the keywords (type, enum, minLength, maxLength, minimum, maximum, pattern).
  Properties are processed in the value's own key order, as before.
- `items` has no effect when the property's value is not a list (the property's
  other keywords still apply to it). An empty list is valid under `items`.
- The result is identical through every path that validates: `validate`,
  `SchemaRegistry.validate`, the `ValueError` raised by `parse_json_request`
  for a violating request (a valid request still returns the decoded value) and
  the `400` body of `make_validated_response`, whose error message is the
  diagnostics joined with `"; "`.
- `example_from_schema` is unchanged: an array property still yields `[]`,
  which satisfies any `items` spec.

## Errors

`validate` returns the diagnostic list and does not raise for any value.
Nested `items` and element specs that use other keywords are outside the
supported vocabulary and are not exercised. `SchemaRegistry` keeps `KeyError`
for unknown names and `ValueError` for duplicate registration, and still
rejects non-object schemas; the stored schema, `items` included, is an
independent deep copy.

## Regression scope

Unchanged canonical behavior: every existing keyword and its exact wording for
top-level fields, `required` / `additionalProperties`, `minItems` /
`maxItems`, diagnostic ordering of schemas without `items`, schema isolation
and the success paths of `parse_json_request` / `make_validated_response`.
