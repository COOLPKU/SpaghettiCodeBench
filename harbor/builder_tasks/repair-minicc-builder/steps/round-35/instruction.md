# Round 35: Delete and test map keys

Earlier rounds: R1-R34.

Provide `has(map,key)` and `delete(map,key)`: has returns a boolean and delete removes an existing key, returning a boolean indicating removal.

Observable examples:
- `let m={"a":1}; print has(m,"a"); print delete(m,"a"); print has(m,"a");` -> `true\ntrue\nfalse\n`

Errors and side effects:
- non-map/key type errors are stable; deleting a missing key returns false and does not reorder other keys

Implement this behavior in the real minicc FILE executable. Preserve all earlier requirements. Do not hard-code example output; the program must read and execute source from the supplied file.
