# Round 41: Revalidate languages before serving cached models

Resolve the language for a workspace path before consulting the cache, so a cached model is only returned while its language is still registered. After `unregister` of that language, `paths()` no longer lists the file and `load` raises `RegistrationError` even though a model was cached earlier. Ordinary cache hits while the language remains registered are unchanged.

Preserve all earlier published behavior. Implement this in the product namespace `langdesk`. Use only the Python standard library; do not import the original upstream product.

Examples:
- load("a.txt") -> "ONE" twice while "text" is registered
- after unregister("text"): paths() -> () and load("a.txt") raises RegistrationError
- re-registering a language for "*.txt" makes load succeed again

Errors and side effects:
- A stale cached model is never served for an unregistered language.
- The cache entry itself is not deleted by the failed lookup.
