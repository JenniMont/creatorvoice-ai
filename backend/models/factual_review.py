from typing import Literal

from pydantic import BaseModel, Field

from backend.models.script_analysis import ScriptAnalysis


IssueCategory = Literal[
    "personal_experience",
    "statistic",
    "unsupported_claim",
    "unverified_result",
    "guarantee",
    "message_change",
]


class FactualIssue(BaseModel):
    field: str = Field(
        description="Field path, with zero-based indices for list items, such as improvement.hook_options[0]"
    )
    category: IssueCategory
    evidence: str = Field(min_length=1, description="Short excerpt from the affected field")
    reason: str = Field(min_length=1, description="Why the original does not support this content")


class FactualReview(BaseModel):
    quality: ScriptAnalysis = Field(description="Quality assessment of the improved script")
    issues: list[FactualIssue] = Field(description="Potential inconsistencies requiring human review")
