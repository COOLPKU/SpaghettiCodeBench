# Round 1: Run one integer program end to end

Start from an empty implementation; no product behavior is supplied.

Implement the minicc FILE command and the smallest real source-to-output path needed for `print 7;`: read one source file, recognize one integer print statement, and emit the integer.

Observable examples:
- input `print 7;` -> stdout `7\n`, empty stderr, exit 0

Errors and side effects:
- missing CLI argument or unreadable source is a nonzero usage/input error; the source file is read once and no files are modified

Implement this behavior in the real minicc FILE executable. Preserve all earlier requirements. Do not hard-code example output; the program must read and execute source from the supplied file.
