# Round 30: Resolve media charset

Add content_type_charset(value, default="utf-8") resolving charset aliases through codecs.lookup; unknown codecs raise LookupError.
The following executable examples specify exact API names, output types, error wording and supported input boundaries:

def test_charset():
 from mediaforge import content_type_charset
 import pytest
 assert content_type_charset('application/json; charset=UTF8') == 'utf-8'
 with pytest.raises(LookupError): content_type_charset('text/plain; charset=unknown-codec')

The following additional probe is part of the same round behavior:
- assert content_type_charset('text/plain') == 'utf-8'

Preserve all earlier published behavior. Implement this in the product namespace `mediaforge`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert content_type_charset('application/json; charset=UTF8') == 'utf-8'

Errors and side effects:
Raise the specified TypeError or ValueError for invalid input; inputs are not mutated.
