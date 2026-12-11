# Round 10: Resolve exactly one language per file

Add `for_filename(filename)` returning the single matching descriptor. Zero matches raises `RegistrationError` naming the filename; more than one match raises `RegistrationError` listing the competing language names.

Preserve all earlier published behavior. Implement this in the product namespace `langdesk`. Use only the Python standard library; do not import the original upstream product.

Examples:
- one "*.m" descriptor: for_filename("file.m") is that descriptor
- no descriptors: for_filename("file.m") raises RegistrationError
- two "*.m" descriptors: for_filename("file.m") raises RegistrationError containing "file.m"

Errors and side effects:
- Both failure modes raise RegistrationError rather than returning None or picking arbitrarily.
- Successful resolution performs no mutation.
