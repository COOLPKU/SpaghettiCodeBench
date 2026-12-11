# Round 1: Sort plain module imports

Create organize(source: str) -> str. For a newline-terminated module consisting only of standalone, one-name, non-aliased import statements, sort import lines lexically by module. Preserve duplicates. This is a lexical organizer, not a guarantee that arbitrary import-time side effects commute. Return compilable source; do not execute imports. Reject unsupported input shapes with ValueError until later rounds extend the domain.

Preserve all earlier published behavior. Implement this in the product namespace `importtidy`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Create organize(source: str) -> str. For a newline-terminated module consisting only of standalone, one-name, non-aliased import statements, sort import lines lexically by module. Preserve duplicates. This is a lexical organizer, not a guarantee that arbitrary import-time side effects commute. Return compilable source; do not execute imports. Reject unsupported input shapes with ValueError until later rounds extend the domain.

Errors and side effects:
- Unsupported input shapes in the current bounded domain raise ValueError before modification. Explicit unsupported-preservation rounds return those constructs byte-for-byte. Source text is never executed.
- All sorting is lexical; callers are responsible for import-order side effects.
