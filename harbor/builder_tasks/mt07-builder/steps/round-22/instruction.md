# Round 22: Export ordinary CSV

Implement this single behavior in the existing `fluxslice` package. Preserve prior round behavior.

Add TableList.to_csv(columns=None, delimiter=',') producing ordinary quoted CSV with LF endings, inferred first-seen headers or explicit headers, and empty cells for None/missing.

Observable contract: ['Comma, quote, newline, datetime, None, and explicit missing columns round-trip through csv.reader.']

Errors and side effects: Empty inferred table returns ''; explicit headers emit a header; source is unchanged.
