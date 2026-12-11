# Round 21: Apply a selected subset of processors

Add keyword-only `names=None` to `apply`. When `names` is an iterable of processor names, run only those processors and always in registry order, not request order; repeating a name runs it once. A string, a non-iterable, or an unknown name raises `RegistrationError` before any processor is invoked.

Preserve all earlier published behavior. Implement this in the product namespace `langdesk`. Use only the Python standard library; do not import the original upstream product.

Examples:
- apply("x", names=["second", "first"]) runs first then second because registry order wins
- apply("x", names=["first", "first"]) runs first once
- apply("x", names=["first", "missing"]) raises RegistrationError with no processor called
- apply("x", names="first") raises RegistrationError

Errors and side effects:
- Selection is validated completely before the first call, so a bad name is atomic.
- The full-chain behavior of `apply(model)` is unchanged when `names` is None.
