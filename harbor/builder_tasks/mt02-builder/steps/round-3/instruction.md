# Round 3: Temporary name validation errors

Add `CommandError` and `validate_temp_name(source, temp)`. It returns the name unchanged; an empty name, a name equal to the source, or a name longer than 50 characters raises `CommandError` with messages containing `cannot be empty`, `must differ`, and `cannot exceed 50`.

Preserve all earlier published behavior. Implement this in the product namespace `sqlitebatch`. Use only the Python standard library; do not import the original upstream product.

Examples:
- validate_temp_name("users", "_sqlitebatch_tmp_users") == "_sqlitebatch_tmp_users"
- validate_temp_name("users", "users") raises CommandError('... must differ ...')

Errors and side effects:
CommandError messages contain `cannot be empty`, `must differ`, and `cannot exceed 50` respectively.
