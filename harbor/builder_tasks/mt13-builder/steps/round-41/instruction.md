# Round 41: Request context cleanup

Add request-context tracking: current_request() returns the Request being dispatched inside an endpoint and raises RuntimeError outside dispatch. dispatch restores the previous context after success or endpoint error, so nested dispatch returns to the outer request and failures never leak context.

Preserve all earlier published behavior. Implement this in the product namespace `wsgibound`. Use only the Python standard library; do not import the original upstream product.

Examples:
- an endpoint calling current_request() receives its own Request
- current_request() after dispatch() raises RuntimeError

Errors and side effects:
The context stack is restored in a finally block; endpoint exceptions propagate unchanged.
