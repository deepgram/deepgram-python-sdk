"""Regression coverage for generated WebSocket unknown-message fallbacks."""

import json
import logging

import pytest

from deepgram.agent.v1.socket_client import AsyncV1SocketClient as AsyncAgentV1SocketClient
from deepgram.agent.v1.socket_client import V1SocketClient as AgentV1SocketClient
from deepgram.core.events import EventType
from deepgram.listen.v1.socket_client import AsyncV1SocketClient as AsyncListenV1SocketClient
from deepgram.listen.v1.socket_client import V1SocketClient as ListenV1SocketClient
from deepgram.listen.v2.socket_client import AsyncV2SocketClient
from deepgram.listen.v2.socket_client import V2SocketClient as ListenV2SocketClient
from deepgram.speak.v1.socket_client import AsyncV1SocketClient as AsyncSpeakV1SocketClient
from deepgram.speak.v1.socket_client import V1SocketClient as SpeakV1SocketClient
from deepgram.speak.v2.socket_client import AsyncV2SocketClient as AsyncSpeakV2SocketClient
from deepgram.speak.v2.socket_client import V2SocketClient as SpeakV2SocketClient

_UNKNOWN_MESSAGE = {"type": "BrandNewServerEvent", "brand_new_field": 123}


class _FakeWebSocket:
    def __init__(self, message=_UNKNOWN_MESSAGE):
        self._message = json.dumps(message) if isinstance(message, dict) else message

    def recv(self):
        return self._message

    def __iter__(self):
        return iter([self._message])


class _FakeAsyncWebSocket:
    def __init__(self, message):
        self._message = message

    async def recv(self):
        return self._message

    def __aiter__(self):
        async def _messages():
            yield self._message

        return _messages()


@pytest.mark.parametrize(
    "socket_client",
    [
        AgentV1SocketClient,
        ListenV1SocketClient,
        ListenV2SocketClient,
        pytest.param(
            SpeakV1SocketClient,
            marks=pytest.mark.xfail(
                strict=True,
                reason="Fern incorrectly coerces unknown Speak V1 frames into SpeakV1Flushed; see fern-api/fern#18824.",
            ),
        ),
        SpeakV2SocketClient,
    ],
)
def test_recv_returns_unknown_server_message_as_dict(socket_client):
    message = socket_client(websocket=_FakeWebSocket()).recv()

    assert isinstance(message, dict)
    assert message == _UNKNOWN_MESSAGE


@pytest.mark.parametrize("socket_client", [ListenV1SocketClient, ListenV2SocketClient])
def test_listen_iteration_returns_binary_frames(socket_client):
    audio = b"audio-frame"

    assert list(socket_client(websocket=_FakeWebSocket(audio))) == [audio]


@pytest.mark.parametrize("socket_client", [AsyncListenV1SocketClient, AsyncV2SocketClient])
async def test_async_listen_iteration_returns_binary_frames(socket_client):
    audio = b"audio-frame"

    assert [message async for message in socket_client(websocket=_FakeAsyncWebSocket(audio))] == [audio]


_SYNC_SOCKET_CLIENTS = [
    AgentV1SocketClient,
    ListenV1SocketClient,
    ListenV2SocketClient,
    SpeakV1SocketClient,
    SpeakV2SocketClient,
]
_ASYNC_SOCKET_CLIENTS = [
    AsyncAgentV1SocketClient,
    AsyncListenV1SocketClient,
    AsyncV2SocketClient,
    AsyncSpeakV1SocketClient,
    AsyncSpeakV2SocketClient,
]


def _client_id(socket_client):
    # e.g. "listen.v1" for deepgram.listen.v1.socket_client
    return ".".join(socket_client.__module__.split(".")[1:3])


# A text frame that is not JSON, between two frames that are.
_FRAMES_WITH_NON_JSON = [json.dumps(_UNKNOWN_MESSAGE), "<<not json>>", json.dumps(_UNKNOWN_MESSAGE)]


class _FakeStreamWebSocket:
    """Yields ``frames`` in order, then raises ``error`` if one is given."""

    def __init__(self, frames, error=None):
        self._frames = frames
        self._error = error

    def __iter__(self):
        yield from self._frames
        if self._error is not None:
            raise self._error


class _FakeAsyncStreamWebSocket(_FakeStreamWebSocket):
    def __aiter__(self):
        async def _frames():
            for frame in self._frames:
                yield frame
            if self._error is not None:
                raise self._error

        return _frames()


def _record_events(client):
    events = []
    client.on(EventType.MESSAGE, lambda _message: events.append("message"))
    client.on(EventType.ERROR, lambda exc: events.append(("error", type(exc).__name__)))
    client.on(EventType.CLOSE, lambda _data: events.append("close"))
    return events


@pytest.mark.parametrize("socket_client", _SYNC_SOCKET_CLIENTS, ids=_client_id)
def test_start_listening_skips_non_json_text_frame(socket_client, caplog):
    client = socket_client(websocket=_FakeStreamWebSocket(_FRAMES_WITH_NON_JSON))
    events = _record_events(client)

    with caplog.at_level(logging.WARNING):
        client.start_listening()

    assert events == ["message", "message", "close"]
    assert "Skipping unknown WebSocket message" in caplog.text


@pytest.mark.parametrize("socket_client", _ASYNC_SOCKET_CLIENTS, ids=_client_id)
async def test_async_start_listening_skips_non_json_text_frame(socket_client, caplog):
    client = socket_client(websocket=_FakeAsyncStreamWebSocket(_FRAMES_WITH_NON_JSON))
    events = _record_events(client)

    with caplog.at_level(logging.WARNING):
        await client.start_listening()

    assert events == ["message", "message", "close"]
    assert "Skipping unknown WebSocket message" in caplog.text


@pytest.mark.parametrize("socket_client", _SYNC_SOCKET_CLIENTS, ids=_client_id)
def test_start_listening_still_reports_connection_errors(socket_client):
    websocket = _FakeStreamWebSocket([json.dumps(_UNKNOWN_MESSAGE)], error=ConnectionError("dropped"))
    client = socket_client(websocket=websocket)
    events = _record_events(client)

    client.start_listening()

    assert events == ["message", ("error", "ConnectionError"), "close"]


@pytest.mark.parametrize("socket_client", _ASYNC_SOCKET_CLIENTS, ids=_client_id)
async def test_async_start_listening_still_reports_connection_errors(socket_client):
    websocket = _FakeAsyncStreamWebSocket([json.dumps(_UNKNOWN_MESSAGE)], error=ConnectionError("dropped"))
    client = socket_client(websocket=websocket)
    events = _record_events(client)

    await client.start_listening()

    assert events == ["message", ("error", "ConnectionError"), "close"]
