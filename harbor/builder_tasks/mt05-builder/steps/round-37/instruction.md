# Round 37: Apply batch path defaults

Add Router.url_batch(entries, path_default=None) where each entry is a mapping accepted by url_for and includes name; generate each named URL in input order, using the batch default only where an entry omits path_prefix; each entry remains independent.
