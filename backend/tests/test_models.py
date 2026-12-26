"""OpenRouter model tests against a simulated OpenRouter (no network, no key)."""

import json

import httpx
import pytest

from newsroom.llm import ModelOutputError, OpenRouterModel, PlaceholderModel, build_models
from newsroom.schemas import Capability

CAPABILITY = {
    "plain_summary": "Ask fuel market questions in plain English.",
    "before": "Questions went to the data team.",
    "after": "Answers in seconds.",
    "prerequisites": [],
    "limits": ["Prices are weekly"],
    "technical_facts": ["RAG over EIA documents"],
}


def completion(content: str, status: int = 200) -> httpx.MockTransport:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        if status != 200:
            return httpx.Response(status, json={"error": {"message": "upstream error"}})
        return httpx.Response(200, json={
            "id": "gen-1", "object": "chat.completion", "created": 0, "model": "test/model",
            "choices": [{"index": 0, "finish_reason": "stop", "message": {"role": "assistant", "content": content}}],
            "usage": {"prompt_tokens": 120, "completion_tokens": 40, "total_tokens": 160, "cost": 0.00064},
        })

    transport = httpx.MockTransport(handler)
    transport.seen = seen  # type: ignore[attr-defined]
    return transport


def model_with(transport: httpx.MockTransport) -> OpenRouterModel:
    return OpenRouterModel("main (test/model)", "test/model", "test-key", http_client=httpx.Client(transport=transport))


def test_returns_parsed_schema_and_records_usage():
    transport = completion(json.dumps(CAPABILITY))
    model = model_with(transport)
    result = model.generate("capability", "prompt", Capability, {})
    assert isinstance(result, Capability)
    assert result.limits == ["Prices are weekly"]
    usage = model.usage[0]
    assert (usage.agent, usage.input_tokens, usage.output_tokens, usage.cost) == ("capability", 120, 40, 0.00064)


def test_calls_openrouter_with_the_key_and_model():
    transport = completion(json.dumps(CAPABILITY))
    model_with(transport).generate("capability", "prompt", Capability, {})
    request = transport.seen[0]
    assert str(request.url) == "https://openrouter.ai/api/v1/chat/completions"
    assert request.headers["authorization"] == "Bearer test-key"
    body = json.loads(request.content)
    assert body["model"] == "test/model"
    assert body["response_format"]["type"] == "json_schema"
    assert body["usage"] == {"include": True}
    assert body["max_tokens"] == 4000  # caps each answer so OpenRouter reserves cents, not dollars
    assert "reasoning" not in body  # "off" sends no setting: some models reject disabling reasoning


def test_output_that_does_not_match_the_schema_is_a_model_error():
    with pytest.raises(ModelOutputError):
        model_with(completion('{"plain_summary": "missing everything else"}')).generate("capability", "p", Capability, {})


def test_provider_failure_is_a_model_error():
    with pytest.raises(ModelOutputError):
        model_with(completion("", status=500)).generate("capability", "p", Capability, {})


def test_build_models_defaults_to_placeholders(settings):
    models = build_models(settings)
    assert set(models) == {"main", "fast", "critic"}
    assert all(isinstance(m, PlaceholderModel) for m in models.values())


def test_openrouter_backend_needs_a_key(settings):
    with pytest.raises(ValueError, match="OPENROUTER_API_KEY"):
        build_models(settings.model_copy(update={"models_backend": "openrouter"}))


def test_openrouter_backend_uses_one_model_per_role(settings):
    models = build_models(settings.model_copy(update={"models_backend": "openrouter", "openrouter_api_key": "k"}))
    assert {role: m.model for role, m in models.items()} == {
        "main": settings.model_main, "fast": settings.model_fast, "critic": settings.model_critic,
    }


def test_low_reasoning_is_sent_as_an_effort_level():
    transport = completion(json.dumps(CAPABILITY))
    model = OpenRouterModel("main", "test/model", "k", http_client=httpx.Client(transport=transport), reasoning="low")
    model.generate("capability", "prompt", Capability, {})
    assert json.loads(transport.seen[0].content)["reasoning"] == {"effort": "low"}
