# Round 38: Report stable runtime errors

Earlier rounds: R1-R37.

Normalize runtime failures to deterministic stderr diagnostics with nonzero exit status for unknown names, bad calls, bad types, and bounds errors.

Observable examples:
- `[1][9]` exits nonzero and includes `index out of bounds`
- `1()` exits nonzero and includes `not callable`

Errors and side effects:
- stderr uses `error at line N: ...` (or one documented equivalent), stdout contains no success output after the fault, and exit is nonzero

Implement this behavior in the real minicc FILE executable. Preserve all earlier requirements. Do not hard-code example output; the program must read and execute source from the supplied file.
