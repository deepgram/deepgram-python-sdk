"""Regression coverage for the Agent think-models list reshaped by the 2026-12-08 regen.

That regen turned `AgentThinkModelsV1ResponseModelsItem` into a discriminated union
(discriminant `provider`), added the NVIDIA and Deepgram providers, and moved the
positional `...ItemZero/One/Two/Three/Id` classes to provider-named `AgentThinkModel*`
types (old names are kept as hand-written aliases, see test_compat_aliases.py).

Response parsing is lenient (UncheckedBaseModel + skip_validation), so a future spec change
that drops a provider or the discriminant would silently degrade parsing instead of failing.
These tests pin: union dispatch per provider (the public union covers the five 7.22.0 providers;
nvidia and deepgram parse through their own classes), the new providers, unknown-provider tolerance,
the standalone models no longer carrying `provider` (documented behaviour change), and the
HTTP path end to end against a mocked transport (sync and async), where nvidia and deepgram
entries stay plain dicts as on 7.22.0.
"""

import httpx
import pytest
import respx

from deepgram import AsyncDeepgramClient, DeepgramClient
from deepgram.core.unchecked_base_model import construct_type
from deepgram.environment import DeepgramClientEnvironment
from deepgram.types.agent_think_model_anthropic import AgentThinkModelAnthropic
from deepgram.types.agent_think_model_aws_bedrock import AgentThinkModelAwsBedrock
from deepgram.types.agent_think_model_deepgram import AgentThinkModelDeepgram
from deepgram.types.agent_think_model_google import AgentThinkModelGoogle
from deepgram.types.agent_think_model_groq import AgentThinkModelGroq
from deepgram.types.agent_think_model_nvidia import AgentThinkModelNvidia
from deepgram.types.agent_think_model_open_ai import AgentThinkModelOpenAi
from deepgram.types.agent_think_models_v1response import AgentThinkModelsV1Response
from deepgram.types.agent_think_models_v1response_models_item import (
    AgentThinkModelsV1ResponseModelsItem,
    AgentThinkModelsV1ResponseModelsItem_Anthropic,
    AgentThinkModelsV1ResponseModelsItem_AwsBedrock,
    AgentThinkModelsV1ResponseModelsItem_Deepgram,
    AgentThinkModelsV1ResponseModelsItem_Google,
    AgentThinkModelsV1ResponseModelsItem_Groq,
    AgentThinkModelsV1ResponseModelsItem_Nvidia,
    AgentThinkModelsV1ResponseModelsItem_OpenAi,
)

PROVIDER_CASES = [
    ("open_ai", AgentThinkModelsV1ResponseModelsItem_OpenAi, "gpt-4o-mini"),
    ("anthropic", AgentThinkModelsV1ResponseModelsItem_Anthropic, "claude-3-5-haiku-latest"),
    ("google", AgentThinkModelsV1ResponseModelsItem_Google, "gemini-2.0-flash"),
    ("groq", AgentThinkModelsV1ResponseModelsItem_Groq, "openai/gpt-oss-20b"),
    ("aws_bedrock", AgentThinkModelsV1ResponseModelsItem_AwsBedrock, "any-custom-bedrock-model"),
    ("nvidia", AgentThinkModelsV1ResponseModelsItem_Nvidia, "nvidia/some-model"),
    ("deepgram", AgentThinkModelsV1ResponseModelsItem_Deepgram, "think-fast"),
]


# On 7.22.0 the list did not type nvidia or deepgram, so those entries came back as plain dicts.
# The list keeps them as dicts until a major release (see the frozen
# agent_think_models_v1response.py); every other provider parses into its union member.
_LIST_STAYS_DICT = {"nvidia", "deepgram"}


@pytest.mark.parametrize("provider,expected_cls,model_id", PROVIDER_CASES)
def test_union_dispatches_on_provider(provider: str, expected_cls: type, model_id: str) -> None:
    # The public union covers the five providers 7.22.0 typed; nvidia and deepgram are parsed
    # through their own exported classes until the next major adds them to the union.
    type_ = expected_cls if provider in _LIST_STAYS_DICT else AgentThinkModelsV1ResponseModelsItem
    parsed = construct_type(
        type_=type_,  # type: ignore[arg-type]
        object_={"provider": provider, "id": model_id, "name": f"{provider} model"},
    )
    assert isinstance(parsed, expected_cls)
    assert parsed.provider == provider
    assert parsed.id == model_id
    assert parsed.name == f"{provider} model"


def test_unknown_provider_does_not_raise() -> None:
    parsed = construct_type(
        type_=AgentThinkModelsV1ResponseModelsItem,  # type: ignore[arg-type]
        object_={"provider": "brand_new_vendor", "id": "x", "name": "X"},
    )
    assert getattr(parsed, "id", "x") == "x"


@pytest.mark.parametrize(
    "cls",
    [
        AgentThinkModelOpenAi,
        AgentThinkModelAnthropic,
        AgentThinkModelGoogle,
        AgentThinkModelGroq,
        AgentThinkModelAwsBedrock,
        AgentThinkModelNvidia,
        AgentThinkModelDeepgram,
    ],
)
def test_standalone_models_have_id_and_name_but_no_provider_field(cls: type) -> None:
    # Documented behaviour change vs the pre-regen standalone classes: `provider` now lives
    # only on the discriminated-union members. Fails loudly if the generator reverts it.
    obj = construct_type(type_=cls, object_={"id": "m", "name": "M"})  # type: ignore[arg-type]
    assert obj.id == "m" and obj.name == "M"  # type: ignore[attr-defined]
    fields = getattr(cls, "model_fields", None) or cls.__fields__  # type: ignore[attr-defined]
    assert "provider" not in fields


def _payload() -> dict:
    return {
        "models": [{"provider": p, "id": i, "name": f"{p} model"} for p, _cls, i in PROVIDER_CASES]
        + [{"provider": "brand_new_vendor", "id": "x", "name": "X"}]
    }


def _env(base: str) -> DeepgramClientEnvironment:
    return DeepgramClientEnvironment(base=base, production=base, agent=base, agent_rest=base)


def _assert_models(resp: AgentThinkModelsV1Response) -> None:
    expected = [dict if p in _LIST_STAYS_DICT else c for p, c, _i in PROVIDER_CASES]
    assert [type(m) for m in resp.models[: len(PROVIDER_CASES)]] == expected
    assert len(resp.models) == len(PROVIDER_CASES) + 1


def test_list_think_models_sync_over_http() -> None:
    base = "https://think.deepgram.local"
    with respx.mock(assert_all_called=True) as router:
        route = router.get(f"{base}/v1/agent/settings/think/models").mock(
            return_value=httpx.Response(200, json=_payload())
        )
        client = DeepgramClient(environment=_env(base), api_key="test_api_key")
        _assert_models(client.agent.v1.settings.think.models.list())
        assert route.call_count == 1


@pytest.mark.asyncio
async def test_list_think_models_async_over_http() -> None:
    base = "https://think.deepgram.local"
    with respx.mock(assert_all_called=True) as router:
        router.get(f"{base}/v1/agent/settings/think/models").mock(return_value=httpx.Response(200, json=_payload()))
        client = AsyncDeepgramClient(environment=_env(base), api_key="test_api_key", httpx_client=httpx.AsyncClient())
        _assert_models(await client.agent.v1.settings.think.models.list())


def test_new_provider_request_params_are_exported() -> None:
    from deepgram.requests import AgentThinkModelDeepgramParams, AgentThinkModelNvidiaParams

    nvidia: AgentThinkModelNvidiaParams = {"id": "nvidia/some-model", "name": "N"}  # type: ignore[typeddict-item]
    deepgram: AgentThinkModelDeepgramParams = {"id": "think-fast", "name": "D"}  # type: ignore[typeddict-item]
    assert nvidia["name"] == "N" and deepgram["id"] == "think-fast"
