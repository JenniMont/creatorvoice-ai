from time import perf_counter

from backend.agents.script_analyzer import ScriptAnalyzerAgent
from backend.models.script_input import ScriptInput
from backend.models.script_analysis import ScriptAnalysis


def main():

    script = ScriptInput(
        original_script=(
            "Hi everyone. Today I want to talk about "
            "three tips for creating better videos. "
            "First, use good lighting. "
            "Second, make sure your audio is clear. "
            "Third, post consistently. "
            "Thanks for watching."
        ),
        target_audience="Beginner content creators",
        tone="Friendly and motivational",
        video_length=30,
        platform="TikTok"
    )

    analyzer = ScriptAnalyzerAgent()

    start_time = perf_counter()

    result = analyzer.analyze(script)

    elapsed_time = perf_counter() - start_time

    assert isinstance(result, ScriptAnalysis)

    print("CreatorVoice AI - Script Analyzer Test")
    print("--------------------------------------")

    print("\nOriginal Script:")
    print(script.original_script)

    print("\nAnalysis Results:")
    print(result.model_dump_json(indent=2))

    print("\nAverage Score:", result.average_score())
    print(f"Execution Time: {elapsed_time:.2f} seconds")

    print("\nTEST PASSED")


if __name__ == "__main__":
    main()