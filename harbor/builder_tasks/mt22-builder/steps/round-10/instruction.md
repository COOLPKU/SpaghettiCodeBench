# Round 10: Labelled copies without mutation

`task.with_labels(**extra)` returns a new task whose labels merge the existing labels with `extra`. The source record and its label dict are unchanged.

Preserve all earlier published behavior. Implement this in the product namespace `skedlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- with_labels(env='prod') yields {'team': 'ops', 'env': 'prod'}
- the original record still has {'team': 'ops'}

Errors and side effects:
- The copy has its own labels dict; overriding an existing key affects only the copy.
- No error path: `extra` keys are added verbatim and the source record is never mutated.
