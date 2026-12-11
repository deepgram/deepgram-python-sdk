"""Regression coverage for read-only dictionary access on typed responses.

Listen V2 responses were raw dictionaries through SDK 7.6 because the response
union contained ``typing.Any``. SDK 7.7 fixed deserialization to return typed
models, which broke callers using the observed dictionary interface. Listen V2
response models now support both attribute and subscript access during that
transition.
"""

import json
import typing

import pytest

from deepgram.core.pydantic_utilities import IS_PYDANTIC_V2
from deepgram.listen.v2.socket_client import AsyncV2SocketClient, V2SocketClient
from deepgram.listen.v2.types.listen_v2configure_failure import ListenV2ConfigureFailure
from deepgram.listen.v2.types.listen_v2configure_success import ListenV2ConfigureSuccess
from deepgram.listen.v2.types.listen_v2configure_success_thresholds import ListenV2ConfigureSuccessThresholds
from deepgram.listen.v2.types.listen_v2connected import ListenV2Connected
from deepgram.listen.v2.types.listen_v2connected_model_info_item import ListenV2ConnectedModelInfoItem
from deepgram.listen.v2.types.listen_v2fatal_error import ListenV2FatalError
from deepgram.listen.v2.types.listen_v2turn_info import ListenV2TurnInfo
from deepgram.listen.v2.types.listen_v2warning import ListenV2Warning
from deepgram.types.get_model_v1response_metadata import GetModelV1ResponseMetadata

TURN_INFO = {
    "type": "TurnInfo",
    "request_id": "request-id",
    "sequence_id": 1,
    "event": "EndOfTurn",
    "turn_index": 0,
    "audio_window_start": 0.0,
    "audio_window_end": 1.0,
    "transcript": "hello",
    "words": [{"word": "hello", "confidence": 0.96}],
    "end_of_turn_confidence": 0.9,
    "future_field": "preserved",
}


class _FakeWebSocket:
    def recv(self) -> str:
        return json.dumps(TURN_INFO)


class _FakeAsyncWebSocket:
    async def recv(self) -> str:
        return json.dumps(TURN_INFO)


CONFIGURE_SUCCESS = {
    "type": "ConfigureSuccess",
    "request_id": "request-id",
    "thresholds": {},
    "keyterms": [],
    "redact_usage": True,
    "sequence_id": 5,
}


class _ConfigureSuccessWebSocket:
    def recv(self) -> str:
        return json.dumps(CONFIGURE_SUCCESS)


class _AsyncConfigureSuccessWebSocket:
    async def recv(self) -> str:
        return json.dumps(CONFIGURE_SUCCESS)


def _assert_attribute_and_subscript_access(message: object) -> None:
    assert isinstance(message, ListenV2TurnInfo)

    assert message.transcript == "hello"
    assert message.words[0].confidence == 0.96

    assert message["transcript"] == "hello"
    assert message.words[0]["confidence"] == 0.96
    assert message["words"][0]["confidence"] == 0.96
    assert message["future_field"] == "preserved"
    with pytest.raises(KeyError):
        message["languages"]


def test_sync_listen_v2_response_supports_both_access_styles() -> None:
    message = V2SocketClient(websocket=typing.cast(typing.Any, _FakeWebSocket())).recv()
    _assert_attribute_and_subscript_access(message)


async def test_async_listen_v2_response_supports_both_access_styles() -> None:
    message = await AsyncV2SocketClient(websocket=typing.cast(typing.Any, _FakeAsyncWebSocket())).recv()
    _assert_attribute_and_subscript_access(message)


def test_sync_configure_success_parses_redact_usage() -> None:
    message = V2SocketClient(websocket=typing.cast(typing.Any, _ConfigureSuccessWebSocket())).recv()
    assert isinstance(message, ListenV2ConfigureSuccess)
    assert message.redact_usage is True
    assert message["redact_usage"] is True


async def test_async_configure_success_parses_redact_usage() -> None:
    message = await AsyncV2SocketClient(websocket=typing.cast(typing.Any, _AsyncConfigureSuccessWebSocket())).recv()
    assert isinstance(message, ListenV2ConfigureSuccess)
    assert message.redact_usage is True
    assert message["redact_usage"] is True


def test_all_listen_v2_response_models_support_subscript_access() -> None:
    configure_success = ListenV2ConfigureSuccess(
        type="ConfigureSuccess",
        request_id="request-id",
        thresholds=ListenV2ConfigureSuccessThresholds(eot_threshold=0.7),
        keyterms=[],
        sequence_id=2,
    )
    responses: typing.List[typing.Any] = [
        ListenV2Connected(type="Connected", request_id="request-id", sequence_id=0),
        ListenV2ConfigureFailure(type="ConfigureFailure", request_id="request-id", sequence_id=1),
        ListenV2Warning(type="Warning", request_id="request-id", sequence_id=2, code="NOTICE", description="warning"),
        configure_success,
        ListenV2FatalError(type="Error", sequence_id=3, code="ERROR", description="failure"),
    ]

    for response in responses:
        assert response["type"] == response.type
    assert configure_success.thresholds["eot_threshold"] == 0.7


def test_listen_v2_generated_warning_and_configure_fields_remain_typed_and_subscriptable() -> None:
    warning = ListenV2Warning(type="Warning", request_id="request-id", sequence_id=3, code="NOTICE", description="warning")
    failure = ListenV2ConfigureFailure(
        type="ConfigureFailure",
        request_id="request-id",
        sequence_id=4,
        code="INVALID_CONFIGURATION",
        description="invalid setting",
    )
    success = ListenV2ConfigureSuccess(
        type="ConfigureSuccess",
        request_id="request-id",
        thresholds=ListenV2ConfigureSuccessThresholds(eot_threshold=0.7),
        keyterms=[],
        numerals=True,
        redact_usage=True,
        sequence_id=5,
    )

    assert warning["code"] == "NOTICE"
    assert failure["description"] == "invalid setting"
    assert success["numerals"] is True
    assert success["redact_usage"] is True


def test_unrelated_models_do_not_gain_subscript_access() -> None:
    metadata = GetModelV1ResponseMetadata(uuid="model-id")

    assert metadata.uuid_ == "model-id"
    with pytest.raises(TypeError, match="not subscriptable"):
        metadata["uuid"]  # type: ignore[index]


# Captured from staging (flux-general-en-v1.5) on 2026-12-11. The server sent
# ``model_info`` before the spec typed it, so on 7.23.0 it survived as raw dicts
# through ``extra="allow"`` and ``msg["model_info"][0]["name"]`` worked. Typing the
# field must not break that read.
CONNECTED_WITH_MODEL_INFO = {
    "type": "Connected",
    "request_id": "01a264d6-eae5-7031-bc69-665d7c5b10c2",
    "model_info": [{"uuid": "2d1ec400-5b2c-427b-a6aa-4ac988c5fc3e", "name": "flux-general-en-v1.5"}],
    "sequence_id": 0,
}


class _ConnectedWebSocket:
    def recv(self) -> str:
        return json.dumps(CONNECTED_WITH_MODEL_INFO)


class _AsyncConnectedWebSocket:
    async def recv(self) -> str:
        return json.dumps(CONNECTED_WITH_MODEL_INFO)


def _assert_model_info_access(message: object) -> None:
    assert isinstance(message, ListenV2Connected)
    assert message.model_info is not None
    item = message.model_info[0]
    assert isinstance(item, ListenV2ConnectedModelInfoItem)

    assert item.name == "flux-general-en-v1.5"
    assert item.uuid_ == "2d1ec400-5b2c-427b-a6aa-4ac988c5fc3e"

    assert message["model_info"][0]["name"] == "flux-general-en-v1.5"
    assert message["model_info"][0]["uuid"] == "2d1ec400-5b2c-427b-a6aa-4ac988c5fc3e"
    assert item["name"] == "flux-general-en-v1.5"
    with pytest.raises(KeyError):
        item["uuid_"]

    # Dict-style reads beyond subscripting, which worked on the raw dicts in 7.23.0.
    assert item.get("uuid") == "2d1ec400-5b2c-427b-a6aa-4ac988c5fc3e"
    assert item.get("missing") is None
    assert item.get("missing", "fallback") == "fallback"
    assert "name" in item
    assert "uuid" in item
    assert "uuid_" not in item
    assert message.get("model_info") is message.model_info
    assert "model_info" in message


@pytest.mark.skipif(not IS_PYDANTIC_V2, reason="v1 resolves the uuid_ attribute name as a key")
def test_sync_connected_model_info_supports_both_access_styles() -> None:
    message = V2SocketClient(websocket=typing.cast(typing.Any, _ConnectedWebSocket())).recv()
    _assert_model_info_access(message)


@pytest.mark.skipif(not IS_PYDANTIC_V2, reason="v1 resolves the uuid_ attribute name as a key")
async def test_async_connected_model_info_supports_both_access_styles() -> None:
    message = await AsyncV2SocketClient(websocket=typing.cast(typing.Any, _AsyncConnectedWebSocket())).recv()
    _assert_model_info_access(message)


def test_get_and_contains_follow_subscript_semantics() -> None:
    message = ListenV2Connected(type="Connected", request_id="request-id", sequence_id=0)

    assert message.get("request_id") == "request-id"
    assert "request_id" in message
    # Unset optional fields raise KeyError on subscript, so they are absent here too.
    assert "model_info" not in message
    assert message.get("model_info", "absent") == "absent"
    assert 0 not in message  # type: ignore[operator]
