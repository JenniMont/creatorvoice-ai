from pydantic import BaseModel, Field, ConfigDict


class ScriptInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    original_script: str = Field(
        min_length=10,
        max_length=10000,
        description="Original script provided by the user"
    )

    target_audience: str = Field(
        min_length=1,
        description="Target audience for the video"
    )

    tone: str = Field(
        min_length=1,
        description="Desired tone of the script"
    )

    video_length: int = Field(
        ge=15,
        le=180,
        description="Desired video duration in seconds"
    )

    platform: str = Field(
        min_length=1,
        description="Target social media platform"
    )