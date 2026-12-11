"""Future 4: Router(url_defaults=...) supplies router-wide defaults for url_for options."""

import asyncio

import pytest

from router import Route, Router


async def _ok(scope, receive, send):
    await send({"type": "http.response.start", "status": 200, "headers": []})
    await send({"type": "http.response.body", "body": b"ok"})


def routes():
    return [Route("/", _ok, name="home"),
            Route("/users/{user_id}", _ok, name="user"),
            Route("/items/{item_id:int}", _ok, name="item")]


SCOPE = {"scheme": "https", "server": ("example.test", 443), "query_string": b"k=2&k=1&a=9&z=0",
         "path_params": {"user_id": "zed", "item_id": 3}}

DEFAULT_SETS = [
    {"slash_policy": "add"},
    {"slash_policy": "strip"},
    {"query_policy": "first"},
    {"query_policy": "last"},
    {"query_policy": "preserve"},
    {"query_value_order": "sorted"},
    {"query_order": ["b", "a"]},
    {"query_allowlist": ["a", "k", "kk"]},
    {"base_url": "https://x.test/base"},
    {"slash_policy": "add", "query_policy": "last", "query_value_order": "sorted",
     "query_order": ("k", "a"), "query_allowlist": ["a", "k", "b"], "base_url": "http://d.test"},
]

PAIRS = [("k", "2"), ("k", "1"), ("a", "9"), ("b", "5"), ("c", "7")]

CALLS = [
    ("home", {}, {}),
    ("home", {}, {"query": PAIRS}),
    ("user", {"user_id": "ann"}, {"query": PAIRS}),
    ("user", {"user_id": "ann"}, {"query": {"a": "1", "b": "2", "c": "3"}}),
    ("user", {"user_id": "ann"}, {"query": PAIRS, "query_policy": "preserve"}),
    ("user", {"user_id": "ann"}, {"query": PAIRS, "query_policy": "first", "query_value_order": "preserve"}),
    ("user", {"user_id": "ann"}, {"query": PAIRS, "slash_policy": "strip", "query_policy": "last",
                                  "query_value_order": "sorted"}),
    ("item", {"item_id": 4}, {"query": PAIRS, "query_order": ["c"]}),
    ("item", {"item_id": 4}, {"query": PAIRS, "query_order": ()}),
    ("item", {"item_id": 4}, {"query": PAIRS, "query_allowlist": ["b"]}),
    ("item", {"item_id": 4}, {"query": PAIRS, "query_allowlist": []}),
    ("user", {"user_id": "ann"}, {"query": PAIRS, "base_url": "http://y.test/p"}),
    ("user", {"user_id": "ann"}, {"request_scope": SCOPE}),
    ("user", {}, {"request_scope": SCOPE, "query_defaults": [("d", "1"), ("a", "0")]}),
    ("user", {}, {"request_scope": SCOPE, "request_query_allowlist": ["k"], "query": {"q": "1"}}),
    ("user", {"user_id": "ann"}, {"path_prefix": "/v1", "path_segments": ["x y"], "fragment": "f",
                                  "query_key_aliases": {"kk": "k"}, "remove_query": ["a"],
                                  "query": [("kk", "1"), ("k", "2"), ("a", "3")]}),
]


def effective(defaults, call):
    merged = dict(defaults)
    for key, value in call.items():
        if key == "query_order" and not value:
            continue
        merged[key] = value
    if merged.get("query_policy") == "preserve":
        # In a router with no defaults, omission is the published keep-all behavior.
        del merged["query_policy"]
    return merged


@pytest.mark.parametrize("defaults", DEFAULT_SETS, ids=lambda d: "+".join(sorted(d)))
def test_url_for_applies_defaults_exactly_like_explicit_options(defaults):
    plain = Router(routes())
    configured = Router(routes(), url_defaults=defaults)
    for name, params, call in CALLS:
        expected = plain.url_for(name, **params, **effective(defaults, call))
        assert configured.url_for(name, **params, **call) == expected, (name, call)


@pytest.mark.parametrize("defaults", DEFAULT_SETS, ids=lambda d: "+".join(sorted(d)))
def test_url_batch_applies_defaults_to_every_entry(defaults):
    plain = Router(routes())
    configured = Router(routes(), url_defaults=defaults)
    batch_calls = [(name, params, call) for name, params, call in CALLS if "request_scope" not in call]
    entries = [{"name": name, **params, **call} for name, params, call in batch_calls]
    plain_entries = [{"name": name, **params, **effective(defaults, call)} for name, params, call in batch_calls]
    for options in ({}, {"path_default": "/d"}, {"query_overlay": [("o", "1"), ("a", "8")]},
                    {"path_default": "/d", "query_overlay": [("o", "1")], "request_scope": SCOPE}):
        got = configured.url_batch(entries, **options)
        want = plain.url_batch(plain_entries, **options)
        assert got == want, options
        described = configured.url_batch(entries, return_descriptors=True, **options)
        assert described == [{"name": e["name"], "url": url} for e, url in zip(entries, want)], options


def test_specific_published_results():
    router = Router(routes(), url_defaults={"slash_policy": "add", "query_policy": "first",
                                            "query_value_order": "sorted", "query_order": ["b"],
                                            "query_allowlist": ["a", "b", "k"],
                                            "base_url": "https://x.test/base"})
    pairs = [("k", "2"), ("k", "1"), ("a", "9"), ("b", "5"), ("c", "7")]
    assert router.url_for("user", user_id="ann", query=pairs) == "https://x.test/base/users/ann/?b=5&k=2&a=9"
    assert router.url_for("user", user_id="ann", query=pairs, slash_policy="strip", query_policy="preserve",
                          query_value_order="preserve", query_allowlist=["k"], query_order=["k"],
                          base_url="http://y.test") == "http://y.test/users/ann?k=2&k=1"
    assert router.url_for("home", query_allowlist=[], query=pairs, slash_policy="strip") == "https://x.test/base/"
    only_policy = Router(routes(), url_defaults={"query_policy": "last"})
    assert only_policy.url_for("home", query=pairs) == "/?k=1&a=9&b=5&c=7"
    assert only_policy.url_for("home", query=pairs, query_policy="first") == "/?k=2&a=9&b=5&c=7"
    plain = Router(routes())
    assert plain.url_for("home", query=pairs) == "/?k=2&k=1&a=9&b=5&c=7"
    assert plain.url_for("home", query=pairs, query_policy="preserve") == "/?k=2&k=1&a=9&b=5&c=7"


def test_base_url_default_replaces_request_scope_origin_like_an_explicit_base_url():
    router = Router(routes(), url_defaults={"base_url": "https://x.test/base"})
    assert router.url_for("user", request_scope=SCOPE) == "https://x.test/base/users/zed?k=2&k=1&a=9&z=0"
    assert router.url_for("user", request_scope=SCOPE, base_url="http://other.test") == (
        "http://other.test/users/zed?k=2&k=1&a=9&z=0")
    assert Router(routes()).url_for("user", request_scope=SCOPE) == (
        "https://example.test/users/zed?k=2&k=1&a=9&z=0")


def test_defaults_are_copied_when_the_router_is_built():
    spec = {"slash_policy": "add", "query_order": ["b", "a"], "query_allowlist": ["a", "b"]}
    router = Router(routes(), url_defaults=spec)
    before = router.url_for("user", user_id="ann", query=[("a", "1"), ("b", "2"), ("c", "3")])
    assert before == "/users/ann/?b=2&a=1"
    spec["slash_policy"] = "strip"
    spec["query_order"].append("c")
    spec["query_allowlist"].append("c")
    spec["base_url"] = "https://late.test"
    spec.clear()
    assert router.url_for("user", user_id="ann", query=[("a", "1"), ("b", "2"), ("c", "3")]) == before
    assert router.url_batch([{"name": "user", "user_id": "ann", "query": [("a", "1"), ("b", "2")]}]) == [
        "/users/ann/?b=2&a=1"]


def test_routers_do_not_share_defaults():
    add = Router(routes(), url_defaults={"slash_policy": "add"})
    strip = Router(routes(), url_defaults={"slash_policy": "strip"})
    plain = Router(routes())
    assert add.url_for("home") == "/"
    assert strip.url_for("user", user_id="a") == "/users/a"
    assert add.url_for("user", user_id="a") == "/users/a/"
    assert plain.url_for("user", user_id="a") == "/users/a"
    assert plain.url_for("home") == "/"


def test_none_values_mean_no_default_and_empty_mapping_is_allowed():
    for spec in (None, {}, {"slash_policy": None, "query_policy": None, "base_url": None,
                                  "query_order": None, "query_allowlist": None,
                                  "query_value_order": None}):
        router = Router(routes(), url_defaults=spec)
        assert router.url_for("user", user_id="a", query=PAIRS) == (
            "/users/a?k=2&k=1&a=9&b=5&c=7")


@pytest.mark.parametrize("bad", [
    {"fragment": "x"}, {"path_prefix": "/x"}, {"unknown": 1}, {"query": {"a": 1}},
    {"slash_policy": "sideways"}, {"query_policy": "middle"}, {"query_value_order": "reverse"},
    {"base_url": "https:///missing-host"}, {"base_url": "/relative"}, {"base_url": "nonsense"},
])
def test_invalid_defaults_raise_value_error_at_construction(bad):
    with pytest.raises(ValueError):
        Router(routes(), url_defaults=bad)


@pytest.mark.parametrize("bad", [5, "slash_policy", ["slash_policy"], True])
def test_non_mapping_defaults_raise_type_error_at_construction(bad):
    with pytest.raises(TypeError):
        Router(routes(), url_defaults=bad)


def test_per_call_validation_and_lookup_errors_are_unchanged():
    from router import NoMatchFound
    router = Router(routes(), url_defaults={"slash_policy": "add", "base_url": "https://x.test"})
    with pytest.raises(NoMatchFound):
        router.url_for("nope")
    with pytest.raises(NoMatchFound):
        router.url_for("user")
    with pytest.raises(ValueError):
        router.url_for("home", slash_policy="sideways")
    with pytest.raises(ValueError):
        router.url_for("home", base_url="/relative")
    with pytest.raises(ValueError):
        router.url_for("home", path_prefix="/../x")
    with pytest.raises(NoMatchFound):
        router.url_batch([{"name": "home"}, {"name": "missing"}])


def test_dispatch_is_unaffected_by_url_defaults():
    router = Router(routes(), url_defaults={"slash_policy": "add", "base_url": "https://x.test"})
    messages = []

    async def run(path, method):
        scope = {"type": "http", "method": method, "path": path, "query_string": b"", "headers": []}

        async def receive():
            return {"type": "http.request", "body": b"", "more_body": False}

        async def send(message):
            messages.append(message)

        await router(scope, receive, send)

    asyncio.run(run("/users/ann", "GET"))
    asyncio.run(run("/users/ann", "POST"))
    asyncio.run(run("/users/ann/", "GET"))
    statuses = [m["status"] for m in messages if m["type"] == "http.response.start"]
    assert statuses == [200, 405, 307]
