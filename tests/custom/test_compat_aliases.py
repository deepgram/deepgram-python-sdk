import pytest

from deepgram import CreateKeyV1Request as RootCreateKeyV1Request
from deepgram import CreateKeyV1RequestOne
from deepgram.agent import AgentV1HistoryContent as AgentHistoryContentFromAgent
from deepgram.agent import AgentV1HistoryContentParams as AgentHistoryContentParamsFromAgent
from deepgram.agent import AgentV1HistoryFunctionCalls as AgentHistoryFunctionCallsFromAgent
from deepgram.agent import AgentV1HistoryFunctionCallsParams as AgentHistoryFunctionCallsParamsFromAgent
from deepgram.agent import AgentV1SettingsAgentContextMessagesItemContent as AgentContextContentFromAgent
from deepgram.agent import AgentV1SettingsAgentContextMessagesItemContentParams as AgentContextContentParamsFromAgent
from deepgram.agent import AgentV1SettingsAgentContextMessagesItemFunctionCalls as AgentContextFunctionCallsFromAgent
from deepgram.agent import (
    AgentV1SettingsAgentContextMessagesItemFunctionCallsParams as AgentContextFunctionCallsParamsFromAgent,
)
from deepgram.agent.v1 import AgentV1HistoryContent as AgentHistoryContentFromV1
from deepgram.agent.v1 import AgentV1HistoryContentParams as AgentHistoryContentParamsFromV1
from deepgram.agent.v1 import AgentV1HistoryFunctionCalls as AgentHistoryFunctionCallsFromV1
from deepgram.agent.v1 import AgentV1HistoryFunctionCallsParams as AgentHistoryFunctionCallsParamsFromV1
from deepgram.agent.v1 import AgentV1SettingsAgentContextMessagesItemContent as AgentContextContentFromV1
from deepgram.agent.v1 import AgentV1SettingsAgentContextMessagesItemContentParams as AgentContextContentParamsFromV1
from deepgram.agent.v1 import AgentV1SettingsAgentContextMessagesItemFunctionCalls as AgentContextFunctionCallsFromV1
from deepgram.agent.v1 import (
    AgentV1SettingsAgentContextMessagesItemFunctionCallsParams as AgentContextFunctionCallsParamsFromV1,
)
from deepgram.agent.v1.requests import (
    AgentV1HistoryContentParams,
    AgentV1HistoryFunctionCallsParams,
    AgentV1SettingsAgentContextMessagesItemContentParams,
    AgentV1SettingsAgentContextMessagesItemFunctionCallsParams,
    ConversationHistoryMessageParams,
    FunctionCallHistoryMessageParams,
)
from deepgram.agent.v1.requests.agent_v1history_content import AgentV1HistoryContentParams as ModuleHistoryContentParams
from deepgram.agent.v1.requests.agent_v1history_function_calls import (
    AgentV1HistoryFunctionCallsParams as ModuleHistoryFunctionCallsParams,
)
from deepgram.agent.v1.requests.agent_v1settings_agent_context_messages_item_content import (
    AgentV1SettingsAgentContextMessagesItemContentParams as ModuleContextContentParams,
)
from deepgram.agent.v1.requests.agent_v1settings_agent_context_messages_item_function_calls import (
    AgentV1SettingsAgentContextMessagesItemFunctionCallsParams as ModuleContextFunctionCallsParams,
)
from deepgram.agent.v1.types import (
    AgentV1HistoryContent,
    AgentV1HistoryFunctionCalls,
    AgentV1SettingsAgentContextMessagesItemContent,
    AgentV1SettingsAgentContextMessagesItemFunctionCalls,
    ConversationHistoryMessage,
    FunctionCallHistoryMessage,
)
from deepgram.agent.v1.types.agent_v1history_content import AgentV1HistoryContent as ModuleHistoryContent
from deepgram.agent.v1.types.agent_v1history_function_calls import (
    AgentV1HistoryFunctionCalls as ModuleHistoryFunctionCalls,
)
from deepgram.agent.v1.types.agent_v1settings_agent_context_messages_item_content import (
    AgentV1SettingsAgentContextMessagesItemContent as ModuleContextContent,
)
from deepgram.agent.v1.types.agent_v1settings_agent_context_messages_item_function_calls import (
    AgentV1SettingsAgentContextMessagesItemFunctionCalls as ModuleContextFunctionCalls,
)
from deepgram.requests import CreateKeyV1RequestOneParams, CreateKeyV1RequestParams
from deepgram.requests.create_key_v1request_one import CreateKeyV1RequestOneParams as ModuleCreateKeyV1RequestOneParams
from deepgram.types import CreateKeyV1Request
from deepgram.types import CreateKeyV1RequestOne as CreateKeyV1RequestOneType
from deepgram.types.create_key_v1request_one import CreateKeyV1RequestOne as ModuleCreateKeyV1RequestOne


def test_old_agent_history_type_aliases_resolve_to_new_models() -> None:
    assert AgentV1HistoryContent is ConversationHistoryMessage
    assert ModuleHistoryContent is ConversationHistoryMessage
    assert AgentHistoryContentFromV1 is ConversationHistoryMessage
    assert AgentHistoryContentFromAgent is ConversationHistoryMessage

    assert AgentV1HistoryFunctionCalls is FunctionCallHistoryMessage
    assert ModuleHistoryFunctionCalls is FunctionCallHistoryMessage
    assert AgentHistoryFunctionCallsFromV1 is FunctionCallHistoryMessage
    assert AgentHistoryFunctionCallsFromAgent is FunctionCallHistoryMessage

    assert AgentV1SettingsAgentContextMessagesItemContent is ConversationHistoryMessage
    assert ModuleContextContent is ConversationHistoryMessage
    assert AgentContextContentFromV1 is ConversationHistoryMessage
    assert AgentContextContentFromAgent is ConversationHistoryMessage

    assert AgentV1SettingsAgentContextMessagesItemFunctionCalls is FunctionCallHistoryMessage
    assert ModuleContextFunctionCalls is FunctionCallHistoryMessage
    assert AgentContextFunctionCallsFromV1 is FunctionCallHistoryMessage
    assert AgentContextFunctionCallsFromAgent is FunctionCallHistoryMessage


def test_old_agent_history_request_aliases_resolve_to_new_params() -> None:
    assert AgentV1HistoryContentParams is ConversationHistoryMessageParams
    assert ModuleHistoryContentParams is ConversationHistoryMessageParams
    assert AgentHistoryContentParamsFromV1 is ConversationHistoryMessageParams
    assert AgentHistoryContentParamsFromAgent is ConversationHistoryMessageParams

    assert AgentV1HistoryFunctionCallsParams is FunctionCallHistoryMessageParams
    assert ModuleHistoryFunctionCallsParams is FunctionCallHistoryMessageParams
    assert AgentHistoryFunctionCallsParamsFromV1 is FunctionCallHistoryMessageParams
    assert AgentHistoryFunctionCallsParamsFromAgent is FunctionCallHistoryMessageParams

    assert AgentV1SettingsAgentContextMessagesItemContentParams is ConversationHistoryMessageParams
    assert ModuleContextContentParams is ConversationHistoryMessageParams
    assert AgentContextContentParamsFromV1 is ConversationHistoryMessageParams
    assert AgentContextContentParamsFromAgent is ConversationHistoryMessageParams

    assert AgentV1SettingsAgentContextMessagesItemFunctionCallsParams is FunctionCallHistoryMessageParams
    assert ModuleContextFunctionCallsParams is FunctionCallHistoryMessageParams
    assert AgentContextFunctionCallsParamsFromV1 is FunctionCallHistoryMessageParams
    assert AgentContextFunctionCallsParamsFromAgent is FunctionCallHistoryMessageParams


def test_old_key_request_aliases_resolve_to_new_request_type() -> None:
    assert CreateKeyV1RequestOneType is CreateKeyV1Request
    assert ModuleCreateKeyV1RequestOne is CreateKeyV1Request
    assert CreateKeyV1RequestOne is RootCreateKeyV1Request

    assert CreateKeyV1RequestOneParams is CreateKeyV1RequestParams
    assert ModuleCreateKeyV1RequestOneParams is CreateKeyV1RequestParams


def test_old_agent_history_type_aliases_can_be_instantiated() -> None:
    history_content = AgentV1HistoryContent(type="History", role="user", content="hello")
    assert isinstance(history_content, ConversationHistoryMessage)
    assert history_content.role == "user"
    assert history_content.content == "hello"

    context_content = AgentV1SettingsAgentContextMessagesItemContent(type="History", role="assistant", content="hi")
    assert isinstance(context_content, ConversationHistoryMessage)
    assert context_content.role == "assistant"
    assert context_content.content == "hi"

    function_call = {
        "id": "fc_123",
        "name": "lookup_weather",
        "client_side": True,
        "arguments": '{"city":"London"}',
        "response": "sunny",
    }
    history_function_calls = AgentV1HistoryFunctionCalls(type="History", function_calls=[function_call])
    assert isinstance(history_function_calls, FunctionCallHistoryMessage)
    assert history_function_calls.function_calls[0].name == "lookup_weather"

    context_function_calls = AgentV1SettingsAgentContextMessagesItemFunctionCalls(
        type="History", function_calls=[function_call]
    )
    assert isinstance(context_function_calls, FunctionCallHistoryMessage)
    assert context_function_calls.function_calls[0].response == "sunny"


def test_legacy_settings_agent_context_messages_kwarg_remaps_to_context() -> None:
    from deepgram.agent.v1.types import (
        AgentV1SettingsAgentContext,
        AgentV1SettingsAgentContextContext,
    )

    msg = ConversationHistoryMessage(type="History", role="user", content="hi")

    legacy = AgentV1SettingsAgentContext(messages=[msg])
    canonical = AgentV1SettingsAgentContext(context=AgentV1SettingsAgentContextContext(messages=[msg]))

    assert legacy.dict() == canonical.dict()
    assert legacy.context is not None
    assert legacy.context.messages == [msg]


def test_legacy_settings_agent_context_messages_kwarg_does_not_clobber_explicit_context() -> None:
    from deepgram.agent.v1.types import (
        AgentV1SettingsAgentContext,
        AgentV1SettingsAgentContextContext,
    )

    msg_a = ConversationHistoryMessage(type="History", role="user", content="a")
    msg_b = ConversationHistoryMessage(type="History", role="user", content="b")

    explicit_context_wins = AgentV1SettingsAgentContext(
        context=AgentV1SettingsAgentContextContext(messages=[msg_a]),
        messages=[msg_b],
    )
    assert explicit_context_wins.context is not None
    assert explicit_context_wins.context.messages == [msg_a]


def test_legacy_settings_agent_context_messages_property_reads_nested_context() -> None:
    from deepgram.agent.v1.types import (
        AgentV1SettingsAgentContext,
        AgentV1SettingsAgentContextContext,
    )

    msg = ConversationHistoryMessage(type="History", role="user", content="hi")

    legacy = AgentV1SettingsAgentContext(messages=[msg])
    canonical = AgentV1SettingsAgentContext(context=AgentV1SettingsAgentContextContext(messages=[msg]))

    assert legacy.messages == [msg]
    assert canonical.messages == [msg]


def test_renamed_settings_context_type_aliases_resolve() -> None:
    from deepgram.agent.v1.types import (
        AgentV1SettingsAgentContextContextMessagesItem,
        AgentV1SettingsAgentContextContextMessagesItemContentRole,
        AgentV1SettingsAgentContextContextMessagesItemFunctionCallsFunctionCallsItem,
        AgentV1SettingsAgentContextMessagesItem,
        AgentV1SettingsAgentContextMessagesItemContentRole,
        AgentV1SettingsAgentContextMessagesItemFunctionCallsFunctionCallsItem,
    )

    assert AgentV1SettingsAgentContextMessagesItem is AgentV1SettingsAgentContextContextMessagesItem
    assert (
        AgentV1SettingsAgentContextMessagesItemContentRole is AgentV1SettingsAgentContextContextMessagesItemContentRole
    )
    assert (
        AgentV1SettingsAgentContextMessagesItemFunctionCallsFunctionCallsItem
        is AgentV1SettingsAgentContextContextMessagesItemFunctionCallsFunctionCallsItem
    )


def test_renamed_settings_context_request_aliases_resolve() -> None:
    from deepgram.agent.v1.requests import (
        AgentV1SettingsAgentContextContextMessagesItemFunctionCallsFunctionCallsItemParams,
        AgentV1SettingsAgentContextContextMessagesItemParams,
        AgentV1SettingsAgentContextMessagesItemFunctionCallsFunctionCallsItemParams,
        AgentV1SettingsAgentContextMessagesItemParams,
    )

    assert AgentV1SettingsAgentContextMessagesItemParams is AgentV1SettingsAgentContextContextMessagesItemParams
    assert (
        AgentV1SettingsAgentContextMessagesItemFunctionCallsFunctionCallsItemParams
        is AgentV1SettingsAgentContextContextMessagesItemFunctionCallsFunctionCallsItemParams
    )


def test_legacy_settings_agent_wrapper_preserves_old_wire_shape() -> None:
    from deepgram.agent.v1.types import (
        AgentV1Settings,
        AgentV1SettingsAgent,
        AgentV1SettingsAgentContext,
        AgentV1SettingsAgentContextContext,
        AgentV1SettingsAgentContextListen,
        AgentV1SettingsAgentContextListenProvider_V1,
        AgentV1SettingsAgentListen,
        AgentV1SettingsAgentListenProvider_V1,
        AgentV1SettingsAudio,
        AgentV1SettingsAudioInput,
    )
    from deepgram.types.speak_settings_v1 import SpeakSettingsV1
    from deepgram.types.speak_settings_v1provider import SpeakSettingsV1Provider_Deepgram
    from deepgram.types.think_settings_v1 import ThinkSettingsV1
    from deepgram.types.think_settings_v1provider import ThinkSettingsV1Provider_OpenAi

    msg = ConversationHistoryMessage(type="History", role="user", content="hi")
    audio = AgentV1SettingsAudio(input=AgentV1SettingsAudioInput(encoding="linear16", sample_rate=24000))
    think = ThinkSettingsV1(
        provider=ThinkSettingsV1Provider_OpenAi(type="open_ai", model="gpt-4o-mini"),
        prompt="Keep replies brief.",
    )
    speak = SpeakSettingsV1(provider=SpeakSettingsV1Provider_Deepgram(type="deepgram", model="aura-2-asteria-en"))

    legacy = AgentV1Settings(
        audio=audio,
        agent=AgentV1SettingsAgent(
            language="en",
            greeting="Hello there",
            context=AgentV1SettingsAgentContext(messages=[msg]),
            listen=AgentV1SettingsAgentListen(
                provider=AgentV1SettingsAgentListenProvider_V1(type="deepgram", model="nova-3")
            ),
            think=think,
            speak=speak,
        ),
    )
    canonical = AgentV1Settings(
        audio=audio,
        agent=AgentV1SettingsAgentContext(
            language="en",
            greeting="Hello there",
            context=AgentV1SettingsAgentContextContext(messages=[msg]),
            listen=AgentV1SettingsAgentContextListen(
                provider=AgentV1SettingsAgentContextListenProvider_V1(type="deepgram", model="nova-3")
            ),
            think=think,
            speak=speak,
        ),
    )

    assert legacy.dict() == canonical.dict()
    assert legacy.agent.context is not None
    assert legacy.agent.context.messages == [msg]


def test_settings_agent_still_accepts_agent_id_string() -> None:
    from deepgram.agent.v1.types import AgentV1Settings, AgentV1SettingsAudio, AgentV1SettingsAudioInput

    settings = AgentV1Settings(
        audio=AgentV1SettingsAudio(input=AgentV1SettingsAudioInput(encoding="linear16", sample_rate=24000)),
        agent="agent_123",
    )

    assert settings.agent == "agent_123"


def test_agent_settings_audio_output_container_still_accepts_arbitrary_strings() -> None:
    from deepgram.agent.v1.types import AgentV1SettingsAudioOutput

    output = AgentV1SettingsAudioOutput(container="webm")

    assert output.container == "webm"


def test_listen_provider_type_aliases_resolve_to_deepgram_top_level() -> None:
    from deepgram.agent.v1.types import (
        AgentV1SettingsAgentContextListenProviderV1,
        AgentV1SettingsAgentContextListenProviderV2,
        AgentV1SettingsAgentContextListenProviderV2LanguageHint,
        AgentV1SettingsAgentListenProviderV1,
        AgentV1SettingsAgentListenProviderV2,
    )
    from deepgram.types import (
        DeepgramListenProviderV1,
        DeepgramListenProviderV2,
        DeepgramListenProviderV2LanguageHint,
    )

    assert AgentV1SettingsAgentContextListenProviderV1 is DeepgramListenProviderV1
    assert AgentV1SettingsAgentContextListenProviderV2 is DeepgramListenProviderV2
    assert AgentV1SettingsAgentContextListenProviderV2LanguageHint is DeepgramListenProviderV2LanguageHint
    assert AgentV1SettingsAgentListenProviderV1 is DeepgramListenProviderV1
    assert AgentV1SettingsAgentListenProviderV2 is DeepgramListenProviderV2


def test_listen_provider_request_aliases_resolve_to_deepgram_top_level() -> None:
    from deepgram.agent.v1.requests import (
        AgentV1SettingsAgentContextListenProviderV1Params,
        AgentV1SettingsAgentContextListenProviderV2LanguageHintParams,
        AgentV1SettingsAgentContextListenProviderV2Params,
        AgentV1SettingsAgentListenProviderV1Params,
        AgentV1SettingsAgentListenProviderV2Params,
    )
    from deepgram.requests import (
        DeepgramListenProviderV1Params,
        DeepgramListenProviderV2LanguageHintParams,
        DeepgramListenProviderV2Params,
    )

    assert AgentV1SettingsAgentContextListenProviderV1Params is DeepgramListenProviderV1Params
    assert AgentV1SettingsAgentContextListenProviderV2Params is DeepgramListenProviderV2Params
    assert AgentV1SettingsAgentContextListenProviderV2LanguageHintParams is DeepgramListenProviderV2LanguageHintParams
    assert AgentV1SettingsAgentListenProviderV1Params is DeepgramListenProviderV1Params
    assert AgentV1SettingsAgentListenProviderV2Params is DeepgramListenProviderV2Params


def test_renamed_provider_model_type_aliases_resolve() -> None:
    # 2026-08-18 regen dropped the *ThinkProvider*/*SpeakProvider* prefixes from these
    # public model/voice/version types. The old names stay importable as aliases.
    from deepgram.types import (
        AnthropicModel,
        AnthropicThinkProviderModel,
        CartesiaModelId,
        CartesiaSpeakProviderModelId,
        CartesiaSpeakProviderVoice,
        CartesiaVoice,
        DeepgramModel,
        DeepgramSpeakProviderModel,
        GoogleModel,
        GoogleThinkProviderModel,
        GoogleThinkProviderVersion,
        GoogleVersion,
        GroqReasoningMode,
        GroqThinkProviderReasoningMode,
    )
    from deepgram.types.anthropic_think_provider_model import (
        AnthropicThinkProviderModel as ModuleAnthropicThinkProviderModel,
    )

    assert AnthropicThinkProviderModel is AnthropicModel
    assert ModuleAnthropicThinkProviderModel is AnthropicModel
    assert CartesiaSpeakProviderModelId is CartesiaModelId
    assert CartesiaSpeakProviderVoice is CartesiaVoice
    assert DeepgramSpeakProviderModel is DeepgramModel
    assert GoogleThinkProviderModel is GoogleModel
    assert GoogleThinkProviderVersion is GoogleVersion
    assert GroqThinkProviderReasoningMode is GroqReasoningMode


def test_renamed_provider_model_request_aliases_resolve() -> None:
    from deepgram.requests import CartesiaSpeakProviderVoiceParams, CartesiaVoiceParams

    assert CartesiaSpeakProviderVoiceParams is CartesiaVoiceParams


def test_renamed_agent_history_subtype_aliases_resolve() -> None:
    # 2026-08-18 regen renamed the underlying history role / function-call-item types
    # (ConversationHistoryMessageRole, FunctionCallHistoryMessageFunctionCallsItem).
    # The old AgentV1History* public names stay importable as aliases.
    from deepgram.agent.v1.requests import (
        AgentV1HistoryFunctionCallsFunctionCallsItemParams,
        FunctionCallHistoryMessageFunctionCallsItemParams,
    )
    from deepgram.agent.v1.types import (
        AgentV1HistoryContentRole,
        AgentV1HistoryFunctionCallsFunctionCallsItem,
        ConversationHistoryMessageRole,
        FunctionCallHistoryMessageFunctionCallsItem,
    )

    assert AgentV1HistoryContentRole is ConversationHistoryMessageRole
    assert AgentV1HistoryFunctionCallsFunctionCallsItem is FunctionCallHistoryMessageFunctionCallsItem
    assert AgentV1HistoryFunctionCallsFunctionCallsItemParams is FunctionCallHistoryMessageFunctionCallsItemParams


# Old positional names -> the discriminated-union member that real list results parse into.
# Aliasing the standalone AgentThinkModel* classes instead would make `isinstance(item, Old)`
# false for every parsed item and drop `.provider` (found in the PR #847 review).
_THINK_MODEL_UNION_ALIASES = [
    ("AgentThinkModelsV1ResponseModelsItemId", "AgentThinkModelsV1ResponseModelsItem_AwsBedrock", "aws_bedrock"),
    ("AgentThinkModelsV1ResponseModelsItemOne", "AgentThinkModelsV1ResponseModelsItem_Anthropic", "anthropic"),
    ("AgentThinkModelsV1ResponseModelsItemTwo", "AgentThinkModelsV1ResponseModelsItem_Google", "google"),
    ("AgentThinkModelsV1ResponseModelsItemThree", "AgentThinkModelsV1ResponseModelsItem_Groq", "groq"),
    ("AgentThinkModelsV1ResponseModelsItemZero", "AgentThinkModelsV1ResponseModelsItem_OpenAi", "open_ai"),
]
# The id literal unions keep pointing at the standalone Id types.
_THINK_MODEL_ID_ALIASES = [
    ("AgentThinkModelsV1ResponseModelsItemOneId", "AgentThinkModelAnthropicId"),
    ("AgentThinkModelsV1ResponseModelsItemTwoId", "AgentThinkModelGoogleId"),
    ("AgentThinkModelsV1ResponseModelsItemZeroId", "AgentThinkModelOpenAiId"),
]


def _snake_suffix(old: str) -> str:
    suffix = old.removeprefix("AgentThinkModelsV1ResponseModels")
    out = ""
    for ch in suffix:
        out += ("_" + ch.lower()) if ch.isupper() else ch
    return out.lstrip("_")


def test_renamed_think_model_type_aliases_resolve() -> None:
    # 2026-12-08 regen replaced the positional AgentThinkModelsV1ResponseModelsItem* names.
    # The old names stay importable from the package, root and their own modules.
    import importlib

    import deepgram
    import deepgram.types as types_pkg

    for old, new, _provider in _THINK_MODEL_UNION_ALIASES:
        target = getattr(types_pkg, new)
        assert getattr(types_pkg, old) is target, old
        assert getattr(deepgram, old) is target, old
        module = importlib.import_module("deepgram.types.agent_think_models_v1response_models_" + _snake_suffix(old))
        assert getattr(module, old) is target, old
    for old, new in _THINK_MODEL_ID_ALIASES:
        assert getattr(types_pkg, old) is getattr(types_pkg, new), old
        assert getattr(deepgram, old) is getattr(types_pkg, new), old


def test_renamed_think_model_request_aliases_resolve() -> None:
    import deepgram
    import deepgram.requests as requests_pkg

    for old, new, _provider in _THINK_MODEL_UNION_ALIASES:
        target = getattr(requests_pkg, new + "Params")
        assert getattr(requests_pkg, old + "Params") is target, old
        assert getattr(deepgram, old + "Params") is target, old


def test_legacy_think_model_names_still_match_parsed_list_items() -> None:
    # Real list results parse into union members. Code written against 7.22.0 that filters
    # with isinstance(item, AgentThinkModelsV1ResponseModelsItemOne) and reads .provider
    # must keep working.
    import deepgram.types as types_pkg
    from deepgram.core.unchecked_base_model import construct_type

    for old, _new, provider in _THINK_MODEL_UNION_ALIASES:
        item = construct_type(
            type_=types_pkg.agent_think_models_v1response_models_item._AgentThinkModelsV1ResponseModelsItemDiscriminated,  # type: ignore[arg-type]
            object_={"provider": provider, "id": "m", "name": "M"},
        )
        assert isinstance(item, getattr(types_pkg, old)), old
        assert item.provider == provider  # type: ignore[union-attr]


def test_public_think_model_union_supports_isinstance_on_parsed_list() -> None:
    # 7.22.0 exported AgentThinkModelsV1ResponseModelsItem as a plain typing.Union, so
    # isinstance(item, AgentThinkModelsV1ResponseModelsItem) worked. The regen made it an
    # Annotated discriminated union, which raises TypeError in isinstance. The public name
    # stays a plain Union; the discriminated form is private and used only for parsing.
    import deepgram
    from deepgram.core.unchecked_base_model import construct_type
    from deepgram.types import AgentThinkModelsV1Response

    providers = ["open_ai", "anthropic", "google", "groq", "aws_bedrock"]
    response = construct_type(
        type_=AgentThinkModelsV1Response,
        object_={"models": [{"provider": p, "id": "m", "name": "M"} for p in providers]},
    )
    assert len(response.models) == len(providers)  # type: ignore[union-attr]
    for item, provider in zip(response.models, providers):  # type: ignore[union-attr]
        assert isinstance(item, deepgram.AgentThinkModelsV1ResponseModelsItem), provider
        assert item.provider == provider


def test_think_model_union_importable_from_response_module() -> None:
    # 7.22.0's agent_think_models_v1response.py imported AgentThinkModelsV1ResponseModelsItem, so
    # `from deepgram.types.agent_think_models_v1response import AgentThinkModelsV1ResponseModelsItem`
    # worked. The frozen file keeps that import alongside the private parsing alias.
    import deepgram
    from deepgram.types.agent_think_models_v1response import AgentThinkModelsV1ResponseModelsItem

    assert AgentThinkModelsV1ResponseModelsItem is deepgram.AgentThinkModelsV1ResponseModelsItem


def test_nvidia_and_deepgram_think_models_stay_plain_dicts() -> None:
    # On 7.22.0 the list union did not cover nvidia or deepgram, so those entries parsed as plain
    # dicts and callers read them with m["id"]. Typing them would break that in a minor release,
    # so list parsing keeps them as dicts while the other providers stay typed.
    import deepgram
    from deepgram.core.unchecked_base_model import construct_type
    from deepgram.types import AgentThinkModelsV1Response

    raw = [
        {"provider": "open_ai", "id": "gpt-4o-mini", "name": "GPT-4o mini"},
        {"provider": "nvidia", "id": "nemotron", "name": "Nemotron"},
        {"provider": "deepgram", "id": "dg-think", "name": "Deepgram Think"},
    ]
    response = construct_type(type_=AgentThinkModelsV1Response, object_={"models": raw})
    openai_item, nvidia_item, deepgram_item = response.models  # type: ignore[union-attr]

    assert isinstance(openai_item, deepgram.AgentThinkModelsV1ResponseModelsItem_OpenAi)
    for item, expected in ((nvidia_item, raw[1]), (deepgram_item, raw[2])):
        assert isinstance(item, dict), expected["provider"]
        assert item == expected
        assert item["id"] == expected["id"]
        assert item.get("name") == expected["name"]
        assert not isinstance(item, deepgram.AgentThinkModelsV1ResponseModelsItem)


def test_legacy_think_model_names_importable_from_generated_union_modules() -> None:
    # 7.22.0 exposed the old positional names from these generated modules (incidental
    # imports), so `from ...models_item import AgentThinkModelsV1ResponseModelsItemOne`
    # worked. The hand-added aliases in the (temporarily frozen) union modules keep that path.
    import deepgram.requests.agent_think_models_v1response_models_item as requests_item
    import deepgram.types.agent_think_models_v1response_models_item as types_item

    for old, new, _provider in _THINK_MODEL_UNION_ALIASES:
        assert getattr(types_item, old) is getattr(types_item, new), old
        assert getattr(requests_item, old + "Params") is getattr(requests_item, new + "Params"), old


_LEGACY_AGENT_INPUT_ENCODINGS = [
    "linear16",
    "linear32",
    "flac",
    "alaw",
    "mulaw",
    "amr-nb",
    "amr-wb",
    "opus",
    "ogg-opus",
    "speex",
    "g729",
]


def test_agent_input_encoding_literal_list_is_not_narrowed() -> None:
    # The 2026-12-08 regen dropped seven values from the Literal. The frozen file restores them
    # so the public type does not narrow. Fails if a regen overwrites the file again.
    import typing

    from deepgram.agent.v1.types import AgentV1SettingsAudioInputEncoding

    literal = next(
        a for a in typing.get_args(AgentV1SettingsAudioInputEncoding) if typing.get_origin(a) is typing.Literal
    )
    assert set(typing.get_args(literal)) == set(_LEGACY_AGENT_INPUT_ENCODINGS)
    assert typing.Any in typing.get_args(AgentV1SettingsAudioInputEncoding)  # still open to any string


@pytest.mark.parametrize("encoding", _LEGACY_AGENT_INPUT_ENCODINGS + ["some-future-encoding"])
def test_agent_settings_audio_input_accepts_legacy_and_unknown_encodings(encoding: str) -> None:
    from deepgram.agent.v1.types import AgentV1SettingsAudioInput

    model = AgentV1SettingsAudioInput(encoding=encoding, sample_rate=16000)
    assert model.encoding == encoding
    assert model.dict()["encoding"] == encoding
