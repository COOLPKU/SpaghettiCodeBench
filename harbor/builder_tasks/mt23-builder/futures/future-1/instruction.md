# Future 1: rebuild a model from its dictionary form

The canonical product in `entitydsl` serializes a parsed model with
`to_dict(model)` into plain, JSON-ready dictionaries (rounds 37-38):
`{"source_name": ..., "entities": [...]}`, where an entity record has `name`,
`attributes` and `span` and an attribute record has `name`, `type`, `default`,
`target` and `span`. A `ref` target is stored as the referenced entity name.
`resolve(model)` binds those names to declared entities and `walk(model)`
traverses a model.

Add exactly one behavior: `from_dict(data)` rebuilds a model from that
dictionary form. It is the inverse of `to_dict`, so a model can be written out,
sent through JSON, and used again.

## Observable contract

- `from_dict(to_dict(model))` returns a model of the same kind `parse` returns,
  with the same `source_name`, the same entities and attributes in the same
  order, the same names, types, defaults and targets, and the same stored
  spans (`start` and `end` come from each record's `span`). Booleans stay
  booleans, integers stay integers, strings stay strings.
- Round trip: `to_dict(from_dict(to_dict(m))) == to_dict(m)` for every parsed
  model `m`, including the empty model and models with `ref` attributes. The
  same holds when the dictionary first went through `json.dumps` and
  `json.loads` (spans are then lists).
- `ref` targets of a rebuilt model are names, exactly as after `parse`.
  `resolve` on a rebuilt model binds them to the rebuilt entity objects and
  raises `ValueError` containing `unresolved reference` for an undeclared
  name; `walk` yields the rebuilt entities, each followed by its attributes.
- Omitted keys take the same values as parsing would leave: `source_name`
  defaults to `"<string>"`, `entities` to an empty list, an entity's
  `attributes` to an empty list, an attribute's `default` and `target` to
  `None`, and a missing `span` to `start == end == 0`.
- `from_dict` never mutates `data`, and the returned model shares no list or
  dict with it: changing the model afterwards leaves `data` unchanged.

## Errors and boundaries

- `from_dict` raises `TypeError` when `data` is not a `dict`, and when an
  entity record or attribute record is not a `dict`.
- An entity record whose `name` is missing, not a `str` or empty raises
  `ValueError` containing `entity name`; an attribute record whose `name` is
  missing, not a `str` or empty raises `ValueError` containing `attribute
  name`.
- The rules of rounds 26-28 hold for dictionaries exactly as for source text:
  a repeated entity name raises `ValueError` containing `duplicate entity`, a
  repeated attribute name inside one entity raises `ValueError` containing
  `duplicate attribute`, and an attribute `type` that is not `text`, `int`,
  `bool` or `ref` (including a missing `type`) raises `ValueError` containing
  `unsupported type`. `parse` keeps raising the same errors for source text.
- A failing `from_dict` call leaves `data` unchanged.

## Regression scope

`tokenize`, `parse`, `parse_path`, `resolve`, `walk`, `to_dict` (record shape,
spans, source name) and all earlier error messages stay identical;
`from_dict` is additive.
