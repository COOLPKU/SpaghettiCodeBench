# Round 23: Apply a path prefix

url_for accepts path_prefix; compose it with the generated path using slash-safe segment joining, rejecting dot and dot-dot segments (including percent-decoded forms) with ValueError.
