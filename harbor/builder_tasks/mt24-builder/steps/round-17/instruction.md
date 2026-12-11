# Round 17: Register model processors

Add `ProcessorDescriptor(name, function, *, priority=0)` and `ProcessorRegistry` with `register(processor)` returning the descriptor, `descriptors()` in registration order and `__len__`. Registration rejects a non-descriptor object or a non-callable function with `RegistrationError` before inserting anything.

Preserve all earlier published behavior. Implement this in the product namespace `langdesk`. Use only the Python standard library; do not import the original upstream product.

Examples:
- registry.register(ProcessorDescriptor("strip", str.strip)) returns that descriptor
- registry.descriptors() -> (strip, upper) in registration order
- registry.register("strip") raises RegistrationError
- registry.register(ProcessorDescriptor("broken", None)) raises RegistrationError

Errors and side effects:
- Type and callable validation happen before insertion; failures leave the registry empty.
- No processor is invoked during registration.
