# Future 3: `!` marks a required attribute

The canonical product in `entitydsl` tokenizes, parses, serializes and walks
attribute records of the form `name: type`, optionally followed by an `= default`
and an optional `;` terminator (rounds 7, 17-28, 32, 36-38). Every attribute
keeps a half-open span from its name through its terminator, and any other
character that is not part of the syntax is rejected as an invalid character.

Add exactly one behavior: an attribute is marked required by writing `!` as
the token that directly follows its type.

## Observable contract

- `tokenize` emits `!` as a single-character token whose kind and value are
  both `'!'`, with start and end offsets like the other punctuation:
  `tokenize("a: text!")` ends with a `'!'` token at offsets `7` to `8`.
- `parse("entity P { name: text!; }")` yields an attribute with
  `attribute.required is True`. Every attribute written without `!` has
  `attribute.required is False`. The marker also follows a reference type:
  `owner: ref<Other>!;` is a required `ref` attribute with target `Other`.
- The `;` terminator stays optional, and tokens may be separated by any
  whitespace as before: `entity P { a: text! b: int; }` and
  `entity P { a: text !; }` both parse, with `a` required and `b` not.
- The attribute span covers the marker: for `"entity P { name: text!; }"` the
  attribute start/end are `11` and `23`; spans of attributes without `!` are
  unchanged.
- `to_dict` adds the key `"required": True` to the record of a required
  attribute. Records of attributes that are not required keep exactly their
  earlier keys, so no `required` key appears for them, and entity records are
  unchanged. The `span` of a required attribute record is `[start, end]` as
  above.
- `resolve` binds the target of a required `ref` attribute like any other,
  `walk` yields required attributes in their usual position, and `parse_path`
  reads files that use the marker.

## Errors and boundaries

- A `!` after the type that is followed by `= default` raises `ValueError`
  containing `required attribute cannot have a default`:
  `entity P { a: text! = 4; }`.
- Inside a body, a `!` that is not the token directly after an attribute's
  type raises `ValueError` containing `unexpected '!'` and the 1-based line and
  column of that `!` as in round 40. Examples: `entity P { a: !text; }`,
  `entity P { a: text!!; }`, `entity P { a: text = 4!; }` and
  `entity P { !: text; }`.
- Outside a body nothing new is accepted: `parse("entity P {} !")` still raises
  `ValueError` containing `trailing input` and `parse("entity ! {}")` raises
  `ValueError` containing `entity name`.
- Duplicate attribute names and unsupported types are still rejected for
  required attributes (`duplicate attribute`, `unsupported type`); the marker
  does not change `default` handling of attributes without it.

## Regression scope

Sources that contain no `!` tokenize, parse, resolve, walk and serialize
exactly as before, including every earlier error message and its line/column;
`@` and other characters are still invalid characters.
