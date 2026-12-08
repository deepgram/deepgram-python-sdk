"""Live check: GET /v1/agent/settings/think/models parses into the discriminated union.

Guards the 2026-12-08 reshape (provider-named AgentThinkModel* types, NVIDIA/Deepgram providers)
and the legacy AgentThinkModelsV1ResponseModelsItem* aliases. Needs DEEPGRAM_API_KEY.
Run: python tests/manual/agent/v1/think_models/main.py
"""

import os
import sys

from dotenv import load_dotenv

load_dotenv()

from deepgram import DeepgramClient
from deepgram.types.agent_think_models_v1response_models_item import AgentThinkModelsV1ResponseModelsItem  # noqa: F401

if not os.getenv("DEEPGRAM_API_KEY"):
    sys.exit("DEEPGRAM_API_KEY is not set")

resp = DeepgramClient().agent.v1.settings.think.models.list()
assert resp.models, "empty models list"
providers = {}
for m in resp.models:
    assert m.id and m.name, m
    providers.setdefault(m.provider, 0)
    providers[m.provider] += 1
    assert type(m).__name__ == "AgentThinkModelsV1ResponseModelsItem_" + {
        "open_ai": "OpenAi",
        "anthropic": "Anthropic",
        "google": "Google",
        "groq": "Groq",
        "aws_bedrock": "AwsBedrock",
        "nvidia": "Nvidia",
        "deepgram": "Deepgram",
    }.get(m.provider, "?"), f"unexpected variant for provider {m.provider}: {type(m).__name__}"
# Legacy positional names must still match live items (isinstance) and expose .provider.
from deepgram import (
    AgentThinkModelsV1ResponseModelsItemId,
    AgentThinkModelsV1ResponseModelsItemOne,
    AgentThinkModelsV1ResponseModelsItemThree,
    AgentThinkModelsV1ResponseModelsItemTwo,
    AgentThinkModelsV1ResponseModelsItemZero,
)

legacy = {
    "open_ai": AgentThinkModelsV1ResponseModelsItemZero,
    "anthropic": AgentThinkModelsV1ResponseModelsItemOne,
    "google": AgentThinkModelsV1ResponseModelsItemTwo,
    "groq": AgentThinkModelsV1ResponseModelsItemThree,
    "aws_bedrock": AgentThinkModelsV1ResponseModelsItemId,
}
for m in resp.models:
    if m.provider in legacy:
        assert isinstance(m, legacy[m.provider]), f"legacy alias does not match live {m.provider} item"
print("OK providers:", providers)
