"""Model layer: the one interface every agent uses to get structured output.

Until real models are connected (build step 7), get_model() returns a
PlaceholderModel that answers from canned, realistic responses, so the whole
flow runs end to end with no keys and no cost.
"""

from typing import Protocol, TypeVar

from pydantic import BaseModel, ValidationError

from newsroom.placeholder_responses import RESPONSES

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


_models: dict[str, StructuredModel] = {}


def get_model(role: str) -> StructuredModel:
    """Model for a role: "main" (planning, writing), "nebius" (classification), "critic"."""
    if role not in _models:
        _models[role] = PlaceholderModel(name=f"placeholder-{role}")
    return _models[role]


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
