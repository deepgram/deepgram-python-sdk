"""Regression coverage for the deprecated ``request`` argument on create-key.

Through SDK 7.20, ``manage.v1.projects.keys.create`` took a single ``request`` argument annotated
``Any``, which the SDK handed to the JSON encoder without inspecting it. The 2026-12-01 Fern
regeneration replaced it with explicit keyword arguments, which raises ``TypeError`` for every
caller written against an earlier release.

``_build_create_key_body`` in ``manage/v1/projects/keys/raw_client.py`` keeps the old argument
working. These tests pin the parts a future regeneration could quietly drop.

The central property is **total passthrough**: any object that reached the JSON encoder on 7.20
still reaches it. An earlier version of the shim narrowed the check to ``isinstance(request, dict)``
and silently broke every caller passing a ``Mapping`` that was not a ``dict``, a pydantic model, or
a dataclass. ``test_every_legacy_payload_shape_round_trips`` is the test that catches that class of
regression, so keep its parameter list broad.

Each test asserts on the request body actually put on the wire, not on a request count, and the
keyword-argument cases are exercised on every surface so that a forwarder dropping a field is
caught rather than inferred.
"""

import collections
import collections.abc
import dataclasses
import datetime as dt
import json
import typing
from types import MappingProxyType

import httpx
import pydantic
import pytest
import respx

from deepgram import AsyncDeepgramClient, DeepgramClient
from deepgram.environment import DeepgramClientEnvironment

HOST = "test.deepgram.local"
BASE = f"https://{HOST}"
PROJECT = "project-id"
UTC = dt.timezone.utc

_RESPONSE = {
    "api_key_id": "1234567890abcdef1234567890abcdef",
    "key": "1234567890abcdef1234567890abcdef",
    "comment": "a comment",
    "scopes": ["member"],
}
_MINIMAL = {"comment": "a comment", "scopes": ["member"]}


def _environment() -> DeepgramClientEnvironment:
    return DeepgramClientEnvironment(base=BASE, production=BASE, agent=BASE, agent_rest=BASE)


def _sync_client() -> DeepgramClient:
    return DeepgramClient(environment=_environment(), api_key="test_api_key")


def _async_client() -> AsyncDeepgramClient:
    # respx cannot intercept the auto-detected aiohttp transport, so force plain httpx.
    return AsyncDeepgramClient(environment=_environment(), api_key="test_api_key", httpx_client=httpx.AsyncClient())


def _route() -> respx.Route:
    return respx.post(f"{BASE}/v1/projects/{PROJECT}/keys").mock(return_value=httpx.Response(200, json=_RESPONSE))


def _raw_body(route: respx.Route) -> bytes:
    assert route.call_count == 1
    return bytes(route.calls[0].request.content)


def _body(route: respx.Route) -> typing.Any:
    return json.loads(_raw_body(route))


# --- the four public surfaces, as callables, so every case can run on all of them -------------


def _call_sync(**kwargs: typing.Any) -> None:
    _sync_client().manage.v1.projects.keys.create(project_id=PROJECT, **kwargs)


def _call_sync_raw(**kwargs: typing.Any) -> None:
    _sync_client().manage.v1.projects.keys.with_raw_response.create(project_id=PROJECT, **kwargs)


def _call_async(**kwargs: typing.Any) -> None:
    import asyncio

    async def run() -> None:
        await _async_client().manage.v1.projects.keys.create(project_id=PROJECT, **kwargs)

    asyncio.run(run())


def _call_async_raw(**kwargs: typing.Any) -> None:
    import asyncio

    async def run() -> None:
        await _async_client().manage.v1.projects.keys.with_raw_response.create(project_id=PROJECT, **kwargs)

    asyncio.run(run())


SURFACES = [
    pytest.param(_call_sync, id="sync"),
    pytest.param(_call_sync_raw, id="sync-raw"),
    pytest.param(_call_async, id="async"),
    pytest.param(_call_async_raw, id="async-raw"),
]
Caller = typing.Callable[..., None]


# --- payload shapes ---------------------------------------------------------------------------


class _Model(pydantic.BaseModel):
    comment: str
    scopes: typing.List[str]


@dataclasses.dataclass
class _Dataclass:
    comment: str
    scopes: typing.List[str]


class _Mapping(collections.abc.Mapping):
    """A Mapping that is deliberately not a dict subclass."""

    def __init__(self, data: typing.Dict[str, typing.Any]) -> None:
        self._data = data

    def __getitem__(self, key: str) -> typing.Any:
        return self._data[key]

    def __iter__(self) -> typing.Iterator[str]:
        return iter(self._data)

    def __len__(self) -> int:
        return len(self._data)


@pytest.mark.parametrize(
    "payload",
    [
        pytest.param(dict(_MINIMAL), id="dict"),
        pytest.param(collections.OrderedDict(_MINIMAL), id="OrderedDict"),
        pytest.param(collections.UserDict(_MINIMAL), id="UserDict"),
        pytest.param(MappingProxyType(dict(_MINIMAL)), id="MappingProxyType"),
        pytest.param(_Mapping(dict(_MINIMAL)), id="abc.Mapping"),
        pytest.param(_Model(**_MINIMAL), id="pydantic-model"),
        pytest.param(_Dataclass(**_MINIMAL), id="dataclass"),
    ],
)
def test_every_legacy_payload_shape_round_trips(payload: typing.Any) -> None:
    """The old argument was annotated ``Any``, so none of these may be rejected.

    Restricting the shim to ``dict`` passes a naive test suite while breaking real callers, so
    this list is deliberately wider than the types the endpoint documents.
    """
    with respx.mock:
        route = _route()
        _call_sync(request=payload)
        assert _body(route) == _MINIMAL


MAPPING_TYPES = [
    pytest.param(dict, id="dict"),
    pytest.param(collections.OrderedDict, id="OrderedDict"),
    pytest.param(collections.UserDict, id="UserDict"),
    pytest.param(MappingProxyType, id="MappingProxyType"),
    pytest.param(_Mapping, id="abc.Mapping"),
]


@pytest.mark.parametrize("mapping_type", MAPPING_TYPES)
def test_keyword_arguments_merge_into_any_mapping_type(mapping_type: typing.Any) -> None:
    """Merging must work for every Mapping, not only for dict.

    The merge branch is the one place the shim has to recognise the argument as a mapping rather
    than forward it untouched, so narrowing it to ``dict`` here turns a working call into a
    ``TypeError`` the moment a caller combines the old argument with a new keyword one. The
    passthrough path hides that, which is why this case is tested separately.
    """
    with respx.mock:
        route = _route()
        _call_sync(request=mapping_type(dict(_MINIMAL)), comment="override")
        assert _body(route) == {"comment": "override", "scopes": ["member"]}


def test_legacy_and_current_call_shapes_send_the_same_body() -> None:
    with respx.mock:
        route = _route()
        _call_sync(request=dict(_MINIMAL))
        legacy = _body(route)

    with respx.mock:
        route = _route()
        _call_sync(comment="a comment", scopes=["member"])
        current = _body(route)

    assert legacy == _MINIMAL
    assert legacy == current


def test_legacy_mapping_forwards_unknown_keys() -> None:
    """The old argument was never filtered, so a key the spec has not caught up with still ships."""
    with respx.mock:
        route = _route()
        _call_sync(request={**_MINIMAL, "not_in_the_spec": True})
        assert _body(route) == {**_MINIMAL, "not_in_the_spec": True}


def test_legacy_mapping_requires_no_field() -> None:
    """The old call had no required fields; the server decided what a valid body was."""
    with respx.mock:
        route = _route()
        _call_sync(request={})
        assert _body(route) == {}


def test_request_none_still_sends_an_empty_body() -> None:
    """``request=None`` sent an empty body on 7.20, so it must not become a client-side error.

    This is why ``request`` defaults to the OMIT sentinel rather than to ``None``: the two have to
    stay distinguishable.
    """
    with respx.mock:
        route = _route()
        _call_sync(request=None)
        assert _raw_body(route) == b""


@pytest.mark.parametrize(
    "payload,expected",
    [pytest.param("a comment", b'"a comment"', id="str"), pytest.param([1, 2, 3], b"[1,2,3]", id="list")],
)
def test_non_mapping_payloads_are_forwarded_rather_than_rejected(payload: typing.Any, expected: bytes) -> None:
    """These reach the server and come back a 4xx, exactly as they did on 7.20.

    Turning them into a client-side ``TypeError`` would be a nicer API and a breaking change.
    """
    with respx.mock:
        route = _route()
        _call_sync(request=payload)
        assert _raw_body(route) == expected


# --- merge semantics --------------------------------------------------------------------------


def test_keyword_arguments_override_the_legacy_mapping() -> None:
    with respx.mock:
        route = _route()
        _call_sync(request={"comment": "from the mapping", "scopes": ["member"]}, comment="from the keyword argument")
        assert _body(route) == {"comment": "from the keyword argument", "scopes": ["member"]}


def test_keyword_arguments_override_every_field_and_keep_unknown_keys() -> None:
    with respx.mock:
        route = _route()
        _call_sync(
            request={
                "comment": "mapping",
                "scopes": ["mapping"],
                "tags": ["mapping"],
                "time_to_live_in_seconds": 1,
                "keep_me": "yes",
            },
            comment="keyword",
            scopes=["keyword"],
            tags=["keyword"],
            time_to_live_in_seconds=2,
            expiration_date=dt.datetime(2030, 1, 2, 3, 4, 5, tzinfo=UTC),
        )
        assert _body(route) == {
            "comment": "keyword",
            "scopes": ["keyword"],
            "tags": ["keyword"],
            "time_to_live_in_seconds": 2,
            "expiration_date": "2030-01-02T03:04:05Z",
            "keep_me": "yes",
        }


def test_non_mapping_payload_combined_with_keyword_arguments_raises() -> None:
    """There is nothing to merge a keyword argument into, so this is rejected rather than guessed."""
    with respx.mock:
        _route()
        with pytest.raises(TypeError, match="must be a mapping when keyword arguments"):
            _call_sync(request=typing.cast(typing.Any, "a comment"), comment="a comment")


# --- the explicit keyword arguments, on every surface -------------------------------------------


@pytest.mark.parametrize("caller", SURFACES)
def test_every_optional_keyword_argument_reaches_the_wire(caller: Caller) -> None:
    """``tags``, ``expiration_date`` and ``time_to_live_in_seconds`` are forwarded, not dropped.

    Both ``client.py`` and ``raw_client.py`` are frozen in ``.fernignore``, so a future regeneration
    cannot repair drift here. Without this, a forwarder could stop passing a field and every other
    test would still pass.
    """
    with respx.mock:
        route = _route()
        caller(
            comment="a comment",
            scopes=["member"],
            tags=["tag-1"],
            expiration_date=dt.datetime(2030, 1, 2, 3, 4, 5, tzinfo=UTC),
            time_to_live_in_seconds=60,
        )
        assert _body(route) == {
            "comment": "a comment",
            "scopes": ["member"],
            "tags": ["tag-1"],
            "expiration_date": "2030-01-02T03:04:05Z",
            "time_to_live_in_seconds": 60,
        }


@pytest.mark.parametrize("caller", SURFACES)
def test_legacy_mapping_reaches_the_wire_on_every_surface(caller: Caller) -> None:
    with respx.mock:
        route = _route()
        caller(request=dict(_MINIMAL))
        assert _body(route) == _MINIMAL


@pytest.mark.parametrize("caller", SURFACES)
def test_omitting_both_call_shapes_raises_on_every_surface(caller: Caller) -> None:
    """Widening ``comment`` and ``scopes`` to optional must not let a caller omit them silently."""
    with respx.mock:
        _route()
        with pytest.raises(TypeError, match="comment"):
            caller(scopes=["member"])
        with pytest.raises(TypeError, match="scopes"):
            caller(comment="a comment")


# --- values that are falsy or null ---------------------------------------------------------------


@pytest.mark.parametrize(
    "kwargs,expected",
    [
        pytest.param({"comment": "", "scopes": ["member"]}, {"comment": "", "scopes": ["member"]}, id="empty-comment"),
        pytest.param({"comment": "a comment", "scopes": []}, {"comment": "a comment", "scopes": []}, id="empty-scopes"),
    ],
)
def test_falsy_values_are_sent_rather_than_treated_as_absent(
    kwargs: typing.Dict[str, typing.Any], expected: typing.Dict[str, typing.Any]
) -> None:
    """A supplied-but-falsy value is a value. Testing truthiness here would silently drop it."""
    with respx.mock:
        route = _route()
        _call_sync(**kwargs)
        assert _body(route) == expected


@pytest.mark.parametrize("field", ["comment", "scopes", "tags", "expiration_date", "time_to_live_in_seconds"])
def test_explicit_none_overrides_the_mapping_uniformly(field: str) -> None:
    """``None`` means a null value for all five fields, never "omitted".

    Every argument defaults to the OMIT sentinel so this stays uniform. An earlier version defaulted
    ``comment`` and ``scopes`` to ``None``, which made an explicit ``None`` silently ignored for two
    of the five while the other three sent JSON null.
    """
    with respx.mock:
        route = _route()
        _call_sync(request={**_MINIMAL, "tags": ["tag-1"]}, **{field: None})
        assert _body(route)[field] is None
