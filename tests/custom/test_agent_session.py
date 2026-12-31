import io
import json
import wave
import zipfile
from unittest.mock import MagicMock, Mock

import pytest

from deepgram.agent.v1.socket_client import AsyncV1SocketClient, V1SocketClient
from deepgram.agent_session import AgentSessionPlayer, AgentSessionRecorder
from deepgram.core.events import EventType

USER = b"\x01\x00\x03\x00"
AGENT = b"\x02\x00"
SETTINGS = {
    "type": "Settings",
    "audio": {
        "input": {"encoding": "linear16", "sample_rate": 16000},
        "output": {"encoding": "linear16", "sample_rate": 24000, "container": "none"},
    },
    "agent": {"think": {"endpoint": {"url": "secret", "headers": {"Authorization": "secret"}}}},
}
TEXT = {"type": "ConversationText", "role": "user", "content": "hello"}


def check_wav(raw, rate, frames):
    with wave.open(io.BytesIO(raw)) as audio:
        assert (audio.getframerate(), audio.getsampwidth(), audio.getnchannels()) == (rate, 2, 1)
        assert audio.readframes(audio.getnframes()) == frames


def test_round_trip(tmp_path):
    path = tmp_path / "call.dgrecording"
    socket = MagicMock()
    socket.recv.return_value = json.dumps(TEXT)
    call = {
        "type": "FunctionCallRequest",
        "functions": [{"name": "lookup", "id": "1", "arguments": "{}", "client_side": True}],
    }
    socket.__iter__.return_value = iter([json.dumps(call), AGENT])
    agent = V1SocketClient(websocket=socket)
    with AgentSessionRecorder(path).record(agent):
        agent.send_raw(SETTINGS)
        agent.send_media(USER[:1])
        agent.send_media(USER[1:])
        assert agent.recv().content == "hello"
        assert list(agent)[-1] == AGENT
        agent.send_raw({"type": "FunctionCallResponse", "id": "1", "name": "lookup", "content": "done"})
    assert agent._websocket is socket
    assert json.loads(socket.send.call_args_list[0].args[0]) == SETTINGS
    with zipfile.ZipFile(path) as archive:
        assert b"secret" not in archive.read("manifest.json")
    player = AgentSessionPlayer(path)
    events = list(player.events())
    assert [e.type for e in events] == [
        "Settings",
        "Audio",
        "Audio",
        "ConversationText",
        "FunctionCallRequest",
        "Audio",
        "FunctionCallResponse",
    ]
    assert [e.direction for e in events] == ["user"] * 3 + ["agent"] * 3 + ["user"]
    assert events[3].data == TEXT and events[4].data == call and events[5].data == AGENT
    assert [e.timestamp for e in events] == sorted(e.timestamp for e in events)
    player.export_user_audio(tmp_path / "u.wav")
    player.export_agent_audio(tmp_path / "a.wav")
    check_wav((tmp_path / "u.wav").read_bytes(), 16000, USER)
    check_wav((tmp_path / "a.wav").read_bytes(), 24000, AGENT)
    client = Mock()
    transcribe = client.listen.v1.media.transcribe_file
    assert player.replay_through_stt(client, options={"model": "nova-3", "language": "en"}) is transcribe.return_value
    args = transcribe.call_args.kwargs
    check_wav(args.pop("request"), 16000, USER)
    assert args == {"model": "nova-3", "language": "en"}


@pytest.mark.asyncio
async def test_async_listeners_and_no_interference(tmp_path):
    from unittest.mock import AsyncMock

    socket = MagicMock()
    socket.send = AsyncMock()
    socket.recv = AsyncMock(return_value=AGENT)
    socket.__aiter__.return_value = [json.dumps(TEXT)]
    received = []
    agent = AsyncV1SocketClient(websocket=socket)
    agent.on(EventType.MESSAGE, received.append)
    path = tmp_path / "async"
    with AgentSessionRecorder(path).record(agent):
        await agent.send_media(USER)
        assert await agent.recv() == AGENT
        await agent.start_listening()
    assert received[0].content == "hello"
    assert [e.data for e in AgentSessionPlayer(path).events()] == [USER, AGENT, TEXT]
    assert agent._websocket is socket


def test_interrupted_connection_keeps_previous_frames(tmp_path):
    path = tmp_path / "partial"
    socket = MagicMock()
    socket.send.side_effect = [None, ConnectionError("closed")]
    agent = V1SocketClient(websocket=socket)
    with pytest.raises(ConnectionError, match="closed"):
        with AgentSessionRecorder(path).record(agent):
            agent.send_media(USER)
            agent.send_media(AGENT)
    assert agent._websocket is socket
    assert [e.data for e in AgentSessionPlayer(path).events()] == [USER]


def test_listener_paces_against_start_without_drift(tmp_path, monkeypatch):
    import deepgram.agent_session as module

    clock = Mock()
    clock.monotonic.side_effect = [10, 10.5, 11, 11.25, 20, 20, 20.75, 21.5]
    monkeypatch.setattr(module, "time", clock)
    socket = MagicMock()
    socket.__iter__.return_value = iter([json.dumps(TEXT), AGENT])
    agent = V1SocketClient(websocket=socket)
    path = tmp_path / "timer"
    with AgentSessionRecorder(path).record(agent):
        with pytest.raises(ValueError, match="already"):
            with AgentSessionRecorder(tmp_path / "nested").record(agent):
                pytest.fail("nested recording")
        agent.send_keep_alive()
        agent.start_listening()
    with pytest.raises(FileExistsError):
        with AgentSessionRecorder(path).record(agent):
            pytest.fail("overwrote recording")
    assert [e.timestamp for e in AgentSessionPlayer(path).events(realtime=True)] == [0.5, 1.0, 1.25]
    assert [args[0][0] for args in clock.sleep.call_args_list] == [0.5, 0.25]


@pytest.mark.parametrize(
    "fmt,data",
    [
        ({"encoding": "mp3", "sample_rate": 16000}, USER),
        ({"encoding": "linear16", "sample_rate": 8000}, b"\x00"),
        ({"encoding": "linear16", "sample_rate": 0}, USER),
    ],
)
def test_replay_rejects_unsupported_audio_without_upload(tmp_path, fmt, data):
    path = tmp_path / "unsupported"
    agent = V1SocketClient(websocket=MagicMock())
    with AgentSessionRecorder(path).record(agent):
        agent.send_raw({"type": "Settings", "audio": {"input": fmt}})
        agent.send_media(data)
    client = Mock()
    player = AgentSessionPlayer(path)
    with pytest.raises(ValueError, match="linear16"):
        player.replay_through_stt(client)
    client.listen.v1.media.transcribe_file.assert_not_called()
    with pytest.raises(ValueError, match="No agent audio"):
        player.export_agent_audio(tmp_path / "out.wav")
    assert not (tmp_path / "out.wav").exists()


def test_invalid_frames_do_not_break_listener_or_get_copied(tmp_path):
    socket = MagicMock()
    socket.__iter__.return_value = iter(["not JSON", json.dumps(TEXT)])
    agent = V1SocketClient(websocket=socket)
    path = tmp_path / "partial"
    with AgentSessionRecorder(path).record(agent):
        assert list(agent)[0].content == "hello"
    assert [e.data for e in AgentSessionPlayer(path).events()] == [TEXT]


@pytest.mark.parametrize(
    "item",
    [{"timestamp": -1}, {"direction": "other"}, {"size": -1}, {"size": 2}, {"data": []}, {"size": 0, "data": {}}],
)
def test_malformed_recordings_are_rejected(tmp_path, item):
    path = tmp_path / "bad"
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("audio.bin", b"")
        archive.writestr(
            "manifest.json", json.dumps({"version": 1, "events": [{"timestamp": 0, "direction": "user", **item}]})
        )
    with pytest.raises(ValueError):
        list(AgentSessionPlayer(path).events())


def test_default_input_and_provider_credentials(tmp_path):
    agent = V1SocketClient(websocket=MagicMock())
    path = tmp_path / "captured"
    settings = {
        "type": "Settings",
        "audio": {},
        "agent": {"speak": [{"provider": {"credentials": {"secret_access_key": "not retained"}}}]},
    }
    with AgentSessionRecorder(path).record(agent):
        agent.send_raw(settings)
        agent.send_media(USER)
    player = AgentSessionPlayer(path)
    assert "not retained" not in str(next(player.events()).data)
    player.export_user_audio(tmp_path / "mono.wav")
    check_wav((tmp_path / "mono.wav").read_bytes(), 24000, USER)
    with pytest.raises(FileExistsError):
        player.export_user_audio(path)


def test_invalid_format_version_and_trailing_bytes(tmp_path):
    for version, message in [(2, "Unsupported"), (1, "Unreferenced")]:
        path = tmp_path / str(version)
        with zipfile.ZipFile(path, "w") as archive:
            archive.writestr("audio.bin", USER)
            archive.writestr("manifest.json", json.dumps({"version": version, "events": []}))
        with pytest.raises(ValueError, match=message):
            list(AgentSessionPlayer(path).events())


def test_sdk_connection_and_new_transcription_use_only_user_wav(tmp_path, monkeypatch):
    import httpx

    from deepgram import DeepgramClient

    def accept(request):
        assert request.url.path.endswith("/v1/listen")
        assert request.url.params["model"] == "nova-3"
        check_wav(request.content, 16000, USER)
        return httpx.Response(200, json={"request_id": "offline"})

    socket = MagicMock()
    socket.__enter__.return_value = socket
    socket.recv.return_value = AGENT
    monkeypatch.setattr("deepgram.agent.v1.client.websockets_sync_client.connect", Mock(return_value=socket))
    path = tmp_path / "fake-call"
    with httpx.Client(transport=httpx.MockTransport(accept)) as http:
        client = DeepgramClient(api_key="fake_handshake_only", httpx_client=http)
        with client.agent.v1.connect() as agent:
            with AgentSessionRecorder(path).record(agent):
                agent.send_raw(SETTINGS)
                agent.send_media(USER)
                assert agent.recv() == AGENT
        result = AgentSessionPlayer(path).replay_through_stt(client, options={"model": "nova-3"})
        assert result.request_id == "offline"
    assert b"fake_handshake_only" not in path.read_bytes()
