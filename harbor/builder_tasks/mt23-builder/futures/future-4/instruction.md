# Future 4: single inheritance with `extends`

The canonical product in `entitydsl` parses `entity Name { ... }` declarations
into `Entity` objects, resolves `ref<Name>` attribute targets to declared
entities with `resolve(model)` (rounds 32-34), traverses models with `walk`,
serializes them with `to_dict` (rounds 37-38) and reads files with
`parse_path`. Syntax errors carry a 1-based line and column (round 40).

Add exactly one behavior: an entity may name one parent with
`entity Child extends Parent { ... }`.

## Observable contract

- The clause sits between the entity name and the optional body:
  `parse("entity A {} entity B extends A { x: int; }")` yields entities `A`
  and `B`. Every entity has a `parent` attribute: `None` when no clause is
  written, otherwise the parent name as a `str` right after `parse` (exactly
  like an unresolved `ref` target). The parent may be declared before or after
  the child.
- `resolve` replaces a `str` parent by the declared `Entity` object, in the
  same call that binds attribute targets, so `B.parent is model.entities[0]`
  afterwards. Matching is exact and case-sensitive. `resolve` is idempotent
  and keeps binding `ref` targets, including references to a child
  (`entity A { b: ref<B>; } entity B extends A {}`).
- Declaration spans stay real: in `entity A {} entity B extends A { x: int; }`
  the entity `B` starts at the offset of its own `entity` keyword and ends
  after its closing brace, and its attribute span is unchanged.
- `to_dict` adds `"extends": "<ParentName>"` (the parent's name as a string,
  both before and after `resolve`) to the record of an entity that has a
  parent. Records of entities without a parent keep exactly their earlier keys,
  and attribute records are unchanged. The result stays JSON-serializable.
- `walk` order is unchanged: each entity is yielded in declaration order,
  followed by its own attributes. Attributes are not inherited; a child's
  attribute list holds only the attributes written in its own body.
- `parse_path` reads files that use the clause and records the path as the
  source name as before.

## Errors and boundaries

- A missing or non-identifier parent name raises `ValueError` containing
  `parent name`, with the line and column of the offending position as in
  round 40: `entity B extends {}`, `entity B extends` and
  `entity B extends 5 {}`.
- `resolve` raises `ValueError` containing `unresolved reference` for a parent
  that is not declared (including a different letter case, `extends a` for an
  entity `A`), exactly like an unresolved attribute target.
- `resolve` raises `ValueError` containing `circular` when parents form a
  cycle, including an entity that extends itself (`entity A extends A {}`) and
  longer cycles (`A extends B`, `B extends C`, `C extends A`). Trees such as
  two children of one parent, or a chain of three entities, are not cycles. A
  second `resolve` call on a model that raised keeps raising.
- Duplicate entity names are still rejected while parsing
  (`entity A {} entity A extends A {}` raises `duplicate entity`).

## Regression scope

Sources without `extends` parse, resolve, walk and serialize exactly as before
(`parent` is `None` for every entity, `to_dict` keys do not change); all
earlier error messages and their line/column positions are unchanged.
