# Future 4 — router-wide URL generation defaults

The canonical app ships the ordered ASGI router in `router.py`, including
`Router.url_for` with its option keywords and `Router.url_batch`, whose entries
are passed to `url_for`. This change adds exactly one capability: router-wide
defaults for URL generation options.

## Required behavior

`Router(routes=(), *, redirect_slashes=True, url_defaults=None)` gains a
`url_defaults` keyword: `None` or a mapping from option name to a default value.
Allowed option names: `slash_policy`, `query_policy`, `query_value_order`,
`query_order`, `query_allowlist` and `base_url`.

- For every `url_for` call, an option that the call leaves unset takes the
  router default. Unset means `None`, except `query_order`, where an omitted or
  empty value is unset. An option passed explicitly by the caller (including
  `query_policy="preserve"`, `query_value_order="preserve"` and an empty
  `query_allowlist=[]`) always wins over the default.
- This future supports the literal `query_policy="preserve"` both as a router
  default and as a per-call option, even on routers without defaults. It keeps
  all repeated values, like the existing behavior when no duplicate-selection
  policy is in effect. Passing `None` still means to use the router default.
- A default behaves exactly as if the caller had passed it: the same validation
  and the same position in the existing pipeline. A default `base_url`
  supplies the origin and therefore replaces the origin of `request_scope`
  just as an explicit `base_url` does; defaults apply to inherited request
  query pairs, `query_defaults` and `query_overlay` pairs like explicit options.
- `url_batch` applies the defaults to every entry (including with
  `return_descriptors=True`, `path_default`, `query_overlay` and
  `request_scope`); an entry's own option overrides the default for that entry
  only.
- A `None` value in `url_defaults` is the same as an absent key. The mapping
  (and sequences inside it) is copied when the router is built; later changes
  to the caller's objects do not affect the router, and routers never share
  defaults.
- Dispatch (`__call__`) is unaffected.

Except for the explicit `"preserve"` selector described above,
`url_defaults=None` (the default, including when omitted) leaves URL generation
unchanged.

## Errors

At construction: a `url_defaults` that is neither `None` nor a mapping raises
`TypeError`; an unknown option name (including any `url_for` option not listed
above), a `slash_policy` other than `"add"`/`"strip"`, a `query_policy` other
than `"preserve"`/`"first"`/`"last"`, a `query_value_order` other than
`"preserve"`/`"sorted"`, or a `base_url` that `url_for` would reject as
malformed, raises `ValueError`. Per-call validation, `NoMatchFound` and
unexpected/missing parameter errors are unchanged, and explicit invalid options
still raise as before.

## Regression scope

Path, prefix, segment, fragment, alias, removal, inheritance and batch rules,
route dispatch, `405`/`OPTIONS` and trailing-slash redirects are unchanged.
