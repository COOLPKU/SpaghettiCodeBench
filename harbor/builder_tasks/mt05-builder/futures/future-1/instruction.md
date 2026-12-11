# Future 1 — router mount prefix

The canonical app ships the ordered ASGI router in `router.py`: `Router`, `Route`,
`NoMatchFound`, static and `{name:int}` path dispatch in declaration order,
method negotiation with `405`/`OPTIONS`, trailing-slash `307` redirects, and
`url_for`/`url_batch` URL generation. This change adds exactly one capability:
mounting a whole router under a path prefix, consistently for dispatch and for
URL generation.

## Required behavior

`Router(routes=(), *, redirect_slashes=True, mount_prefix=None)` gains a
`mount_prefix` keyword. It is `None` (not mounted) or a string that starts with
`"/"`, does not end with `"/"`, and whose `"/"`-separated segments are all
non-empty and none is `"."` or `".."` (for example `"/api"` or `"/api/v1"`).

Dispatch of a mounted router:

- A request path is *under the mount* when it equals `mount_prefix` or starts
  with `mount_prefix + "/"` (exact, case-sensitive string comparison; `"/apix"`
  is not under `"/api"`). The remainder after the prefix is the path that the
  routes see; an empty remainder is the path `"/"`. So `"/api"` and `"/api/"`
  both dispatch the route declared as `"/"`.
- Matching, `path_params`, converters, declaration-order first match, `HEAD`
  body suppression, the `405` response with its sorted `Allow` union, the `204`
  `OPTIONS` reply and the `404` body behave exactly as at canonical41, applied
  to the remainder. The endpoint receives the original request scope with only
  `path_params` added (its `path` still includes the prefix).
- A request path that is not under the mount is a plain `404` (same body and
  content type as the built-in one): no endpoint is called, no redirect is sent,
  and no `Allow` header is produced, whatever the method.
- Trailing-slash redirects (`redirect_slashes=True`) look at the remainder
  exactly as before (the root remainder `"/"` never redirects). The `307`
  `Location` is the mount prefix followed by the alternate remainder path, then
  the original query string as before. With `redirect_slashes=False` there are
  no redirects.

URL generation of a mounted router (`url_for`, and therefore every entry of
`url_batch`, including `return_descriptors=True`, `path_default`,
`query_overlay` and `request_scope`):

- The mount prefix is the outermost path component: the generated path is
  `mount_prefix`, then `path_prefix`/`path_default` if any, then the route path,
  then `path_segments`. Add the mount without changing the existing behavior of
  `path_prefix` or `path_default`. With neither of those options nor any
  `path_segments`, the route `"/"` produces exactly `mount_prefix` (e.g.
  `"/api"`), and `"/users/{user_id}"` with `user_id="ann"` produces
  `"/api/users/ann"`.
- `slash_policy`, query handling, `fragment`, `base_url` and `request_scope`
  origin are applied afterwards, unchanged. `slash_policy="add"` on the root
  route therefore gives `"/api/"` and `"strip"` gives `"/api"`.
- A path generated without `slash_policy` (and without query) dispatches to the
  same route when requested from the mounted router.

With `mount_prefix=None` (the default, including when omitted) every dispatch
and URL result is exactly as at canonical41.

## Errors

An invalid `mount_prefix` (any value other than `None` or a string satisfying
the rules above, including non-strings, `""`, `"/"`, `"api"`, `"/api/"`,
`"//api"`, `"/api//v1"`, and any prefix with a `"."` or `".."` segment) raises
`ValueError` when the `Router` is constructed. `NoMatchFound` and the existing
`ValueError` cases of URL generation are unchanged.

## Regression scope

Route ordering, converters, method negotiation and `OPTIONS`, trailing-slash
redirect rules, and every `url_for` / `url_batch` option other than the mount
are unchanged. `router.py` keeps its canonical exports.
