"""Beat Analyst (Capability Analyst): turns the technical change into what
people can now do, keeping the technical facts attached for the Fact-Checker."""

from newsroom.agents.common import ask_model, prompt
from newsroom.deps import Deps
from newsroom.schemas import Capability
from newsroom.state import LaunchState


def capability_agent(state: LaunchState, deps: Deps) -> dict:
    capability, notes = ask_model(
        deps, "capability", ["main", "nebius"], "capability",
        prompt(
            "Beat Analyst",
            "Explain in plain English what people can do now that they couldn't before. Keep every limit. "
            "List the technical facts separately so the plain version can be checked against them.",
            fact_sheet=state["fact_sheet"],
        ),
        Capability,
        {"launch_key": state["launch_key"]},
    )
    return {"capability": capability, "errors": notes}
