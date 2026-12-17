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
    warning = ListenV2Warning(
        type="Warning", request_id="request-id", sequence_id=3, code="NOTICE", description="warning"
    )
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
# ``model_info`` before the spec typed it, so 7.23.0 exposed it as raw dicts through
# ``extra="allow"``. The items must stay plain dicts so no 7.23.0 read changes.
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


def _assert_model_info_is_unchanged_from_7_23(message: object) -> None:
    assert isinstance(message, ListenV2Connected)
    expected = CONNECTED_WITH_MODEL_INFO["model_info"]

    assert message.model_info == expected
    assert message["model_info"] == expected
    item = message.model_info[0]  # type: ignore[index]
    assert type(item) is dict
    # Fails if a regen re-types model_info to the generated item class.
    assert not isinstance(item, ListenV2ConnectedModelInfoItem)
    assert item["name"] == "flux-general-en-v1.5"
    assert item.get("uuid") == "2d1ec400-5b2c-427b-a6aa-4ac988c5fc3e"
    assert "name" in item
    assert list(item.keys()) == ["uuid", "name"]
    assert len(item) == 2
    assert json.loads(json.dumps(message.model_info)) == expected
    dumped = message.dict()
    assert dumped["model_info"] == expected


def test_sync_connected_model_info_stays_plain_dicts() -> None:
    message = V2SocketClient(websocket=typing.cast(typing.Any, _ConnectedWebSocket())).recv()
    _assert_model_info_is_unchanged_from_7_23(message)


async def test_async_connected_model_info_stays_plain_dicts() -> None:
    message = await AsyncV2SocketClient(websocket=typing.cast(typing.Any, _AsyncConnectedWebSocket())).recv()
    _assert_model_info_is_unchanged_from_7_23(message)


# An item key beyond uuid/name must survive untouched: that is the property the
# plain-dict patch on listen_v2connected.py exists to protect.
CONNECTED_WITH_EXTRA_ITEM_KEY = {
    **CONNECTED_WITH_MODEL_INFO,
    "model_info": [{"uuid": "2d1ec400-5b2c-427b-a6aa-4ac988c5fc3e", "name": "flux-general-en-v1.5", "arch": "flux"}],
}


class _ConnectedExtraKeyWebSocket:
    def recv(self) -> str:
        return json.dumps(CONNECTED_WITH_EXTRA_ITEM_KEY)


def test_connected_model_info_keeps_extra_item_keys() -> None:
    message = V2SocketClient(websocket=typing.cast(typing.Any, _ConnectedExtraKeyWebSocket())).recv()
    assert isinstance(message, ListenV2Connected)
    item = message.model_info[0]  # type: ignore[index]
    assert type(item) is dict
    assert not isinstance(item, ListenV2ConnectedModelInfoItem)
    assert item == CONNECTED_WITH_EXTRA_ITEM_KEY["model_info"][0]
    assert item["arch"] == "flux"
    assert list(item.keys()) == ["uuid", "name", "arch"]
    assert json.loads(json.dumps(message.model_info)) == CONNECTED_WITH_EXTRA_ITEM_KEY["model_info"]


def test_connected_model_info_stays_optional() -> None:
    """Guard: fails if a regen makes ``model_info`` required.

    The spec marks the field optional and the server omits it when empty. Engineering
    has said it becomes required after the Impeller rollout; when the spec flips, keep
    the field optional here (callers construct ``ListenV2Connected`` without it) and
    make it required in the next major.
    """
    if IS_PYDANTIC_V2:
        field = ListenV2Connected.model_fields["model_info"]  # type: ignore[attr-defined]
        assert not field.is_required()
    else:
        assert not ListenV2Connected.__fields__["model_info"].required  # type: ignore[attr-defined]

    connected = ListenV2Connected(type="Connected", request_id="01a264d6-eae5-7031-bc69-665d7c5b10c2", sequence_id=0)
    assert connected.model_info is None


MIXED_LANGUAGE_TURN_INFO = {
    "type": "TurnInfo",
    "request_id": "request-id",
    "sequence_id": 3,
    "event": "EndOfTurn",
    "turn_index": 0,
    "audio_window_start": 0.0,
    "audio_window_end": 1.2,
    "transcript": "No recuerdo mi password.",
    "words": [
        {"word": "No", "confidence": 0.98, "start": 0.0, "end": 0.2, "language": "es"},
        {"word": "recuerdo", "confidence": 0.97, "start": 0.2, "end": 0.6, "language": "es"},
        {"word": "mi", "confidence": 0.96, "start": 0.6, "end": 0.7, "language": "es"},
        {"word": "password.", "confidence": 0.95, "start": 0.7, "end": 1.1, "language": "en"},
    ],
    "end_of_turn_confidence": 0.9,
    "languages": ["es", "en"],
}


class _MixedLanguageWebSocket:
    def recv(self) -> str:
        return json.dumps(MIXED_LANGUAGE_TURN_INFO)


class _AsyncMixedLanguageWebSocket:
    async def recv(self) -> str:
        return json.dumps(MIXED_LANGUAGE_TURN_INFO)


def _assert_word_languages(message: object) -> None:
    assert isinstance(message, ListenV2TurnInfo)
    assert [w.language for w in message.words] == ["es", "es", "es", "en"]
    assert [w["language"] for w in message["words"]] == ["es", "es", "es", "en"]
    assert message["languages"] == ["es", "en"]


def test_sync_turn_info_word_language_supports_both_access_styles() -> None:
    message = V2SocketClient(websocket=typing.cast(typing.Any, _MixedLanguageWebSocket())).recv()
    _assert_word_languages(message)


async def test_async_turn_info_word_language_supports_both_access_styles() -> None:
    message = await AsyncV2SocketClient(websocket=typing.cast(typing.Any, _AsyncMixedLanguageWebSocket())).recv()
    _assert_word_languages(message)
