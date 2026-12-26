"""Writers (Content Writers): one draft per piece, run in parallel with Send.

Each writer gets a WriterTask payload (everything it needs) rather than the
whole state, because Send runs the node on that payload."""

from typing import TypedDict

from langgraph.types import Send

from newsroom.agents.common import ask_model, prompt
from newsroom.deps import Deps
from newsroom.schemas import Draft, PieceType, WriterOutput
from newsroom.state import LaunchState


class WriterTask(TypedDict):
    piece: str
    revision: int
    feedback: list[str]
    launch_key: str
    inputs: dict


def writer_sends(state: LaunchState, pieces: list[str], feedback: dict[str, list[str]] | None = None) -> list[Send]:
    """One Send per piece. Revision is one more than the piece's current draft."""
    feedback = feedback or {}
    drafts = state.get("drafts", {})
    inputs = {
        "fact_sheet": state["fact_sheet"].model_dump(mode="json"),
        "capability": state["capability"].model_dump(mode="json"),
        "plan": state["plan"].model_dump(mode="json"),
        "audience_plan": state["audience_plan"].model_dump(mode="json"),
        "policy": state["policy_research"].model_dump(mode="json"),
        "past_launches": state.get("memory_notes", []),
        "house_style": state.get("house_style", ""),
    }
    return [
        Send("write_piece", WriterTask(
            piece=piece,
            revision=drafts[piece].revision + 1 if piece in drafts else 0,
            feedback=feedback.get(piece, []),
            launch_key=state["launch_key"],
            inputs=inputs,
        ))
        for piece in pieces
    ]


def writer_agent(task: WriterTask, deps: Deps) -> dict:
    piece = PieceType(task["piece"])
    draft, notes = ask_model(
        deps, f"writer:{piece.value}", ["main", "fast"], "writer",
        prompt(
            "Writer",
            f"Write the {piece.value.replace('_', ' ')} for this launch. Follow the style guide, use approved names, "
            "match the audience's tech level, state the limits honestly and cite the source of every claim."
            + ("\n\nFix these problems from the Fact-Checker:\n- " + "\n- ".join(task["feedback"]) if task["feedback"] else ""),
            **task["inputs"],
        ),
        WriterOutput,
        {"launch_key": task["launch_key"], "piece": piece.value, "revision": task["revision"]},
    )
    draft = Draft(piece=piece, revision=task["revision"], **draft.model_dump())
    return {"drafts": {piece.value: draft}, "errors": notes}
