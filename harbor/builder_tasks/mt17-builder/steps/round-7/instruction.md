# Round 7: Primitive conversion hooks

Add register_structure_hook(target, hook). It returns the same Converter instance so registrations may be chained fluently. A hook receives (value, target) and its result replaces built-in conversion for that exact target, for example an int hook that adds one turns 2 into 3 while str keeps built-in behavior.

Preserve all earlier published behavior. Implement this in the product namespace `convertlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- converter.register_structure_hook(int, lambda value, _: value + 1)
- converter.structure(2, int) == 3
- converter.structure('x', str) == 'x'

Errors and side effects:
Hooks apply only to the registered target; other targets keep built-in conversion.
