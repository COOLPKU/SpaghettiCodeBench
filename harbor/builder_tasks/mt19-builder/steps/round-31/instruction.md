# Round 31: Accept header lookup helper

Add negotiate_headers(available, headers) reading Accept case insensitively.
The following executable examples specify exact API names, output types, error wording and supported input boundaries:

def test_31():
 import pytest
 from mediaforge import negotiate_headers
 assert negotiate_headers(["application/json"],{"accept":"application/json"}) == "application/json"

The following additional probe is part of the same round behavior:
- assert negotiate_headers(['application/json'], {'accept':'*/*;q=0'}) is None

Preserve all earlier published behavior. Implement this in the product namespace `mediaforge`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert negotiate_headers(["application/json"],{"accept":"application/json"}) == "application/json"

Errors and side effects:
Raise the specified TypeError or ValueError for invalid input; inputs are not mutated.
