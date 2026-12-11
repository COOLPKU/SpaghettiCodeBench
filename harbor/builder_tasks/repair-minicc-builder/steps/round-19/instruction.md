# Round 19: Construct maps and read keys

Earlier rounds: R1-R18.

Support string-keyed map literals `{"key": value}` and `map["key"]` lookup, preserving insertion order for printing.

Observable examples:
- `let m={"a":1,"b":2}; print m["a"];` -> `1\n`
- map printing preserves `a` then `b`

Errors and side effects:
- non-string keys and absent keys are stable errors for direct lookup in this round; lookup does not mutate the map

For map printing, use `{key: value, ...}` in insertion order with string keys unquoted.

Implement this behavior in the real minicc FILE executable. Preserve all earlier requirements. Do not hard-code example output; the program must read and execute source from the supplied file.
