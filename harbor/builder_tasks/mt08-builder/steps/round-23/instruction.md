# Round 23: Let a call timeout override the configured timeout

Extend the bounded synchronous urlkit client with exactly this behavior: Let a call timeout override the configured timeout. Public API: ClientConfig(base_url="", timeout=None, headers={}) is immutable; HttpClient(config=None) exposes request(method, url, *, params=None, headers=None, data=None, json_body=None, timeout=None) and get(url, **kwargs); Response exposes status_code, headers, content, text, url and closed; failures raise ClientError. Keep every earlier request, configuration, response, error and timeout contract working. Use only urllib.request from the standard library.

Preserve all earlier published behavior. Implement this in the product namespace `urlkit`. Use only the Python standard library; do not import the original upstream product.

Examples:
- get(url, timeout=1) overrides ClientConfig(timeout=4) for that call.

Errors and side effects:
Caller mappings are never mutated. Transport and HTTP failures stay observable; no retries, redirect policies or implicit recovery are added. Invalid arguments raise ValueError or TypeError as stated by the round test.
