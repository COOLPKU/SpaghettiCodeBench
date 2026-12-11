# Round 33: Concatenate arrays

Earlier rounds: R1-R32.

Provide `array.concat(other)` returning a new array containing both arrays in order without mutating either input.

Observable examples:
- `print [1,2].concat([3]);` -> `[1, 2, 3]\n`
- mutating the result leaves both operands unchanged

Errors and side effects:
- non-array argument or wrong arity is a stable error; nested values retain their VM value identity semantics

Implement this behavior in the real minicc FILE executable. Preserve all earlier requirements. Do not hard-code example output; the program must read and execute source from the supplied file.
