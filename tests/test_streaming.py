import json
import unittest
from collections import deque
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from threading import Barrier
from unittest.mock import patch

from fastapi import HTTPException
from fastapi.testclient import TestClient
from langchain_core.exceptions import OutputParserException

from backend.main import app, check_analysis_rate_limit, workflow
from backend.models.factual_review import FactualReview
from backend.models.script_analysis import ScriptAnalysis
from backend.models.script_improvement import ScriptImprovement


class WorkflowStreamingTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch("backend.main.analysis_requests", deque()))
        self.enterContext(patch("backend.main.ANALYSIS_REQUESTS_PER_MINUTE", 10))
        self.client = TestClient(app)
        self.payload = {
            "original_script": "Use good lighting and record clear audio.",
            "target_audience": "Beginner creators",
            "tone": "Friendly",
            "platform": "TikTok",
            "video_length": 30,
        }
        self.analysis = ScriptAnalysis(
            hook=3, clarity=4, engagement=3, tone=4, originality=3,
            strengths=["Clear tips"], weaknesses=[], suggestions=[],
        )
        self.improvement = ScriptImprovement(
            improved_script="I’ve tried these tricks myself.\nUse good lighting and record clear audio.",
            hook_options=["Try this.", "Start here.", "Ready to record?"],
            changes_made=["Added a short opening."],
            explanation="The opening introduces the tips.",
        )

    @contextmanager
    def mocked_stages(self, failure=None, unexpected=False):
        with (
            patch("backend.workflows.nodes.ScriptAnalyzerAgent") as analyzer,
            patch("backend.workflows.nodes.ScriptImproverAgent") as improver,
            patch("backend.workflows.nodes.review_script") as review,
        ):
            analyze = analyzer.return_value.analyze
            improve = improver.return_value.improve
            analyze.return_value = self.analysis
            improve.return_value = self.improvement
            review.return_value = FactualReview(quality=self.analysis, issues=[])
            stages = {"analyzer": analyze, "improver": improve, "evaluation": review}
            if failure:
                error_type = RuntimeError if unexpected else OutputParserException
                stages[failure].side_effect = error_type("private provider diagnostic")
            yield stages

    def read_events(self):
        with self.client.stream("POST", "/api/analyze/stream", json=self.payload) as response:
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.headers["content-type"], "application/x-ndjson")
            return [json.loads(line) for line in response.iter_lines()]

    def assert_stage_events(self, events, expected):
        self.assertEqual(events[:-1], [
            {"type": "stage", "stage": stage, "status": status}
            for stage, status in expected
        ])

    def test_success_runs_each_stage_once_and_returns_standard_response_shape(self):
        with self.mocked_stages() as stages:
            events = self.read_events()

        self.assert_stage_events(events, [
            ("analyzer", "started"), ("analyzer", "completed"),
            ("improver", "started"), ("improver", "completed"),
            ("evaluation", "started"), ("evaluation", "completed"),
        ])
        for stage in stages.values():
            stage.assert_called_once()

        self.assertEqual(events[-1]["type"], "result")
        result = events[-1]["result"]
        self.assertEqual(result["workflow_status"], "complete")
        self.assertEqual(result["review_status"], "complete")
        self.assertEqual(result["improvement"], self.improvement.model_dump())

        with self.mocked_stages():
            standard = self.client.post("/api/analyze", json=self.payload)
        self.assertEqual(standard.status_code, 200)
        self.assertEqual(result.keys(), standard.json().keys())
        self.assertEqual(
            {key: value for key, value in result.items() if not key.endswith("_time")},
            {key: value for key, value in standard.json().items() if not key.endswith("_time")},
        )

    def test_handled_failures_emit_failed_stages_and_preserve_partial_results(self):
        stage_names = ("analyzer", "improver", "evaluation")
        for index, failed_stage in enumerate(stage_names):
            with self.subTest(stage=failed_stage), self.mocked_stages(failed_stage) as stages:
                events = self.read_events()
                expected = []
                for stage in stage_names[:index]:
                    expected.extend([(stage, "started"), (stage, "completed")])
                expected.extend([(failed_stage, "started"), (failed_stage, "failed")])
                self.assert_stage_events(events, expected)
                self.assertEqual(events[-1]["type"], "result")
                result = events[-1]["result"]
                self.assertEqual(result["workflow_status"], "partial" if index else "failed")
                self.assertEqual(result["error"]["node"], failed_stage)
                self.assertNotIn("private provider diagnostic", json.dumps(events))
                for stage in stage_names[:index + 1]:
                    stages[stage].assert_called_once()
                for stage in stage_names[index + 1:]:
                    stages[stage].assert_not_called()
                if index > 0:
                    self.assertEqual(result["analysis"], self.analysis.model_dump())
                if failed_stage == "evaluation":
                    self.assertEqual(result["improvement"], self.improvement.model_dump())
                    self.assertEqual(result["review_status"], "unavailable")
                    self.assertIsNone(result["factual_issues"])
                    self.assertEqual(result["deterministic_issues"][0]["category"], "personal_experience")

    def test_unexpected_failure_ends_with_public_stream_error(self):
        with self.mocked_stages("analyzer", unexpected=True) as stages:
            with self.assertLogs("backend.main", level="ERROR") as logs:
                events = self.read_events()
        self.assert_stage_events(events, [("analyzer", "started"), ("analyzer", "failed")])
        self.assertEqual(events[-1], {"type": "error", "code": "stream_failed"})
        self.assertNotIn("private provider diagnostic", " ".join(logs.output))
        stages["improver"].assert_not_called()

    def test_invalid_input_returns_422_before_starting_graph(self):
        with patch.object(workflow, "stream") as stream:
            response = self.client.post("/api/analyze/stream", json={**self.payload, "original_script": ""})
        self.assertEqual(response.status_code, 422)
        stream.assert_not_called()


    def test_shared_rate_limit_expires_and_rejects_before_streaming(self):
        origin = {"Origin": "http://localhost:5173"}
        with (
            patch("backend.main.ANALYSIS_REQUESTS_PER_MINUTE", 2),
            patch("backend.main.monotonic", return_value=100) as clock,
            self.mocked_stages() as stages,
        ):
            self.assertEqual(self.client.post("/api/analyze", json=self.payload).status_code, 200)
            self.assertEqual(self.read_events()[-1]["result"]["workflow_status"], "complete")
            clock.return_value = 115.25

            for path in ("/api/analyze", "/api/analyze/stream"):
                rejected = self.client.post(path, json=self.payload, headers=origin)
                self.assertEqual(rejected.status_code, 429)
                self.assertEqual(rejected.headers["Retry-After"], "45")
                self.assertIn("Retry-After", rejected.headers["Access-Control-Expose-Headers"])
                self.assertIn("Please try again", rejected.json()["detail"])

            self.assertEqual(stages["analyzer"].call_count, 2)
            self.assertEqual(self.client.get("/health").status_code, 200)
            self.assertEqual(
                self.client.post("/api/analyze/stream", json={}).status_code, 422,
            )
            clock.return_value = 160
            self.assertEqual(self.read_events()[-1]["type"], "result")
            self.assertEqual(stages["analyzer"].call_count, 3)

    def test_concurrent_admissions_respect_the_global_limit(self):
        requests = 8
        concurrent = Barrier(requests)

        def admit():
            concurrent.wait(timeout=5)
            try:
                check_analysis_rate_limit()
            except HTTPException as error:
                return error.status_code
            return 200

        with (
            patch("backend.main.ANALYSIS_REQUESTS_PER_MINUTE", 2),
            ThreadPoolExecutor(max_workers=requests) as pool,
        ):
            statuses = list(pool.map(lambda _: admit(), range(requests)))

        self.assertCountEqual(statuses, [200] * 2 + [429] * 6)
