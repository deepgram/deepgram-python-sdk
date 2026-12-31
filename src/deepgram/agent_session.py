"""Opt-in recording and offline playback for a single Agent V1 connection.

Recordings contain private audio, transcripts and tool data. Capture only with
consent and keep files private. See examples/35-voice-agent-replay.py.
"""

from __future__ import annotations

import io
import json
import math
import os
import threading
import time
import wave
import zipfile
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any, AsyncIterator, BinaryIO, Callable, Iterator, Mapping

from .agent.v1.socket_client import AsyncV1SocketClient, V1SocketClient

if TYPE_CHECKING:
    from .client import DeepgramClient
    from .listen.v1.media.types.media_transcribe_response import MediaTranscribeResponse


@dataclass(frozen=True)
class AgentSessionEvent:
    """Seconds from recording start, wire direction, event type and JSON or audio bytes."""

    timestamp: float
    direction: str
    type: str
    data: dict[str, Any] | bytes


def _without_credentials(value: Any) -> Any:
    # Provider and function endpoints can carry custom headers and signed URLs.
    if isinstance(value, dict):
        return {
            key: _without_credentials(item)
            for key, item in value.items()
            if key.lower()
            not in {
                "endpoint",
                "headers",
                "authorization",
                "api_key",
                "token",
                "credentials",
                "access_token",
                "password",
                "secret_access_key",
            }
        }
    if isinstance(value, list):
        return [_without_credentials(item) for item in value]
    return value


class _RecordingSocket:
    def __init__(self, socket: Any, capture: Callable[[str, Any], Any]):
        self.socket = socket
        self.capture = capture

    def send(self, message: Any) -> None:
        self.socket.send(message)
        self.capture("user", message)

    def recv(self) -> Any:
        return self.capture("agent", self.socket.recv())

    def __iter__(self) -> Iterator[Any]:
        for message in self.socket:
            yield self.capture("agent", message)


class _AsyncRecordingSocket:
    def __init__(self, socket: Any, capture: Callable[[str, Any], Any]):
        self.socket = socket
        self.capture = capture

    async def send(self, message: Any) -> None:
        await self.socket.send(message)
        self.capture("user", message)

    async def recv(self) -> Any:
        return self.capture("agent", await self.socket.recv())

    async def __aiter__(self) -> AsyncIterator[Any]:
        async for message in self.socket:
            yield self.capture("agent", message)


def _create(path: Path) -> BinaryIO:
    return open(path, "xb", opener=lambda name, flags: os.open(name, flags, 0o600))


@contextmanager
def _capture_frames(path: Path) -> Iterator[Callable[[str, Any], Any]]:
    events: list[dict[str, Any]] = []
    lock = threading.Lock()
    with _create(path) as file, zipfile.ZipFile(file, "w") as archive:
        start = time.monotonic()
        try:
            with archive.open("audio.bin", "w", force_zip64=True) as audio:

                def capture(direction: str, message: Any) -> Any:
                    # The sync listener and the sending thread can run concurrently.
                    with lock:
                        event: dict[str, Any] = {"timestamp": time.monotonic() - start, "direction": direction}
                        if isinstance(message, bytes):
                            event["size"] = audio.write(message)
                        else:
                            try:
                                data = json.loads(message)
                            except ValueError:
                                data = None
                            # Let the socket client handle malformed text as usual.
                            if not isinstance(data, dict):
                                return message
                            event["data"] = _without_credentials(data)
                        events.append(event)
                    return message

                yield capture
        finally:
            # Preserve the part before a disconnect or a listener error.
            archive.writestr("manifest.json", json.dumps({"version": 1, "events": events}))


class AgentSessionRecorder:
    """Attach to one connected agent before sending Settings or starting listeners."""

    def __init__(self, output_path: str | Path):
        self.output_path = Path(output_path)

    @contextmanager
    def record(self, agent: V1SocketClient | AsyncV1SocketClient) -> Iterator[None]:
        """Capture successful sends and received frames until the block exits.

        Use a regular `with` even for an async agent. Finish listening inside
        the block. The caller still owns and closes the connection.
        """
        original = agent._websocket
        if isinstance(original, (_RecordingSocket, _AsyncRecordingSocket)):
            raise ValueError("This session is already being recorded")
        with _capture_frames(self.output_path) as capture:
            # Scope this to the connection. Installing a transport factory
            # would intercept unrelated clients in the same process.
            wrapper: Any = _AsyncRecordingSocket if isinstance(agent, AsyncV1SocketClient) else _RecordingSocket
            agent._websocket = wrapper(original, capture)
            try:
                yield
            finally:
                agent._websocket = original


class AgentSessionPlayer:
    """Read a local recording. Only replay_through_stt makes a network request."""

    def __init__(self, path: str | Path):
        self.path = Path(path)

    def events(self, *, realtime: bool = False) -> Iterator[AgentSessionEvent]:
        """Iterate immediately or pace playback by the original monotonic offsets."""
        with zipfile.ZipFile(self.path) as archive:
            if any(member.compress_type != zipfile.ZIP_STORED for member in archive.infolist()):
                raise ValueError("Expected an uncompressed session recording")
            manifest = json.loads(archive.read("manifest.json"))
            if (
                not isinstance(manifest, dict)
                or manifest.get("version") != 1
                or not isinstance(manifest.get("events"), list)
            ):
                raise ValueError("Unsupported session recording")
            with archive.open("audio.bin") as audio:
                start = time.monotonic()
                previous = 0.0
                for item in manifest["events"]:
                    if not isinstance(item, dict) or ("data" in item) == ("size" in item):
                        raise ValueError("Expected one control frame or one audio frame")
                    stamp, direction = item.get("timestamp"), item.get("direction")
                    if (
                        not isinstance(stamp, (int, float))
                        or isinstance(stamp, bool)
                        or not math.isfinite(stamp)
                        or stamp < previous
                        or direction not in ("user", "agent")
                    ):
                        raise ValueError("Invalid event timing or direction")
                    previous = stamp
                    data = item.get("data")
                    if "size" in item:
                        size = item["size"]
                        if (
                            type(size) is not int
                            or size < 0
                            or size > archive.getinfo("audio.bin").file_size - audio.tell()
                        ):
                            raise ValueError("Invalid audio size")
                        data = audio.read(size)
                        kind = "Audio"
                    elif isinstance(data, dict):
                        kind = str(data.get("type", "Unknown"))
                    else:
                        raise ValueError("Invalid event data")
                    if realtime:
                        delay = start + stamp - time.monotonic()
                        if delay > 0:
                            time.sleep(delay)
                    yield AgentSessionEvent(stamp, direction, kind, data)
                if audio.read(1):
                    raise ValueError("Unreferenced audio in recording")

    def _wav(self, direction: str) -> bytes:
        fmt: dict[str, Any] = {}
        samples = bytearray()
        for event in self.events():
            if event.direction == "user" and event.type == "Settings" and isinstance(event.data, dict):
                audio = event.data.get("audio") or {}
                if not isinstance(audio, dict):
                    raise ValueError("Invalid audio settings")
                if direction == "user":
                    fmt = audio.get("input") or {"encoding": "linear16", "sample_rate": 24000}
                else:
                    fmt = audio.get("output") or {}
                if not isinstance(fmt, dict):
                    raise ValueError("Invalid audio format")
            if event.direction == direction and isinstance(event.data, bytes):
                samples.extend(event.data)
        if not samples:
            raise ValueError(f"No {direction} audio in the recording")
        rate = fmt.get("sample_rate")
        if (
            fmt.get("encoding") != "linear16"
            or fmt.get("container") not in (None, "none")
            or type(rate) is not int
            or not 0 < rate <= 0x7FFFFFFF
            or len(samples) % 2
        ):
            raise ValueError("WAV export requires raw mono linear16 audio and its sample rate")
        buffer = io.BytesIO()
        with wave.open(buffer, "wb") as wav:
            wav.setparams((1, 2, rate, 0, "NONE", "not compressed"))
            wav.writeframes(samples)
        return buffer.getvalue()

    def export_user_audio(self, path: str | Path) -> None:
        """Export the user's raw mono linear16 input as WAV."""
        data = self._wav("user")
        with _create(Path(path)) as output:
            output.write(data)

    def export_agent_audio(self, path: str | Path) -> None:
        """Export the agent's raw mono linear16 output as WAV."""
        data = self._wav("agent")
        with _create(Path(path)) as output:
            output.write(data)

    def replay_through_stt(
        self, client: DeepgramClient, *, options: Mapping[str, Any] | None = None
    ) -> MediaTranscribeResponse:
        """Send just the user WAV to Listen V1 for a fresh, potentially billable transcription."""
        return client.listen.v1.media.transcribe_file(request=self._wav("user"), **(options or {}))
