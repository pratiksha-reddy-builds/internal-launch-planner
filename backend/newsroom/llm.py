"""Model layer: the one interface every agent uses to get structured output.

Three roles: "main" (planning, research, writing), "fast" (audience scoring;
backup for main) and "critic" (Fact-Checker, a different model family).
build_models() returns PlaceholderModels (canned answers, no key, no cost) or
OpenRouterModels, depending on settings.models_backend.
"""

from dataclasses import dataclass
from typing import Protocol, TypeVar

import httpx
from pydantic import BaseModel, ValidationError

from connectors.settings import Settings
from newsroom.placeholder_responses import RESPONSES

OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"
ROLES = ("main", "fast", "critic")

T = TypeVar("T", bound=BaseModel)


class ModelOutputError(Exception):
    """The model's answer did not match the expected schema."""


class StructuredModel(Protocol):
    name: str

    def generate(self, agent: str, prompt: str, schema: type[T], context: dict) -> T: ...


class PlaceholderModel:
    """Canned answers keyed by agent and launch (and piece/revision for writers).

    Set `invalid_output_for` to agent names to make those calls fail
    validation, for testing the re-ask and fallback path.
    """

    def __init__(self, name: str = "placeholder") -> None:
        self.name = name
        self.invalid_output_for: set[str] = set()
        self.calls: list[tuple[str, str]] = []

    def generate(self, agent: str, prompt: str, schema: type[T], context: dict) -> T:
        launch = context.get("launch_key", "")
        self.calls.append((agent, launch))
        if agent in self.invalid_output_for:
            raise ModelOutputError(f"{self.name}: {agent} returned output that does not match {schema.__name__}")
        key = (agent, launch)
        if agent == "writer":
            piece, revision = context["piece"], context.get("revision", 0)
            key = (agent, launch, piece, min(revision, 1))
            if key not in RESPONSES:
                key = (agent, launch, piece, 0)
        if key not in RESPONSES:
            raise ModelOutputError(f"{self.name}: no canned response for {key}")
        try:
            return schema.model_validate(RESPONSES[key])
        except ValidationError as exc:
            raise ModelOutputError(f"{self.name}: canned response for {key} is invalid: {exc}") from exc


@dataclass
class Usage:
    agent: str
    model: str
    input_tokens: int
    output_tokens: int
    cost: float | None  # USD, as reported by OpenRouter


class OpenRouterModel:
    """A real model on OpenRouter, asked for output matching a Pydantic schema."""

    def __init__(
        self,
        name: str,
        model: str,
        api_key: str,
        http_client: httpx.Client | None = None,
        max_tokens: int = 4000,
        reasoning: str = "off",
    ) -> None:
        from langchain_openai import ChatOpenAI

        self.name = name
        self.model = model
        self.usage: list[Usage] = []
        self._llm = ChatOpenAI(
            model=model,
            api_key=api_key,
            base_url=OPENROUTER_BASE_URL,
            temperature=0.2,
            timeout=90,
            max_retries=1,
            http_client=http_client,
            # max_tokens caps each answer. OpenRouter reserves credit for the longest possible answer
            # before a call, so without a cap parallel calls can be refused even with credit left.
            # reasoning: hidden reasoning tokens count against the cap and cost money. "off" sends no
            # reasoning setting (the model's default) because some models reject turning it off;
            # "low"/"medium"/"high" set an effort level. usage.include reports each call's cost.
            extra_body={
                "max_tokens": max_tokens,
                **({} if reasoning == "off" else {"reasoning": {"effort": reasoning}}),
                "usage": {"include": True},
            },
        )

    def generate(self, agent: str, prompt: str, schema: type[T], context: dict) -> T:
        structured = self._llm.with_structured_output(schema, method="json_schema", strict=False, include_raw=True)
        try:
            result = structured.invoke(prompt)
        except Exception as exc:  # noqa: BLE001 - any provider failure becomes a re-ask/fallback
            raise ModelOutputError(f"{self.name}: {type(exc).__name__}: {exc}") from exc
        raw = result.get("raw")
        if raw is not None:
            tokens = raw.response_metadata.get("token_usage") or {}
            self.usage.append(Usage(
                agent=agent,
                model=self.model,
                input_tokens=tokens.get("prompt_tokens", 0),
                output_tokens=tokens.get("completion_tokens", 0),
                cost=tokens.get("cost"),
            ))
        if result.get("parsed") is None:
            raise ModelOutputError(f"{self.name}: {agent} returned output that does not match {schema.__name__}: "
                                   f"{result.get('parsing_error')}")
        return result["parsed"]


def build_models(settings: Settings, http_client: httpx.Client | None = None) -> dict[str, StructuredModel]:
    """One model per role, from settings."""
    if settings.models_backend == "placeholder":
        return {role: PlaceholderModel(name=f"placeholder-{role}") for role in ROLES}
    if settings.models_backend != "openrouter":
        raise ValueError(f"NEWSROOM_MODELS must be 'placeholder' or 'openrouter', not {settings.models_backend!r}")
    if not settings.openrouter_api_key:
        raise ValueError("NEWSROOM_MODELS=openrouter needs OPENROUTER_API_KEY in backend/.env")
    models = {
        "main": (settings.model_main, settings.reasoning_main),
        "fast": (settings.model_fast, settings.reasoning_fast),
        "critic": (settings.model_critic, settings.reasoning_critic),
    }
    return {
        role: OpenRouterModel(
            f"{role} ({model})", model, settings.openrouter_api_key, http_client, settings.max_output_tokens, reasoning,
        )
        for role, (model, reasoning) in models.items()
    }


def generate_structured(
    models: list[StructuredModel], agent: str, prompt: str, schema: type[T], context: dict
) -> tuple[T, list[str]]:
    """Ask the first model; on invalid output re-ask once, then try the next model.

    Returns the result and a list of notes about any re-asks or fallbacks,
    which the caller records as ErrorNotes.
    """
    notes: list[str] = []
    for model in models:
        for attempt in (1, 2):
            try:
                return model.generate(agent, prompt, schema, context), notes
            except ModelOutputError as exc:
                notes.append(f"{model.name} attempt {attempt}: {exc}")
    raise ModelOutputError("; ".join(notes))
