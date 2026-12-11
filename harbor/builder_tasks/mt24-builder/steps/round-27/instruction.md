# Round 27: Clear cached models selectively

Add `clear_cache(name=None)`: with a case-insensitive language name evict only that language's cached models and return the number removed (0 for an unknown name); with None evict everything and return the total removed. A non-string non-None name raises `RegistrationError`.

Preserve all earlier published behavior. Implement this in the product namespace `langdesk`. Use only the Python standard library; do not import the original upstream product.

Examples:
- after caching one model per language: clear_cache("ONE") -> 1, then clear_cache("one") -> 0
- rebuilding after eviction calls the parser again
- clear_cache() -> 2 when two language models remain cached, then 0
- clear_cache(3) raises RegistrationError

Errors and side effects:
- A rejected name cannot evict anything.
- Eviction never touches registrations.
