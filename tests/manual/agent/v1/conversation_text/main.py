"""Live check: the Agent API sends `conversational_behavior` on every ConversationText.

Guards the frozen compat patch in agent_v1conversation_text.py (the field became wire-required
in the 2026-10 schema; the SDK defaults it to "default" only for older/self-hosted servers).
Needs DEEPGRAM_API_KEY. Run: python tests/manual/agent/v1/conversation_text/main.py
"""

import json
import os
import sys
import threading

from dotenv import load_dotenv

load_dotenv()

from deepgram import DeepgramClient
from deepgram.agent.v1.types import (
    AgentV1ConversationText,
    AgentV1InjectUserMessage,
    AgentV1Settings,
    AgentV1SettingsAudio,
    AgentV1SettingsAudioInput,
)
from deepgram.core.events import EventType

if not os.getenv("DEEPGRAM_API_KEY"):
    sys.exit("DEEPGRAM_API_KEY is not set")

client = DeepgramClient()
seen: list = []
applied = threading.Event()
done = threading.Event()


def on_message(msg) -> None:
    if isinstance(msg, AgentV1ConversationText):
        seen.append(msg)
        if {"user", "assistant"} <= {m.role for m in seen}:
            done.set()
    elif getattr(msg, "type", None) == "SettingsApplied":
        applied.set()


settings = AgentV1Settings(
    audio=AgentV1SettingsAudio(input=AgentV1SettingsAudioInput(encoding="linear16", sample_rate=16000)),
    agent={
        "language": "en",
        "listen": {"provider": {"version": "v1", "type": "deepgram", "model": "nova-3"}},
        "think": {"provider": {"type": "open_ai", "model": "gpt-4o-mini"}, "prompt": "Be brief."},
        "speak": {"provider": {"type": "deepgram", "model": "aura-2-thalia-en"}},
        "greeting": "Hello there.",
    },
)

with client.agent.v1.connect() as conn:
    conn.on(EventType.MESSAGE, on_message)
    conn.send_settings(settings)
    threading.Thread(target=conn.start_listening, daemon=True).start()
    assert applied.wait(15), "SettingsApplied not received"
    conn.send_inject_user_message(AgentV1InjectUserMessage(type="InjectUserMessage", content="Say hi in one word."))
    assert done.wait(30), f"expected user+assistant ConversationText, got {[m.role for m in seen]}"

for m in seen:
    d = json.loads(m.json())
    assert "conversational_behavior" in d, f"missing conversational_behavior: {d}"
    assert m.conversational_behavior in {"default", "backchannel", "presence_check", "filler"}, (
        m.conversational_behavior
    )
print(f"OK: {len(seen)} ConversationText messages, all carry conversational_behavior")
