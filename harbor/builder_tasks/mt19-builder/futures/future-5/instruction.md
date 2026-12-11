# Future 5 — Union property types

The canonical app ships the `mediaforge` package with an explicit object-schema
vocabulary. A property spec's `type` is one of the scalar names `string`,
`integer`, `number`, `boolean` or `null` (`bool` is never an `integer` or a
`number`), and a violation reads `field <name> must be <type>`. A schema that
needs "a string or null" cannot be written. `validate`,
`SchemaRegistry.validate`, `parse_json_request`, `make_validated_response` and
`example_from_schema` all read the same property specs.

This future adds exactly one capability: a property's `type` may be a list of
scalar type names, meaning "any of these".

## Required behavior

- In a property spec, `"type": [<name>, ...]` is a non-empty list of the five
  scalar type names above. A value satisfies the property when it satisfies at
  least one listed type under the canonical rules for that type
  (`True` satisfies neither `integer` nor `number`; an `int` satisfies
  `number`; `None` satisfies only `null`).
- A value that satisfies none of the listed types produces one diagnostic,
  `field <name> must be <t1> or <t2>`: the listed names in the order given,
  joined by `" or "` (`field x must be integer or null`,
  `field x must be string or integer or null`). A one-element list behaves
  exactly like the plain scalar `type` and produces `field <name> must be <t>`.
- The other property keywords keep their canonical meaning and wording,
  independent of the type list: `minLength`, `maxLength` and `pattern` apply to
  string values, `minimum` and `maximum` to int/float values, `enum` and
  `minItems`/`maxItems` as before. A `null` value under
  `["string", "null"]` with `minLength` is valid. When a value both violates
  the type list and another keyword, diagnostics keep the canonical order
  (type first).
- The result is identical through every path that validates: `validate`,
  `SchemaRegistry.validate` (including after the schema was copied on
  `register`/`get`), the `ValueError` raised by `parse_json_request` for a
  violating request (a valid request still returns the decoded value) and the
  `400` body of `make_validated_response`, whose error message is the
  diagnostics joined with `"; "`.
- `example_from_schema` of a spec whose `type` is a list uses the first listed
  type (`["null", "string"]` → `None`, `["integer", "null"]` → `0`,
  `["string", "null"]` → `""`); an explicit `example` or `enum` still wins.
  The example built for a schema validates cleanly against that schema.

## Errors

`validate` returns the diagnostic list and does not raise for any value.
Type lists containing anything other than the five published scalar names, and
empty lists, are outside the supported vocabulary and are not exercised.
`SchemaRegistry` keeps `KeyError` for unknown names and `ValueError` for
duplicate registration, and still rejects non-object schemas.

## Regression scope

Unchanged canonical behavior: plain scalar `type` handling and wording,
diagnostic order for flat schemas, `required` / `additionalProperties`,
every other keyword, schema isolation (mutating the list passed to `register`
afterwards, or the copy returned by `get`, never changes later validation) and
the success paths of `parse_json_request` / `make_validated_response`.
