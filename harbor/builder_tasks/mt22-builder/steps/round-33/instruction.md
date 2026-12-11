# Round 33: Variadic registry merge

`merge_schedules(*registries)` accepts any number of registries, concatenating them in argument order with the first registration of a name winning. With no arguments it returns an empty registry.

Preserve all earlier published behavior. Implement this in the product namespace `skedlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- merging three registries yields ['one', 'two', 'three']
- merge_schedules() returns an empty registry

Errors and side effects:
- The first registration of a duplicate name wins across all arguments.
