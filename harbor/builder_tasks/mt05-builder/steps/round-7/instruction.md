# Round 7: Negotiate one allowed method

Route accepts methods; a matching path with an unsupported method emits 405 and an Allow header containing the declared method, while supported methods still dispatch.
