"""The Newsroom LangGraph flow. The routing functions here are the Managing
Editor: plain, predictable rules that decide the next step and can never skip
a gate.

  intake → (ask_data_team) → recall → capability → audience → gate_1
  → [docs, policy, use cases in parallel] → planner → gate_2
  → writers (parallel, Send) → fact_check ⟲ rewrite (max 2)
  → prepare_publish → gate_3 → publish → archive
"""

from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.graph import END, START, StateGraph

from newsroom.agents.audience import audience_agent, gate_1_audience
from newsroom.agents.capability import capability_agent
from newsroom.agents.critic import critic_agent, route_after_critic
from newsroom.agents.intake import ask_data_team, intake_agent
from newsroom.agents.launch_ops import gate_3_publish, prepare_publish, publish, route_after_gate_3
from newsroom.agents.memory import archive_agent, recall_agent
from newsroom.agents.planner import gate_2_plan, planner_agent
from newsroom.agents.research import docs_research_agent, policy_research_agent, use_case_research_agent
from newsroom.agents.writers import writer_agent, writer_sends
from newsroom.deps import Deps
from newsroom.schemas import Gate
from newsroom.state import LaunchState

RESEARCHERS = ["docs_research", "policy_research", "use_case_research"]


def route_after_intake(state: LaunchState) -> str:
    return "ask_data_team" if any(q.answer is None for q in state.get("open_questions", [])) else "recall"


def route_after_gate_1(state: LaunchState):
    last = state["approvals"][-1]
    return "audience" if last.gate == Gate.AUDIENCE and last.decision == "reject" else RESEARCHERS


def route_after_gate_2(state: LaunchState):
    last = state["approvals"][-1]
    if last.gate == Gate.PLAN and last.decision == "reject":
        return "planner"
    return writer_sends(state, [p.value for p in state["plan"].pieces])


def build_graph(deps: Deps, checkpointer: BaseCheckpointSaver | None = None):
    def bind(agent):
        return lambda state: agent(state, deps)

    graph = StateGraph(LaunchState)
    graph.add_node("intake", bind(intake_agent))
    graph.add_node("ask_data_team", bind(ask_data_team))
    graph.add_node("recall", bind(recall_agent))
    graph.add_node("capability", bind(capability_agent))
    graph.add_node("audience", bind(audience_agent))
    graph.add_node("gate_1", bind(gate_1_audience))
    graph.add_node("docs_research", bind(docs_research_agent))
    graph.add_node("policy_research", bind(policy_research_agent))
    graph.add_node("use_case_research", bind(use_case_research_agent))
    graph.add_node("planner", bind(planner_agent))
    graph.add_node("gate_2", bind(gate_2_plan))
    graph.add_node("write_piece", bind(writer_agent))
    graph.add_node("fact_check", bind(critic_agent))
    graph.add_node("prepare_publish", bind(prepare_publish))
    graph.add_node("gate_3", bind(gate_3_publish))
    graph.add_node("publish", bind(publish))
    graph.add_node("archive", bind(archive_agent))

    graph.add_edge(START, "intake")
    graph.add_conditional_edges("intake", route_after_intake, ["ask_data_team", "recall"])
    graph.add_edge("ask_data_team", "recall")
    graph.add_edge("recall", "capability")
    graph.add_edge("capability", "audience")
    graph.add_edge("audience", "gate_1")
    graph.add_conditional_edges("gate_1", route_after_gate_1, ["audience", *RESEARCHERS])
    for researcher in RESEARCHERS:
        graph.add_edge(researcher, "planner")
    graph.add_edge("planner", "gate_2")
    graph.add_conditional_edges("gate_2", route_after_gate_2, ["planner", "write_piece"])
    graph.add_edge("write_piece", "fact_check")
    graph.add_conditional_edges("fact_check", route_after_critic, ["write_piece", "prepare_publish"])
    graph.add_edge("prepare_publish", "gate_3")
    graph.add_conditional_edges("gate_3", route_after_gate_3, ["write_piece", "publish"])
    graph.add_edge("publish", "archive")
    graph.add_edge("archive", END)
    return graph.compile(checkpointer=checkpointer)
