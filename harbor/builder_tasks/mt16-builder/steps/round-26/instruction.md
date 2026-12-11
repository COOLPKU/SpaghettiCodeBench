# Round 26: Prefer keyword overrides over environment

from_env() accepts setting keywords as an explicit layer; those values override matching environment settings.

Preserve all earlier published behavior. Implement this in the product namespace `isortconfig`. Use only the Python standard library; do not import the original upstream product.

Examples:
- keyword 77 and explicit provenance beat environment 99

Errors and side effects:
- Before this round, unexpected keyword arguments raise TypeError; keywords win afterward.
