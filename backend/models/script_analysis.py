from pydantic import BaseModel, Field


class ScriptAnalysis(BaseModel):

    hook: int = Field(
        ge=1, le=5,
        description="Effectiveness of the opening hook"
    )

    clarity: int = Field(
        ge=1, le=5,
        description="Clarity of the script"
    )

    engagement: int = Field(
        ge=1, le=5,
        description="Ability to engage the audience"
    )

    tone: int = Field(
        ge=1, le=5,
        description="Alignment with the desired tone"
    )

    originality: int = Field(
        ge=1, le=5,
        description="Perceived creativity of the script"
    )

    strengths: list[str] = Field(
        min_length=1,
        description="Main strengths of the script"
    )

    weaknesses: list[str] = Field(
        description="Areas that need improvement"
    )

    suggestions: list[str] = Field(
        description="Suggestions to improve the script"
    )

    def average_score(self) -> float:
        """Calculate the average evaluation score."""

        scores = [
            self.hook,
            self.clarity,
            self.engagement,
            self.tone,
            self.originality
        ]

        # Calculate the average locally to avoid another LLM call.
        return round(sum(scores) / len(scores), 2)