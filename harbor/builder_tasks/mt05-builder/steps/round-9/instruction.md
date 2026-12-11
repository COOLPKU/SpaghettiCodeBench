# Round 9: Provide implicit HEAD for GET

A route declaring GET must also accept and advertise HEAD without requiring HEAD in methods; HEAD uses the same endpoint dispatch but its response body messages must be empty while headers/status remain.
