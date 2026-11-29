
from time import perf_counter

from backend.workflows.graph import build_workflow
from backend.workflows.state import CreatorVoiceState
from backend.models.script_input import ScriptInput
from backend.models.script_analysis import ScriptAnalysis
from backend.models.script_improvement import ScriptImprovement


def main():

    script = ScriptInput(
        original_script=(
            "Today I want to show you this everyday tote bag. "
            "It has two compartments, a zipper closure, "
            "and adjustable straps. It costs $35 and comes "
            "in black and beige."
        ),
        target_audience="Women looking for everyday accessories",
        tone="Friendly and persuasive",
        video_length=30,
        platform="TikTok"
    )

    initial_state: CreatorVoiceState = {
        "script_input": script,
        "workflow_status": "running"
    }

    workflow = build_workflow()

    print("CreatorVoice AI - Multi-Agent Workflow Test")
    print("------------------------------------------")

    print("\nOriginal Script:")
    print(script.original_script)

    print("\nExecuting workflow...")

    start_time = perf_counter()

    final_state = workflow.invoke(initial_state)

    total_time = perf_counter() - start_time

    status = final_state["workflow_status"]
    error = final_state.get("error")
    analysis = final_state.get("analysis")
    improvement = final_state.get("improvement")

    # Verify that the original input was preserved
    assert final_state["script_input"] == script
    assert status in ("complete", "partial", "failed")

    print("\nWORKFLOW STATUS")
    print("---------------")
    print(f"Status: {status.upper()}")

    if error is not None:
        print(f"Failed Node: {error['node']}")
        print(f"Error Type: {error['error_type']}")
        print(f"Message: {error['message']}")

    if analysis is not None:

        assert isinstance(analysis, ScriptAnalysis)

        print("\nANALYZER RESULTS")
        print("----------------")

        print(analysis.model_dump_json(indent=2))

        print("\nOriginal Average Score:",
              analysis.average_score())

    if improvement is not None:

        assert isinstance(improvement, ScriptImprovement)
        assert len(improvement.hook_options) == 3

        print("\nIMPROVER RESULTS")
        print("----------------")

        print("\nAlternative Hooks:")

        for index, hook in enumerate(
            improvement.hook_options, start=1
        ):
            print(f"{index}. {hook}")

        print("\nImproved Script:")
        print(improvement.improved_script)

        print("\nChanges Made:")

        for change in improvement.changes_made:
            print(f"- {change}")

        print("\nExplanation:")
        print(improvement.explanation)

    review_status = final_state.get("review_status")

    if review_status == "complete":

        issues = final_state["factual_issues"]
        final_analysis = final_state["final_analysis"]

        assert issues is not None
        assert isinstance(final_analysis, ScriptAnalysis)
        assert isinstance(analysis, ScriptAnalysis)

        print("\nFACTUAL CONSISTENCY REVIEW")
        print("--------------------------")

        if issues:
            print("Review the following content before publishing:")

            for issue in issues:
                print(f"- {issue.field} ({issue.category}): {issue.evidence}")
                print(f"  {issue.reason}")

        else:
            print("The automated review found no issues.")

        original_score = analysis.average_score()
        improved_score = final_analysis.average_score()
        score_difference = improved_score - original_score

        print("\nQUALITY COMPARISON")
        print("------------------")

        print(f"Original Average Score: {original_score:.2f}/5")
        print(f"Improved Average Score: {improved_score:.2f}/5")
        print(f"Score Difference: {score_difference:+.2f}")

    elif review_status == "unavailable":

        assert final_state["final_analysis"] is None
        assert final_state["factual_issues"] is None

        print("\nFACTUAL CONSISTENCY REVIEW")
        print("--------------------------")

        print(f"Factual review unavailable: {final_state['review_error']}")
        print("Review the draft manually before publishing.")

        local_issues = final_state["deterministic_issues"]
        assert local_issues is not None
        if local_issues:
            print("Potential issues from local pattern checks:")
            for issue in local_issues:
                print(f"- {issue.field} ({issue.category}): {issue.evidence}")
                print(f"  {issue.reason}")

    print("\nPERFORMANCE METRICS")
    print("-------------------")

    if "analyzer_time" in final_state:
        print(
            f"Analyzer Time: "
            f"{final_state['analyzer_time']:.2f} seconds"
        )

    if "improver_time" in final_state:
        print(
            f"Improver Time: "
            f"{final_state['improver_time']:.2f} seconds"
        )

    if "evaluation_time" in final_state:
        print(
            f"Evaluation Time: "
            f"{final_state['evaluation_time']:.2f} seconds"
        )

    print(f"Total Workflow Time: {total_time:.2f} seconds")

    print("\nFinal State Keys:")
    print(list(final_state.keys()))

    print("\nWorkflow Diagram:")
    print(workflow.get_graph().draw_mermaid())

    # Verify the final workflow status
    if status == "complete":

        assert error is None
        assert isinstance(analysis, ScriptAnalysis)
        assert isinstance(improvement, ScriptImprovement)
        assert review_status == "complete"

        print("\nTEST PASSED")

    elif status == "partial":

        assert error is not None
        assert isinstance(analysis, ScriptAnalysis)

        if error["node"] == "improver":
            assert improvement is None
            assert review_status is None

        elif error["node"] == "evaluation":
            assert isinstance(improvement, ScriptImprovement)
            assert review_status == "unavailable"

        else:
            raise AssertionError("Unexpected partial workflow state.")

        raise SystemExit(
            "\nTEST INCOMPLETE: Partial results preserved."
        )

    else:

        assert error is not None
        assert error["node"] == "analyzer"
        assert analysis is None
        assert improvement is None
        assert review_status is None

        raise SystemExit(
            "\nTEST FAILED: Workflow stopped safely."
        )


if __name__ == "__main__":
    main()
