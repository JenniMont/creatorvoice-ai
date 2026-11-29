
from langgraph.graph import StateGraph, START, END

from backend.workflows.state import CreatorVoiceState
from backend.workflows.nodes import (
    analyzer_node,
    improver_node,
    evaluation_node
)


def route_after_analyzer(state: CreatorVoiceState) -> str:
    """Stop if the Analyzer failed. Otherwise, run the Improver."""

    if state.get("workflow_status") == "failed":
        return END

    return "improver"


def route_after_improver(state: CreatorVoiceState) -> str:
    """Skip evaluation if the Improver failed and only the analysis is available."""

    if state.get("workflow_status") == "partial":
        return END

    return "evaluation"


def build_workflow():
    """Build and compile the CreatorVoice AI workflow."""

    workflow = StateGraph(CreatorVoiceState)

    workflow.add_node("analyzer", analyzer_node)
    workflow.add_node("improver", improver_node)
    workflow.add_node("evaluation", evaluation_node)

    workflow.add_edge(START, "analyzer")

    # Conditional routing after Analyzer
    workflow.add_conditional_edges(
        "analyzer",
        route_after_analyzer,
        {
            "improver": "improver",
            END: END
        }
    )

    # Conditional routing after Improver
    workflow.add_conditional_edges(
        "improver",
        route_after_improver,
        {
            "evaluation": "evaluation",
            END: END
        }
    )

    workflow.add_edge("evaluation", END)

    return workflow.compile()
