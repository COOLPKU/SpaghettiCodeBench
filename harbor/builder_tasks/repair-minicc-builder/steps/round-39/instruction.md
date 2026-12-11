# Round 39: Report stable lexical and parse errors

Earlier rounds: R1-R38.

Reject unexpected characters, unterminated strings, and malformed expressions/blocks with deterministic line-aware diagnostics and nonzero exit.

Observable examples:
- `print @;` reports unexpected character and exits nonzero
- `print "unterminated;` reports unterminated string and exits nonzero
- `if (true { print 1; }` reports a missing delimiter

Errors and side effects:
- No bytecode executes after lex/parse failure; diagnostics identify source line and do not create output files

Implement this behavior in the real minicc FILE executable. Preserve all earlier requirements. Do not hard-code example output; the program must read and execute source from the supplied file.
