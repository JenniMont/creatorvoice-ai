
from typing import Literal, NotRequired, TypedDict

from backend.models.factual_review import FactualIssue
from backend.models.script_input import ScriptInput
from backend.models.script_analysis import ScriptAnalysis
from backend.models.script_improvement import ScriptImprovement


class WorkflowError(TypedDict):
    """Structured information about a workflow failure."""

    node: Literal["analyzer", "improver", "evaluation"]
    error_type: str
    message: str


class CreatorVoiceState(TypedDict):

    script_input: ScriptInput

    analysis: NotRequired[ScriptAnalysis]

    improvement: NotRequired[ScriptImprovement]

    # Evaluation of the improved script
    review_status: NotRequired[Literal["complete", "unavailable"]]
    review_error: NotRequired[str | None]
    final_analysis: NotRequired[ScriptAnalysis | None]
    factual_issues: NotRequired[list[FactualIssue] | None]
    deterministic_issues: NotRequired[list[FactualIssue] | None]

    # Performance metrics
    analyzer_time: NotRequired[float]
    improver_time: NotRequired[float]
    evaluation_time: NotRequired[float]

    # Overall workflow status
    workflow_status: NotRequired[
        Literal["running", "complete", "partial", "failed"]
    ]

    error: NotRequired[WorkflowError | None]
