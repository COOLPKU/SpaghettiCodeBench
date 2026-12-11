# Round 40: Reject integer overflow and divide by zero

Earlier rounds: R1-R39.

Detect signed 64-bit overflow in arithmetic and integer conversion paths, and reject division/remainder by zero with stable nonzero errors.

Observable examples:
- `print 9223372036854775807 + 1;` fails with overflow
- `print 1 / 0;` fails with division-by-zero

Errors and side effects:
- The failing operation emits no normal result; valid INT64_MIN/MAX values still print exactly and the process remains intact

Implement this behavior in the real minicc FILE executable. Preserve all earlier requirements. Do not hard-code example output; the program must read and execute source from the supplied file.
