import json
import unittest
from unittest.mock import Mock, patch

from groq import BadRequestError
from httpx import Request, Response
from langchain_groq import ChatGroq
from langchain_core.runnables import RunnableLambda
from langchain_core.exceptions import OutputParserException
from pydantic import ValidationError

from backend.models.factual_review import FactualIssue, FactualReview
from backend.models.script_analysis import ScriptAnalysis
from backend.models.script_improvement import ScriptImprovement
from backend.models.script_input import ScriptInput
from backend.workflows.graph import build_workflow


class FactualReviewTests(unittest.TestCase):
    def setUp(self):
        self.script = ScriptInput(
            original_script=(
                "Hi everyone. Today I want to talk about three tips for creating better videos. "
                "First, use good lighting. Second, make sure your audio is clear. "
                "Third, post consistently. Thanks for watching."
            ),
            target_audience="Beginner creators",
            tone="Friendly",
            video_length=30,
            platform="TikTok",
        )
        self.analysis = ScriptAnalysis(
            hook=2, clarity=4, engagement=3, tone=2, originality=2,
            strengths=["Clear tips"],
            weaknesses=["Opening could be more direct"],
            suggestions=["Open with a question about lighting."],
        )
        self.improvement = ScriptImprovement(
            improved_script="Want better videos? Use good lighting, check your audio, and post consistently.",
            hook_options=["Want better videos?", "How's your lighting?", "Try these three video tips."],
            changes_made=["Opened with a question."],
            explanation="The question introduces the same three tips more directly.",
        )

    def run_workflow(self, issues=(), *, review_content=None, review_error=None):
        analyzer, improver, review_client = Mock(), Mock(), Mock()
        improver_input = []
        content = review_content
        if content is None:
            content = FactualReview(quality=self.analysis, issues=list(issues)).model_dump_json()
        review_client.create.return_value = {
            "choices": [{"message": {"role": "assistant", "content": content}, "finish_reason": "stop"}],
        }
        review_client.create.side_effect = review_error
        reviewer = ChatGroq(model="openai/gpt-oss-20b", api_key="offline-test", client=review_client)

        def improve(prompt):
            improver_input.append(prompt.to_string())
            return self.improvement

        analyzer.with_structured_output.return_value = RunnableLambda(lambda _: self.analysis)
        improver.with_structured_output.return_value = RunnableLambda(improve)
        with (
            patch("backend.agents.script_analyzer.get_llm", return_value=analyzer),
            patch("backend.agents.script_improver.get_llm", return_value=improver),
            patch("backend.factual_review.get_llm", return_value=reviewer),
        ):
            result = build_workflow().invoke({"script_input": self.script})

        analyzer.with_structured_output.assert_called_once_with(ScriptAnalysis)
        improver.with_structured_output.assert_called_once_with(ScriptImprovement)
        review_client.create.assert_called_once()
        request = review_client.create.call_args.kwargs
        self.assertNotIn("response_format", request)
        self.assertIn('"quality": {"hook": 3', request["messages"][0]["content"])
        self.assertNotIn("tool_choice", request)
        self.assertNotIn("tools", request)
        return result, improver_input[0], request["messages"][-1]["content"]

    def test_reported_fabrications_are_flagged_and_analyzer_claim_is_filtered(self):
        fabricated_suggestion = "Did you know 80% of viral videos start with great lighting?"
        self.analysis.suggestions.append(fabricated_suggestion)
        self.improvement.improved_script = (
            "I once filmed a clip in my bedroom with no lights and it looked like a horror movie—"
            "until I added a ring light. Post every week and your audience will grow."
        )
        self.improvement.hook_options[0] = "I started posting every Tuesday and Thursday, and my audience grew 30% in a month."
        self.improvement.changes_made.append("Added the claim that 80% of viral videos start with great lighting.")
        self.improvement.explanation = "The real experience makes the lighting tip relatable."

        result, improver_prompt, reviewer_prompt = self.run_workflow()
        self.assertNotIn(fabricated_suggestion, improver_prompt)
        self.assertIn(self.analysis.suggestions[0], improver_prompt)
        self.assertIn(fabricated_suggestion, reviewer_prompt)
        self.assertIn(self.improvement.model_dump_json(), reviewer_prompt)
        issue_locations = {(issue.field, issue.category) for issue in result["factual_issues"]}
        self.assertEqual(issue_locations, {
            ("analysis.suggestions[1]", "statistic"),
            ("improvement.improved_script", "personal_experience"),
            ("improvement.improved_script", "guarantee"),
            ("improvement.hook_options[0]", "personal_experience"),
            ("improvement.hook_options[0]", "statistic"),
            ("improvement.hook_options[0]", "unverified_result"),
            ("improvement.changes_made[1]", "statistic"),
            ("improvement.explanation", "personal_experience"),
        })
        self.assertEqual(result["analysis"], self.analysis)
        self.assertEqual(len(result["improvement"].hook_options), 3)

    def test_general_advice_hypothetical_and_source_anecdote_are_retained(self):
        anecdote = "I once filmed a video by the window."
        self.script.original_script += f" {anecdote}"
        demonstration = "Imagine filming the same shot with and without a lamp."
        hypothetical = "Imagine I swapped my phone mic for a lav for this demo."
        sourced_suggestion = f'Include a personal anecdote: "{anecdote}"'
        self.analysis.suggestions.extend([demonstration, hypothetical, anecdote, sourced_suggestion])
        self.improvement.improved_script += f" {demonstration} {hypothetical} {anecdote}"

        result, improver_prompt, reviewer_prompt = self.run_workflow()
        self.assertEqual(result["workflow_status"], "complete")
        self.assertIsNone(result["error"])
        self.assertEqual(result["review_status"], "complete")
        self.assertIsNone(result["review_error"])
        self.assertEqual(result["factual_issues"], [])
        self.assertEqual(result["script_input"], self.script)
        self.assertEqual(result["improvement"], self.improvement)
        self.assertEqual(result["final_analysis"], self.analysis)
        self.assertIn(demonstration, improver_prompt)
        self.assertIn(hypothetical, improver_prompt)
        self.assertIn(json.dumps(anecdote), improver_prompt)
        self.assertIn(json.dumps(sourced_suggestion), improver_prompt)
        self.assertIn(json.dumps(self.script.original_script), reviewer_prompt)

    def test_semantic_review_flags_are_returned_with_location(self):
        self.improvement.improved_script = "Skip lighting and focus on editing."
        self.improvement.hook_options[0] = "This microphone eliminates background noise."
        self.improvement.explanation = "The creator has won a major filming award."
        issues = [
            FactualIssue(field=field, category=category, evidence=evidence, reason=reason)
            for field, category, evidence, reason in [
                ("improvement.improved_script", "message_change", self.improvement.improved_script,
                 "Reverses lighting advice and drops the other tips."),
                ("improvement.hook_options[0]", "unsupported_claim", self.improvement.hook_options[0],
                 "The original does not mention a microphone or its performance."),
                ("improvement.explanation", "unverified_result", self.improvement.explanation,
                 "The original does not mention an award."),
            ]
        ]
        result, _, _ = self.run_workflow(issues)
        self.assertEqual(result["workflow_status"], "complete")
        self.assertEqual(result["factual_issues"], issues)
        self.assertEqual(result["improvement"], self.improvement)

    def assert_partial_review(self, result):
        self.assertEqual(result["workflow_status"], "partial")
        self.assertEqual(result["error"]["node"], "evaluation")
        self.assertEqual(result["review_status"], "unavailable")
        self.assertEqual(result["analysis"], self.analysis)
        self.assertEqual(result["improvement"], self.improvement)
        self.assertIsNone(result["factual_issues"])
        self.assertIsNone(result["final_analysis"])

    def test_provider_rejection_preserves_drafts_and_marks_review_unavailable(self):
        for code in ("tool_use_failed", "json_validate_failed"):
            with self.subTest(code=code):
                provider_error = BadRequestError(
                    "The evaluator response was rejected",
                    response=Response(
                        400,
                        request=Request("POST", "https://api.groq.com/openai/v1/chat/completions"),
                        headers={"x-request-id": "req_test"},
                    ),
                    body={"error": {"code": code, "failed_generation": "private draft"}},
                )
                result, _, _ = self.run_workflow(review_error=provider_error)
                self.assert_partial_review(result)
                self.assertEqual(
                    result["review_error"],
                    f"BadRequestError (HTTP 400) [{code}], request ID req_test",
                )

    def test_recent_claims_remain_flagged_when_review_is_unavailable(self):
        suggestion = "Add a personal anecdote or a quick demo."
        self.analysis.suggestions.append(suggestion)
        claims = [
            ("I used a cheap ring light and the difference was instant!", "personal_experience"),
            ("I swapped my phone mic for a lav.", "personal_experience"),
            ("I set a reminder and now my audience knows when to expect fresh content.", "personal_experience"),
            ("My engagement shot up.", "unverified_result"),
            ("Watch your engagement grow!", "guarantee"),
        ]
        self.improvement.improved_script = " ".join(claim for claim, _ in claims)
        result, improver_prompt, _ = self.run_workflow(review_content='{"quality": invalid}')
        self.assert_partial_review(result)
        self.assertNotIn(suggestion, improver_prompt)
        self.assertIn("Use a quick demo.", improver_prompt)
        self.assertEqual(
            {(issue.evidence, issue.category) for issue in result["deterministic_issues"]},
            {*claims, (suggestion, "personal_experience")},
        )

    def test_invalid_json_is_an_unavailable_review(self):
        result, _, _ = self.run_workflow(review_content='{"quality": invalid}')
        self.assert_partial_review(result)
        self.assertEqual(
            result["review_error"],
            "ValidationError (response failed Pydantic validation): response [json_invalid]",
        )

    def test_truncated_json_is_an_unavailable_review(self):
        review = FactualReview(quality=self.analysis, issues=[])
        # Removing only the final brace leaves every required field present.
        result, _, _ = self.run_workflow(review_content=review.model_dump_json()[:-1])
        self.assert_partial_review(result)
        self.assertEqual(
            result["review_error"],
            "ValidationError (response failed Pydantic validation): response [json_invalid]",
        )

    def test_schema_invalid_json_is_an_unavailable_review(self):
        for hook, code in ((8, "less_than_equal"), ("private evaluator content", "int_type")):
            with self.subTest(hook=hook):
                quality = {**self.analysis.model_dump(), "hook": hook}
                result, _, _ = self.run_workflow(review_content=json.dumps({
                    "quality": quality,
                    "issues": [],
                }))
                self.assert_partial_review(result)
                self.assertEqual(
                    result["review_error"],
                    f"ValidationError (response failed Pydantic validation): quality.hook [{code}]",
                )

    def test_personal_experience_variants_preserve_verbatim_evidence(self):
        variants = ("I’ve tried", "I've tried", "I have tried", "I tried")
        for opening in variants:
            with self.subTest(opening=opening):
                claim = f"{opening} these tricks myself and see the difference."
                self.improvement.improved_script = claim
                result, _, _ = self.run_workflow(review_content='{"quality": invalid}')
                self.assert_partial_review(result)
                self.assertEqual(
                    [(issue.field, issue.category, issue.evidence)
                     for issue in result["deterministic_issues"]],
                    [("improvement.improved_script", "personal_experience", claim)],
                )

    def test_source_apostrophe_variant_and_hypothetical_are_retained(self):
        self.script.original_script += " I've tried these tricks myself and see the difference."
        self.improvement.improved_script = (
            "I’ve tried these tricks myself and see the difference. "
            "Imagine I've tried both setups for this demo."
        )
        result, _, _ = self.run_workflow()
        self.assertEqual(result["workflow_status"], "complete")
        self.assertEqual(result["factual_issues"], [])
        self.assertEqual(result["improvement"], self.improvement)

    def test_creative_framing_preserves_fiction_parody_and_hypotheticals(self):
        self.improvement.improved_script = (
            "In this fictional sketch, I tried filming by candlelight. "
            "Fictional character Nova: I’ve tried filming with a moonbeam! "
            "Imagine a parody ad promising a 100% chance of going viral. "
            "Imagine I tried both lighting setups for this demo."
        )
        result, _, _ = self.run_workflow()
        self.assertEqual(result["workflow_status"], "complete")
        self.assertEqual(result["factual_issues"], [])
        self.assertEqual(result["improvement"], self.improvement)

    def test_fictional_framing_does_not_exempt_separate_real_claims(self):
        self.improvement.improved_script = (
            "Fictional narration: I once filmed on Mars; "
            "I’ve tried this mic myself. "
            "Parody ad: Our lamp guarantees a 100% chance of fame, "
            "but in real life your audience will grow."
        )
        result, _, _ = self.run_workflow()
        self.assertEqual(result["workflow_status"], "complete")
        self.assertEqual(
            [(issue.category, issue.evidence) for issue in result["factual_issues"]],
            [
                ("personal_experience", "I’ve tried this mic myself."),
                ("guarantee", "in real life your audience will grow."),
            ],
        )
        self.assertEqual(result["improvement"], self.improvement)
        self.assertEqual(result["final_analysis"], self.analysis)

    def test_filter_preserves_separate_creative_alternatives(self):
        self.analysis.suggestions = [
            "Add a personal anecdote or show a quick demo.",
            "Include a personal story or try a fictional sketch.",
            "Open with a fictional sketch about a talking lamp.",
            "Share a personal experience or guarantee your audience will grow.",
        ]
        result, improver_prompt, _ = self.run_workflow()
        self.assertIn("Use a quick demo.", improver_prompt)
        self.assertIn("Use a fictional sketch.", improver_prompt)
        self.assertIn(self.analysis.suggestions[2], improver_prompt)
        self.assertNotIn("guarantee your audience will grow", improver_prompt)
        self.assertNotIn("personal anecdote", improver_prompt)
        self.assertEqual(result["analysis"], self.analysis)

    def test_hook_count_is_enforced(self):
        for count in (2, 4):
            with self.subTest(count=count), self.assertRaises(ValidationError):
                ScriptImprovement.model_validate({
                    **self.improvement.model_dump(), "hook_options": ["Hook"] * count,
                })



class WorkflowFailureTests(unittest.TestCase):

    def setUp(self):
        """Prepare valid input and analysis for offline testing."""

        self.script = ScriptInput(
            original_script=(
                "Use good lighting, clear audio, "
                "and post consistently to create better videos."
            ),
            target_audience="Beginner content creators",
            tone="Friendly and motivational",
            video_length=30,
            platform="TikTok"
        )

        self.analysis = ScriptAnalysis(
            hook=2,
            clarity=4,
            engagement=3,
            tone=4,
            originality=3,
            strengths=["Clear message"],
            weaknesses=["Weak opening hook"],
            suggestions=["Add an engaging question"]
        )

    def test_analyzer_failure_stops_workflow(self):
        """Verify that Analyzer failure stops subsequent nodes."""

        with (
            patch(
                "backend.workflows.nodes.ScriptAnalyzerAgent"
            ) as analyzer,
            patch(
                "backend.workflows.nodes.ScriptImproverAgent"
            ) as improver,
            patch(
                "backend.workflows.nodes.review_script"
            ) as evaluator
        ):
            analyzer.return_value.analyze.side_effect = (
                OutputParserException("Simulated analyzer failure")
            )

            workflow = build_workflow()

            result = workflow.invoke({
                "script_input": self.script
            })

            self.assertEqual(result["workflow_status"], "failed")
            self.assertEqual(result["error"]["node"], "analyzer")
            self.assertNotIn("analysis", result)
            self.assertNotIn("improvement", result)
            self.assertEqual(result["script_input"], self.script)

            analyzer.return_value.analyze.assert_called_once()
            improver.assert_not_called()
            evaluator.assert_not_called()

    def test_improver_failure_preserves_analysis(self):
        """Verify that Improver failure preserves Analyzer results."""

        with (
            patch(
                "backend.workflows.nodes.ScriptAnalyzerAgent"
            ) as analyzer,
            patch(
                "backend.workflows.nodes.ScriptImproverAgent"
            ) as improver,
            patch(
                "backend.workflows.nodes.review_script"
            ) as evaluator
        ):
            analyzer.return_value.analyze.return_value = self.analysis

            improver.return_value.improve.side_effect = (
                OutputParserException("Simulated improver failure")
            )

            workflow = build_workflow()

            result = workflow.invoke({
                "script_input": self.script
            })

            self.assertEqual(result["workflow_status"], "partial")
            self.assertEqual(result["error"]["node"], "improver")
            self.assertEqual(result["analysis"], self.analysis)
            self.assertNotIn("improvement", result)

            analyzer.return_value.analyze.assert_called_once()
            improver.return_value.improve.assert_called_once()
            evaluator.assert_not_called()


if __name__ == "__main__":
    unittest.main()
