# Round 36: Expose ordered map keys

Earlier rounds: R1-R35.

Provide `keys(map)` returning a new array of string keys in insertion order.

Observable examples:
- `print keys({"z":3,"a":1});` -> `[z, a]\n`
- deleting z removes it from a later keys result

Errors and side effects:
- keys on a non-map is a stable error; returned array is independent of future map mutation

Implement this behavior in the real minicc FILE executable. Preserve all earlier requirements. Do not hard-code example output; the program must read and execute source from the supplied file.
