from time import perf_counter

from backend.agents.script_improver import ScriptImproverAgent
from backend.models.script_input import ScriptInput
from backend.models.script_analysis import ScriptAnalysis
from backend.models.script_improvement import ScriptImprovement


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

    # Use a fixed Analyzer result.
    analysis = ScriptAnalysis(
        hook=2,
        clarity=4,
        engagement=3,
        tone=3,
        originality=2,

        strengths=[
            "Clear, step-by-step structure",
            "Concise and easy to understand",
            "Actionable tips that beginners can implement immediately"
        ],

        weaknesses=[
            "Weak opening hook",
            "Lacks energetic delivery and visual cues",
            "No personal touch or CTA to deepen connection",
            "Generic content that may blend in with many similar videos"
        ],

        suggestions=[
            "Start with a punchy hook to grab attention.",
            "Add a personal anecdote or quick demo.",
            "Use on-screen text to emphasize each tip.",
            "Include a brief call to action.",
            "Consider upbeat background music or sound effects."
        ]
    )

    improver = ScriptImproverAgent()

    start_time = perf_counter()

    result = improver.improve(script, analysis)

    elapsed_time = perf_counter() - start_time

    assert isinstance(result, ScriptImprovement)

    assert len(result.hook_options) == 3

    print("CreatorVoice AI - Script Improver Test")
    print("--------------------------------------")

    print("\nOriginal Script:")
    print(script.original_script)

    print("\nOriginal Average Score:", analysis.average_score())

    print("\nAlternative Hooks:")

    for index, hook in enumerate(result.hook_options, start=1):
        print(f"{index}. {hook}")

    print("\nImproved Script:")
    print(result.improved_script)

    print("\nChanges Made:")

    for change in result.changes_made:
        print(f"- {change}")

    print("\nExplanation:")
    print(result.explanation)

    print(f"\nExecution Time: {elapsed_time:.2f} seconds")

    print("\nTEST PASSED")


if __name__ == "__main__":
    main()