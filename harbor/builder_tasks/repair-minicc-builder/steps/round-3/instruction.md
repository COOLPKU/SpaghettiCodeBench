# Round 3: Lex and print escaped strings

Earlier rounds: R1-R2.

Recognize quoted strings with `\n`, `\t`, `\\`, and `\"` escapes and print their decoded contents.

Observable examples:
- `print "a\tb";` emits a tab between a and b
- `print "quote: \"ok\"";` emits `quote: "ok"`

Errors and side effects:
- an unterminated string is a nonzero diagnostic; unknown escapes remain a literal backslash plus escaped character; no partial stdout is required

Implement this behavior in the real minicc FILE executable. Preserve all earlier requirements. Do not hard-code example output; the program must read and execute source from the supplied file.
