# Round 29: Recurse through functions

Earlier rounds: R1-R28.

Permit a named function to call itself and preserve each invocation's parameters/locals.

Observable examples:
- A recursive factorial/fibonacci fixture returns the expected small integer.

Errors and side effects:
- deep recursion beyond the VM frame limit is a nonzero runtime error rather than memory corruption

Implement this behavior in the real minicc FILE executable. Preserve all earlier requirements. Do not hard-code example output; the program must read and execute source from the supplied file.
