# Round 6: Registry lookup with explicit miss

`registry.get(name)` returns the registered task. An unknown name raises KeyError whose message contains that name.

Preserve all earlier published behavior. Implement this in the product namespace `skedlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- registry.get('beta') is the registered task
- registry.get('missing') raises KeyError mentioning 'missing'

Errors and side effects:
- Lookup does not create or mutate records.
- KeyError message names the missing task.
