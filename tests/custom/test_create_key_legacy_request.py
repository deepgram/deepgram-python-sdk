"""Regression coverage for the deprecated ``request`` argument on create-key.

Through SDK 7.20, ``manage.v1.projects.keys.create`` took a single opaque ``request`` mapping,
typed ``Any``, which the SDK forwarded to the server without validating or filtering it. The
2026-12-01 Fern regeneration replaced it with explicit keyword arguments, which raises
``TypeError`` for every caller written against an earlier release.

``_build_create_key_body`` in ``manage/v1/projects/keys/raw_client.py`` keeps the old form
working. These tests pin the parts of that behavior a future regeneration could quietly drop:
that the legacy mapping is forwarded verbatim rather than validated, that explicit keyword
arguments win over it, and that both call shapes produce the same request body on the sync,
async, and ``with_raw_response`` surfaces.
"""

import json
import typing

import httpx
import pytest
import respx

from deepgram import AsyncDeepgramClient, DeepgramClient
from deepgram.environment import DeepgramClientEnvironment

HOST = "test.deepgram.local"
BASE = f"https://{HOST}"
PROJECT = "project-id"


def _environment() -> DeepgramClientEnvironment:
    return DeepgramClientEnvironment(base=BASE, production=BASE, agent=BASE, agent_rest=BASE)


def _sync_client() -> DeepgramClient:
    return DeepgramClient(environment=_environment(), api_key="test_api_key")


def _async_client() -> AsyncDeepgramClient:
    # respx cannot intercept the auto-detected aiohttp transport, so force plain httpx.
    return AsyncDeepgramClient(environment=_environment(), api_key="test_api_key", httpx_client=httpx.AsyncClient())


_RESPONSE = {
    "api_key_id": "1234567890abcdef1234567890abcdef",
    "key": "1234567890abcdef1234567890abcdef",
    "comment": "a comment",
    "scopes": ["member"],
}


def _sent_body(route: respx.Route) -> typing.Dict[str, typing.Any]:
    """The JSON body of the single request recorded against ``route``."""
    assert route.call_count == 1
    request = route.calls[0].request
    return typing.cast(typing.Dict[str, typing.Any], json.loads(request.content))


def _route() -> respx.Route:
    return respx.post(f"{BASE}/v1/projects/{PROJECT}/keys").mock(return_value=httpx.Response(200, json=_RESPONSE))


def test_legacy_request_mapping_and_keyword_arguments_send_the_same_body() -> None:
    """The two call shapes are interchangeable for the fields the endpoint declares."""
    with respx.mock:
        route = _route()
        _sync_client().manage.v1.projects.keys.create(
            project_id=PROJECT, request={"comment": "a comment", "scopes": ["member"]}
        )
        legacy_body = _sent_body(route)

    with respx.mock:
        route = _route()
        _sync_client().manage.v1.projects.keys.create(project_id=PROJECT, comment="a comment", scopes=["member"])
        current_body = _sent_body(route)

    assert legacy_body == {"comment": "a comment", "scopes": ["member"]}
    assert legacy_body == current_body


def test_legacy_request_mapping_forwards_unknown_keys() -> None:
    """The old argument was typed ``Any`` and never filtered, so unknown keys still reach the API.

    Dropping them here would silently change what the server receives for a caller who relied on
    a field the spec had not caught up with.
    """
    with respx.mock:
        route = _route()
        _sync_client().manage.v1.projects.keys.create(
            project_id=PROJECT, request={"comment": "a comment", "scopes": ["member"], "not_in_the_spec": True}
        )
        assert _sent_body(route) == {"comment": "a comment", "scopes": ["member"], "not_in_the_spec": True}


def test_legacy_request_mapping_does_not_require_any_field() -> None:
    """The old call had no required fields; the server decided what a valid body was."""
    with respx.mock:
        route = _route()
        _sync_client().manage.v1.projects.keys.create(project_id=PROJECT, request={})
        assert _sent_body(route) == {}


def test_keyword_arguments_override_the_legacy_mapping() -> None:
    with respx.mock:
        route = _route()
        _sync_client().manage.v1.projects.keys.create(
            project_id=PROJECT,
            request={"comment": "from the mapping", "scopes": ["member"]},
            comment="from the keyword argument",
        )
        assert _sent_body(route) == {"comment": "from the keyword argument", "scopes": ["member"]}


def test_optional_fields_round_trip_through_the_legacy_mapping() -> None:
    with respx.mock:
        route = _route()
        _sync_client().manage.v1.projects.keys.create(
            project_id=PROJECT,
            request={
                "comment": "a comment",
                "scopes": ["member"],
                "tags": ["tag-1"],
                "time_to_live_in_seconds": 60,
            },
        )
        assert _sent_body(route) == {
            "comment": "a comment",
            "scopes": ["member"],
            "tags": ["tag-1"],
            "time_to_live_in_seconds": 60,
        }


@pytest.mark.parametrize(
    "kwargs,missing",
    [({}, "comment"), ({"comment": "a comment"}, "scopes")],
)
def test_neither_call_shape_supplied_raises_type_error(kwargs: typing.Dict[str, typing.Any], missing: str) -> None:
    """Widening ``comment`` and ``scopes`` to optional must not let a caller omit them silently."""
    with respx.mock:
        _route()
        with pytest.raises(TypeError, match=missing):
            _sync_client().manage.v1.projects.keys.create(project_id=PROJECT, **kwargs)


def test_non_mapping_request_raises_type_error() -> None:
    with respx.mock:
        _route()
        with pytest.raises(TypeError, match="must be a mapping"):
            _sync_client().manage.v1.projects.keys.create(
                project_id=PROJECT, request=typing.cast(typing.Any, "a comment")
            )


def test_raw_response_surface_accepts_the_legacy_mapping() -> None:
    with respx.mock:
        route = _route()
        response = _sync_client().manage.v1.projects.keys.with_raw_response.create(
            project_id=PROJECT, request={"comment": "a comment", "scopes": ["member"]}
        )
        assert response.data.api_key_id == _RESPONSE["api_key_id"]
        assert _sent_body(route) == {"comment": "a comment", "scopes": ["member"]}


@pytest.mark.asyncio
async def test_async_client_accepts_the_legacy_mapping() -> None:
    with respx.mock:
        route = _route()
        await _async_client().manage.v1.projects.keys.create(
            project_id=PROJECT, request={"comment": "a comment", "scopes": ["member"]}
        )
        assert _sent_body(route) == {"comment": "a comment", "scopes": ["member"]}


@pytest.mark.asyncio
async def test_async_raw_response_surface_accepts_the_legacy_mapping() -> None:
    with respx.mock:
        route = _route()
        response = await _async_client().manage.v1.projects.keys.with_raw_response.create(
            project_id=PROJECT, request={"comment": "a comment", "scopes": ["member"]}
        )
        assert response.data.api_key_id == _RESPONSE["api_key_id"]
        assert _sent_body(route) == {"comment": "a comment", "scopes": ["member"]}
