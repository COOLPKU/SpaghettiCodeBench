# Round 28: Cron anchor lower bound

Cron next-run results are never earlier than the record's `run_at` anchor, even when the probe instant precedes the anchor and the cron fields also matched earlier minutes.

Preserve all earlier published behavior. Implement this in the product namespace `skedlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- a Wednesday-noon anchor with cron '0 9 *' first fires Thursday 09:00
- the same-day 09:00 slot before the anchor is skipped

Errors and side effects:
- An anchor with seconds is rounded up to the next whole minute before matching.
- Probes far before the anchor still start at the anchor.
