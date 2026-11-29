from backend.workflows.state import CreatorVoiceState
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

    state: CreatorVoiceState = {
        "script_input": script
    }

    print("CreatorVoice AI - Shared State Test")
    print("-----------------------------------")

    print("\nSTEP 1 - Initial State")
    print("State keys:", list(state.keys()))

    # Simulate Analyzer results
    analysis = ScriptAnalysis(
        hook=2,
        clarity=4,
        engagement=3,
        tone=3,
        originality=2,
        strengths=["Clear structure"],
        weaknesses=["Weak opening hook"],
        suggestions=["Start with an engaging question"]
    )

    state["analysis"] = analysis
    state["analyzer_time"] = 0.88

    print("\nSTEP 2 - After Analyzer")
    print("State keys:", list(state.keys()))
    print("Average score:", state["analysis"].average_score())

    # Simulate Improver results
    improvement = ScriptImprovement(
        hook_options=[
            "Want to create better videos?",
            "Three simple tips to improve your content!",
            "Ready to level up your videos?"
        ],
        improved_script=(
            "Want to create better videos? "
            "Start with good lighting, clear audio, "
            "and a consistent posting schedule. "
            "Which tip will you try first?"
        ),
        changes_made=[
            "Improved the opening hook",
            "Added a call to action"
        ],
        explanation=(
            "The improved script is more engaging "
            "while preserving the original message."
        )
    )

    state["improvement"] = improvement
    state["improver_time"] = 1.59

    print("\nSTEP 3 - After Improver")
    print("State keys:", list(state.keys()))

    assert isinstance(state["script_input"], ScriptInput)
    assert isinstance(state["analysis"], ScriptAnalysis)
    assert isinstance(state["improvement"], ScriptImprovement)

    print("\nFINAL STATE RESULTS")
    print("Original score:", state["analysis"].average_score())
    print("Improved script:", state["improvement"].improved_script)
    print("Alternative hooks:", len(state["improvement"].hook_options))

    total_time = (
        state["analyzer_time"] + state["improver_time"]
    )

    print(f"Simulated execution time: {total_time:.2f} seconds")

    print("\nTEST PASSED")


if __name__ == "__main__":
    main()