# Round 30: Header parameter source

Add source="header": scalar access returns the first comma-separated field value, list access returns all comma-separated values in order, and names are case-insensitive without casefold.

Preserve all earlier published behavior. Implement this in the product namespace `wsgibound`. Use only the Python standard library; do not import the original upstream product.

Examples:
- X-Count header yields "7"
- Accept yields two ordered values

Errors and side effects:
Header values are split on commas for list access; absent headers follow the normal default/required policy.
