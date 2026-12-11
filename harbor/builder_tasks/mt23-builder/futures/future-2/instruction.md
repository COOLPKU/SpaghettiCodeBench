# Future 2: `alias` keyword for entity declarations

The canonical product in `entitydsl` parses declarations that start with the
`entity` keyword. Each declaration has an identifier name, an optional brace
body of attributes, and stored character spans.

Add exactly one behavior: the keyword `alias` is accepted as a synonym for
`entity` at the start of a declaration.

## Observable contract

- `parse("alias P {}")` returns one entity named `P` with no attributes, and
  `parse("alias P { name: text; }")` produces the same name, attribute names,
  types, defaults and targets as the same source written with `entity`.
- `parse("alias A {} alias B { x: int; }")` yields `A` then `B` in declaration
  order.
- Spans remain the real character offsets of the alias source, so an alias
  declaration one character shorter than its `entity` spelling has similarly
  shorter spans; they are not copied from the `entity` form.
  `parse("alias P {}").entities[0].span` is `[0, 10]`.
- Keyword casing is not folded: `Alias P {}` is still trailing input.

## Errors and boundaries

- Entity and alias declarations share one namespace: `parse("entity P {} alias
  P {}")` raises `ValueError` containing `duplicate entity`.
- `parse("alias {}")` raises `ValueError` containing `entity name`; a bare
  `alias` at end of input also raises `ValueError` containing `entity name`.
- `parse("alias P {} junk")` still raises `ValueError` containing
  `trailing input`.

## Regression scope

`entity` declarations, attribute parsing and serialization, reference
resolution, `parse_path`, and every earlier error message (including
line/column positions) are unchanged.
