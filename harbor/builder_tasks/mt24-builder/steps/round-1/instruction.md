# Round 1: Match filenames with a language descriptor

Create `RegistrationError(Exception)` and a `LanguageDescriptor(name, patterns, parser=None, *, priority=0, description="")` value whose `patterns` attribute is a tuple: a single string becomes a one-element tuple and `None` becomes `()`. Add `descriptor.matches(filename)`, which returns True when any declared pattern matches the filename with `fnmatch.fnmatch`. A patternless descriptor never matches. Work only inside this local registry slice; do not build a grammar generator or emulate the textX parser API.

Preserve all earlier published behavior. Implement this in the product namespace `langdesk`. Use only the Python standard library; do not import the original upstream product.

Examples:
- LanguageDescriptor("notes", "*.txt").matches("notes.txt") -> True
- LanguageDescriptor("notes", "*.txt").matches("dir/notes.txt") -> True because fnmatch lets "*" span "/"
- LanguageDescriptor("metadata", None).patterns -> ()
- LanguageDescriptor("metadata", None).matches("anything.txt") -> False

Errors and side effects:
- A non-string, non-None pattern passed to the descriptor raises TypeError.
- RegistrationError is an Exception subclass so callers can catch every registration problem.
- Matching never mutates the descriptor or touches the filesystem.
