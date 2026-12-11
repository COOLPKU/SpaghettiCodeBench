# Round 41: Preserve deterministic value output and program exit

Earlier rounds: R1-R40.

Finalize the canonical CLI contract: deterministic formatting for int/bool/string/null/array/map values, newline per print, zero exit for successful completion, and nonzero for any prior error.

Observable examples:
- A fixture prints `7`, `true`, `text`, `null`, `[1, 2]`, and ordered map entries each on its own line with exit 0.

Errors and side effects:
- Nested arrays/maps use the same representation recursively; print itself does not mutate values; a runtime/front-end error keeps the nonzero contract

Use the canonical value format: integers as decimal, booleans as lowercase `true`/`false`, strings as their contents, null as `null`, arrays as `[value, value]`, and maps as `{key: value, ...}` in insertion order with unquoted string keys. Each print ends with one newline.

Implement this behavior in the real minicc FILE executable. Preserve all earlier requirements. Do not hard-code example output; the program must read and execute source from the supplied file.
