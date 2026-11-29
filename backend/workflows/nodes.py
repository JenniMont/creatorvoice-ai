
from time import perf_counter
from pydantic import ValidationError

from groq import APIError, APIStatusError
from langchain_core.exceptions import OutputParserException

from backend.agents.script_analyzer import ScriptAnalyzerAgent
from backend.agents.script_improver import ScriptImproverAgent
from backend.factual_review import collect_deterministic_issues, review_script
from backend.workflows.state import CreatorVoiceState


def analyzer_node(state: CreatorVoiceState) -> dict:
    """Analyze the original script and update the shared state."""

    script = state["script_input"]
    start_time = perf_counter()

    try:
        analyzer = ScriptAnalyzerAgent()
        analysis = analyzer.analyze(script)

    except (APIError, OutputParserException, ValidationError) as error:

        return {
            "workflow_status": "failed",
            "error": {
                "node": "analyzer",
                "error_type": type(error).__name__,
                "message": "Unable to analyze the script."
            },
            "analyzer_time": perf_counter() - start_time
        }

    return {
        "analysis": analysis,
        "analyzer_time": perf_counter() - start_time,
        "workflow_status": "running",
        "error": None
    }


def improver_node(state: CreatorVoiceState) -> dict:
    """Improve the original script using the analyzer results."""

    script = state["script_input"]
    analysis = state["analysis"]
    start_time = perf_counter()

    try:
        improver = ScriptImproverAgent()
        improvement = improver.improve(script, analysis)

    except (APIError, OutputParserException, ValidationError) as error:

        return {
            "workflow_status": "partial",
            "error": {
                "node": "improver",
                "error_type": type(error).__name__,
                "message": "Unable to improve the script."
            },
            "improver_time": perf_counter() - start_time
        }

    return {
        "improvement": improvement,
        "improver_time": perf_counter() - start_time,
        "workflow_status": "running",
        "error": None
    }


def evaluation_node(state: CreatorVoiceState) -> dict:
    """Review source consistency and script quality in one request."""

    start_time = perf_counter()

    script = state["script_input"]
    analysis = state["analysis"]
    improvement = state["improvement"]
    deterministic_issues = collect_deterministic_issues(script, analysis, improvement)

    try:
        review = review_script(
            script, analysis, improvement, deterministic_issues=deterministic_issues
        )

    except (APIError, OutputParserException, ValidationError) as error:

        diagnostic = type(error).__name__

        if isinstance(error, APIStatusError):
            diagnostic += f" (HTTP {error.status_code})"

            # Groq may embed generated text in the error body.
            # Keep only metadata.
            body = error.body
            details = body.get("error", body) if isinstance(body, dict) else {}
            code = details.get("code") if isinstance(details, dict) else None

            if isinstance(code, str):
                diagnostic += f" [{code}]"

            request_id = error.response.headers.get("x-request-id")

            if request_id:
                diagnostic += f", request ID {request_id}"

        elif isinstance(error, OutputParserException):
            diagnostic += " (response failed factual review parsing or validation)"

        elif isinstance(error, ValidationError):
            details = error.errors(include_input=False, include_context=False, include_url=False)
            # Report schema locations and error codes only. Messages can contain response text.
            failures = []
            for detail in details[:3]:
                path = ".".join(str(part) for part in detail["loc"]) or "response"
                failures.append(f"{path} [{detail['type']}]")
            remaining = len(details) - len(failures)
            if remaining:
                failures.append(f"{remaining} more")
            diagnostic += " (response failed Pydantic validation): " + ", ".join(failures)

        return {
            "review_status": "unavailable",
            "review_error": diagnostic,
            "final_analysis": None,
            "factual_issues": None,
            "deterministic_issues": deterministic_issues,
            "evaluation_time": perf_counter() - start_time,
            "workflow_status": "partial",
            "error": {
                "node": "evaluation",
                "error_type": type(error).__name__,
                "message": "Unable to complete the final evaluation."
            }
        }

    return {
        "review_status": "complete",
        "review_error": None,
        "final_analysis": review.quality,
        "factual_issues": review.issues,
        "deterministic_issues": None,
        "evaluation_time": perf_counter() - start_time,
        "workflow_status": "complete",
        "error": None
    }
