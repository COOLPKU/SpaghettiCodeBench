# Round 20: Set map entries

Earlier rounds: R1-R19.

Support `map["key"] = value;` for inserting or replacing a string-keyed map entry.

Observable examples:
- `let m={"a":1}; m["a"]=3; m["b"]=4; print m;` -> `{a: 3, b: 4}` (the implementation's documented map format)

Errors and side effects:
- non-string keys or non-map lvalues fail; replacement does not duplicate a key

Print maps as `{key: value, ...}` in insertion order, with string keys unquoted; replacing an existing key does not move it.

Implement this behavior in the real minicc FILE executable. Preserve all earlier requirements. Do not hard-code example output; the program must read and execute source from the supplied file.
