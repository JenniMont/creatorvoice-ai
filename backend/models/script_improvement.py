from pydantic import BaseModel, Field, ConfigDict


class ScriptImprovement(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    hook_options: list[str] = Field(
        min_length=3,
        max_length=3,
        description="Three alternative hooks for the video"
    )

    improved_script: str = Field(
        min_length=1,
        description="Improved version of the original script"
    )

    changes_made: list[str] = Field(
        min_length=1,
        description="List of changes made to the script"
    )

    explanation: str = Field(
        min_length=1,
        description="Explanation of the improvements"
    )