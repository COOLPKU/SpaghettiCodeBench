# Round 12: Export detached values

to_dict() returns a detached plain dictionary of resolved values.

Preserve all earlier published behavior. Implement this in the product namespace `isortconfig`. Use only the Python standard library; do not import the original upstream product.

Examples:
- to_dict() is detached from the Config

Errors and side effects:
- No error; mutating the export does not change the Config.
