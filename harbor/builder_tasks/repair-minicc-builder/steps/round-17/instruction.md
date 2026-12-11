# Round 17: Measure arrays and strings

Earlier rounds: R1-R16.

Provide `len(value)` for arrays and strings, returning an integer count.

Observable examples:
- `print len([1,2,3]); print len("hi"); print len([]);` -> `3\n2\n0\n`

Errors and side effects:
- len on an unsupported value is a nonzero type error; it has no mutation or output side effect

Implement this behavior in the real minicc FILE executable. Preserve all earlier requirements. Do not hard-code example output; the program must read and execute source from the supplied file.
