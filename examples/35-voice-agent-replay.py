"""Inspect a local Agent V1 recording without connecting to Deepgram.

    python examples/35-voice-agent-replay.py call.dgrecording --realtime
    python examples/35-voice-agent-replay.py call.dgrecording --export

To capture one, wrap the conversation in example 30 before sending Settings:

    with client.agent.v1.connect() as agent:
        with AgentSessionRecorder("call.dgrecording").record(agent):
            agent.send_settings(settings)
            # Start listening and send microphone frames as in your application.
            # Stop and join any listener before leaving the recording block.

The same regular `with` works inside an async connection. For a fresh
transcription you can explicitly send the user WAV to Deepgram using
player.replay_through_stt(client, options={"model": "nova-3", "language": "en"}).
That operation may incur charges. This example never uploads a recording.
"""

import argparse
from pathlib import Path

from deepgram.agent_session import AgentSessionPlayer


def main() -> None:
    parser = argparse.ArgumentParser(description="List events without printing transcripts or tool arguments.")
    parser.add_argument("recording", type=Path)
    parser.add_argument("--realtime", action="store_true", help="Wait between events as in the original call")
    parser.add_argument("--export", action="store_true", help="Save both raw linear16 tracks as WAV files")
    args = parser.parse_args()

    player = AgentSessionPlayer(args.recording)
    for event in player.events(realtime=args.realtime):
        print(f"{event.timestamp:8.3f}s {event.direction:5s} {event.type!r}")
    if args.export:
        player.export_user_audio(args.recording.with_suffix(".user.wav"))
        player.export_agent_audio(args.recording.with_suffix(".agent.wav"))


if __name__ == "__main__":
    main()
