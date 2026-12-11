# Future 5: dotted qualified names

The canonical product in `entitydsl` tokenizes identifiers made of letters,
underscores and, after the first character, digits (rounds 1, 5 and 6). The
same identifier tokens name entities and attributes and are the target in
`ref<Name>`. `resolve` binds a target to the entity whose name equals it,
duplicate entity and attribute names are rejected (rounds 26-27), and any
character that is not part of the syntax is an invalid character (round 12).

Add exactly one behavior: a name may be qualified with dots, written as
identifiers joined by single `.` characters with nothing between them, such as
`shop.Order` or `a.b.c`.

## Observable contract

- `tokenize("shop.Order")` returns exactly one `IDENT` token whose value is
  `shop.Order`, with start `0` and end `10`. Every segment follows the identifier
  rules of rounds 5 and 6 (`a1._b2.c_3` is one token), and a qualified name
  may be followed by any other token as usual (`a.b c` is two `IDENT` tokens).
- A qualified name is accepted wherever an identifier is: as an entity name, as
  an attribute name and as a `ref<...>` target. In
  `parse("entity shop.Order { shop.id: int; owner: ref<shop.Customer>; } entity
  shop.Customer {}")` the names are stored and serialized by `to_dict` exactly as
  written, `walk` yields them in the usual order, and spans cover the whole name
  (`parse("entity shop.Order {}").entities[0].end == 20`).
- Names compare by their full text. `A`, `x.A` and `y.A` are three different
  entity names, so `entity A {} entity x.A {}` is valid and
  `entity x.A {} entity x.A {}` raises `ValueError` containing
  `duplicate entity`; the same full-text rule applies to attribute names inside
  one entity (`duplicate attribute`).
- `resolve` matches targets by exact full text: `ref<x.A>` binds the entity
  `x.A`, while `ref<A>` does not bind `x.A` and `ref<x.A>` does not bind `A`; a
  target without a declaration still raises `ValueError` containing
  `unresolved reference`.
- `parse_path` reads files that use qualified names and records the path as the
  source name as before.

## Errors and boundaries

- A `.` that directly follows an identifier (or a qualified name) and is not
  directly followed by a letter or underscore raises `ValueError` containing
  `invalid qualified name`, with the 1-based line and column of that `.`
  as in round 40. This covers `a.`, `a..b`, `a.1`, `a.b.` and `a. b`; the error
  is raised by `tokenize` as well as by `parse` and `parse_path`.
- Every other `.` is still an invalid character (`ValueError` containing
  `invalid character`): `.a`, `a .b`, and a `.` after a number such as
  `entity P { x: int = 4.5; }`.
- A qualified name that is not a valid attribute type is still rejected as
  before: `entity P { x: a.b; }` raises `ValueError` containing
  `unsupported type`.
- Names without dots behave exactly as before.

## Regression scope

Sources without `.` tokenize, parse, resolve, walk and serialize exactly as
before, including token offsets, spans, every earlier error message and its
line/column.
