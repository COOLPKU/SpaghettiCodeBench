# Future 2 — Validate nested object properties

The canonical app ships the `mediaforge` package with an explicit object-schema
vocabulary (`type`, `required`, `additionalProperties`, `properties` with
`type`, `enum`, `minLength`, `maxLength`, `minimum`, `maximum`, `minItems`,
`maxItems`, `pattern`). `validate(value, schema)` checks only the top-level
object: a property whose spec says `"type": "object"` is not checked at all, so
nothing inside it is validated. The same validator backs
`SchemaRegistry.validate`, `parse_json_request` and `make_validated_response`,
and `example_from_schema` already builds nested objects.

This future adds exactly one capability: a property whose spec has
`"type": "object"` is validated as an object of its own, to any depth, by the
same rules that apply at the top level.

## Required behavior

- A property spec with `"type": "object"` may carry `properties`, `required`
  and `additionalProperties: false`; they mean exactly what they mean for the
  top-level schema, applied to that property's value, recursively for deeper
  levels. Every diagnostic that the existing vocabulary can produce keeps its
  canonical wording, with the field name replaced by the dotted path from the
  top-level object: `missing required field: user.id`,
  `unknown field: user.extra`, `field user.name is too short`,
  `field user.address.zip must be string`, `field user.age is below minimum`.
- A value that is present under such a property but is not an object
  (a list, string, number, boolean or `None`) produces
  `field <path> must be object` and nothing else for that property; its inner
  constraints are not evaluated. The root rules are unchanged: a non-object
  root still gives `['expected object']`.
- Inner `required` is only evaluated when the nested object is present; an
  absent nested property is reported (if at all) only by the parent's
  `required`.
- Order: the object's own diagnostics come first (missing required fields in
  `required` order, then unknown fields in value order), then each key of the
  value in the value's own iteration order contributes its property
  diagnostics, immediately followed by the nested diagnostics of that key.
- The result is identical through every path that already validates:
  `SchemaRegistry.validate(name, value)`, the `ValueError` raised by
  `parse_json_request` for a violating request (a valid request still returns
  the decoded value), and the `400` body of `make_validated_response`, whose
  error message is the diagnostics joined with `"; "`.
- `example_from_schema` keeps its behavior; the example it builds for a schema
  without constraints that its defaults violate validates cleanly against that
  schema.

## Errors

`validate` returns the diagnostic list and does not raise for any value.
`SchemaRegistry` keeps `KeyError` for unknown names and `ValueError` for
duplicate registration, and still rejects non-object schemas. A nested schema
is stored and returned as an independent deep copy like any other schema.

## Regression scope

Unchanged canonical behavior: every existing keyword and its exact wording for
top-level fields, diagnostic ordering of flat schemas, `type` diagnostics for
all scalar types, schemas without nested objects, schema isolation, and the
`make_validated_response` / `parse_json_request` success paths.
