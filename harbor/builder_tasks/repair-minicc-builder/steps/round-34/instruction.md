# Round 34: Read map defaults

Earlier rounds: R1-R33.

Provide `map.get(key, default)` returning the stored value when present and the supplied default when absent; evaluate the default expression normally.

Observable examples:
- `let m={"a":1}; print m.get("a",9); print m.get("b",9);` -> `1\n9\n`

Errors and side effects:
- key must be a string and exactly two arguments are required; default expression is evaluated once when the call is made

Implement this behavior in the real minicc FILE executable. Preserve all earlier requirements. Do not hard-code example output; the program must read and execute source from the supplied file.
