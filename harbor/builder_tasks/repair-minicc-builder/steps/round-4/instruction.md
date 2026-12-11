# Round 4: Evaluate booleans

Earlier rounds: R1-R3.

Recognize `true` and `false`, store them as values, and print them as `true`/`false`.

Observable examples:
- `print true; print false;` -> `true\nfalse\n`
- a boolean can be assigned with `let ok = true;`

Errors and side effects:
- boolean printing is deterministic lowercase text; arithmetic on a boolean is rejected rather than silently coercing it

Implement this behavior in the real minicc FILE executable. Preserve all earlier requirements. Do not hard-code example output; the program must read and execute source from the supplied file.
