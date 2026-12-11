# Round 39: Generate request-aware batches

url_batch accepts request_scope and passes it to every entry, so origin, inherited query, and inherited path parameters use the same immutable context unless an entry overrides them.
