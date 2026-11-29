# CreatorVoice AI – Development Notes

This file documents the main problems found during development, the solutions that were implemented, and the current limitations of the application.

## Factual Integrity in the Two-Agent Workflow

During the initial integration tests, the Script Improver generated personal experiences, statistics, and promises that were not included in the original script.

These responses passed Pydantic validation because they followed the expected structure. However, Pydantic validates the structure and data types, not whether the generated information is true.

A final evaluation stage was added to review the quality of the improved script and check its consistency with the original content.

The original Analyzer response remains in the shared state, while the Improver receives filtered feedback to reduce unsupported suggestions.

A complete workflow uses three logical LLM calls:

- Script Analyzer
- Script Improver
- Final Evaluation

Early failures may skip later stages, and provider retries may increase the number of attempts.

There is no automatic revision loop. Factual warnings are displayed so the user can review the generated content before using it.

## Structured Output Challenges

The final evaluator had problems generating valid structured responses. Four different approaches were tested.

### 1. Function Calling

The initial implementation used ChatGroq's default structured output method.

This method worked for the Analyzer and Improver, but the final evaluator sometimes returned an HTTP 400 error:

`tool_use_failed`

This error occurred before the response reached local Pydantic validation.

### 2. Strict JSON Schema

The evaluator was updated to use strict JSON Schema.

The first tests were successful, but later requests returned another error:

`json_validate_failed`

GPT-OSS 20B supports strict JSON Schema, but the exact reason for these failures could not be identified.

### 3. JSON Object Mode

JSON Object Mode was tested as another option.

The offline tests passed, but only one out of three live tests completed successfully. The other two returned the same `json_validate_failed` error.

### 4. Plain Text and Pydantic Validation

The final approach requests a plain text response containing a JSON object. The evaluator prompt includes a JSON example and instructions about the required fields.

The response is validated locally using:

```python
FactualReview.model_validate_json(response.content, strict=True)
```

Three consecutive live tests completed successfully after this change.

This approach was selected for the final evaluator because it worked better during the integration tests. However, it does not guarantee that every response will contain valid JSON.

The Analyzer and Improver continue to use function calling. The model, Pydantic schemas, and LangGraph workflow remain the same.

## Workflow Error Handling

Conditional edges were added to the LangGraph workflow to control what happens when a stage fails.

The shared state uses four workflow statuses:

| Status     | Description                                               |
| ---------- | --------------------------------------------------------- |
| `running`  | The workflow is processing.                               |
| `complete` | All stages completed successfully.                        |
| `partial`  | A stage failed, but previous results are still available. |
| `failed`   | The Analyzer could not complete its task.                 |

If the Analyzer fails, the workflow stops.

If the Improver fails, the original analysis is preserved.

If the final evaluation fails, the improved script, alternative hooks, original analysis, and available local factual findings are preserved.

In this case, the workflow status is `partial`, the review status is `unavailable`, and `final_analysis` and `factual_issues` are null.

### Validation Diagnostics

Validation errors include up to three field paths and error codes. For example:

- `quality.hook [int_type]`
- `response [json_invalid]`

Provider errors can include the exception type, HTTP status, error code, and request ID when available.

Raw model responses, input values, and full exception messages are not included in these diagnostics.

Specific exceptions are handled instead of using a general exception handler in the workflow stages.

## Creative Freedom and Factual Consistency

One challenge during development was finding a balance between factual consistency and creativity.

Content creators often use humor, fictional stories, imaginary situations, and dramatization. These types of content should not automatically be considered hallucinations.

The prompts were updated to allow creative content while reducing unsupported claims presented as real information.

The current implementation includes:

- Support for storytelling, humor, parody, fictional dialogue, and hypothetical situations.
- Filtering of unsupported suggestions before they are sent to the Improver.
- Local checks for certain personal experiences, statistics, and guarantees.
- Support for straight and curly apostrophes in expressions such as "I've tried."
- Separate evaluation of script quality and factual consistency.

The evaluator uses five quality criteria: Hook, Clarity, Engagement, Tone, and Originality.

Factual warnings do not prevent the user from receiving the improved script. They are provided as suggestions for reviewing the content before publishing.

## Frontend and Backend Integration

The backend was implemented using FastAPI, and the frontend was built with React and Vite.

The frontend sends five input fields to the backend:

- Original script
- Target audience
- Tone
- Video duration
- Social media platform

The backend validates the input using Pydantic before starting the LangGraph workflow.

The initial results dashboard displayed evaluation scores, execution times, and other technical information.

The interface was later simplified because content creators mainly need the improved script, alternative hooks, and factual warnings.

Technical information is still available in the browser console when running the frontend in development mode. This information is not displayed in the production interface.

The frontend also handles loading states, incomplete results, API errors, and duplicate submissions while a request is processing.

## Stage-Based Streaming

The first version of the API returned the results after the entire workflow finished.

This meant that users could not see which stage was running while waiting for the response.

A streaming endpoint was added:

`POST /api/analyze/stream`

The original endpoint is still available:

`POST /api/analyze`

The streaming endpoint uses LangGraph events and FastAPI's `StreamingResponse` to send progress updates to the frontend using NDJSON.

The frontend reads these updates and displays the current workflow stage:

- Analyzing the script
- Improving the script
- Evaluating the results

This implementation uses stage-based streaming instead of token-by-token streaming.

Progress updates come from the actual workflow execution. They are not simulated, and streaming does not require additional LLM calls.

The final results are displayed when the workflow finishes.

## Rate Limiting

Each successful workflow requires three logical LLM calls through the Groq API.

To reduce excessive API usage, a basic in-memory rate limiter was added to the backend.

Both API endpoints share the same rate limiter.

The default limit is two validated workflow submissions per rolling minute. This value can be changed using the following environment variable:

```env
ANALYSIS_REQUESTS_PER_MINUTE=2
```

The backend must be restarted after changing this value.

When the limit is reached, the backend returns HTTP `429` with a `Retry-After` header before starting another workflow.

The frontend displays a message asking the user to wait before submitting another request.

The rate limiter is thread-safe and does not require additional dependencies.

Caching was considered but was not implemented for the current project. The basic rate limiter was selected to keep the application simple and reduce unnecessary API usage.

## Testing and Results

### Live Integration Testing

Three different types of scripts were tested through the FastAPI backend.

All three requests returned HTTP 200, completed all workflow stages, and generated three alternative hooks.

| Content Type | Original Score | Improved Score | Factual Warnings | Stage Time Total |
| ------------ | -------------: | -------------: | ---------------: | ---------------: |
| Educational  |            2.8 |            3.8 |                0 |            3.64s |
| Commercial   |            2.6 |            4.0 |                3 |            3.48s |
| Fictional    |            4.2 |            4.4 |                0 |            2.66s |

Average results:

- Original score: 3.20/5
- Improved score: 4.07/5
- Stage execution time: 3.26 seconds

The educational script preserved the original Python concepts.

The commercial script included more persuasive language, but the evaluator identified some potentially unsupported claims.

The fictional script added creative dialogue and visual elements without generating factual warnings.

An earlier test using the same input three times also completed successfully after switching the evaluator to plain text. Execution times ranged from 3.25 to 29.01 seconds.

These results show that execution time can vary even when the same input and model are used.

The scores represent the LLM's evaluation of the scripts, not actual social media performance.

### Partial Workflow Testing

During frontend integration testing, the final evaluator failed after the Improver generated a commercial script.

The improved script included a 10% discount that was not provided in the original content.

Although the final evaluation was unavailable, the local factual checks detected the unsupported discount.

The frontend still displayed the improved script, alternative hooks, and the available warning.

This test showed that useful results can be preserved even when a later workflow stage fails.

### Offline Regression Testing

After implementing streaming and rate limiting, the following checks passed:

| Test                      | Result    |
| ------------------------- | --------- |
| Backend regression tests  | 22 passed |
| Frontend regression tests | 7 passed  |
| Shared-state check        | Passed    |
| Frontend ESLint           | Passed    |
| Frontend production build | Passed    |

The offline regression tests use mocked model responses and do not consume Groq API requests.

The backend tests can be run from the project root:

```bash
.venv/bin/python -m unittest discover -s tests -v
```

The Pydantic model and shared-state checks can also be run separately:

```bash
.venv/bin/python -m tests.test_models
.venv/bin/python -m tests.test_state
```

The live workflow smoke test requires valid Groq credentials and consumes API requests:

```bash
.venv/bin/python -m tests.test_workflow
```

The frontend can be checked from the `frontend` directory:

```bash
node --test tests/api-stream.test.mjs
npm run lint
npm run build
```

The streaming and rate-limiting regression tests passed offline. A separate live rate-limiting test is still pending.

## Known Limitations

- The application is currently designed for English-language scripts.
- The LLM can still generate unsupported information.
- Pydantic validates the response structure but does not verify factual accuracy.
- Local factual checks cover a limited number of English expressions.
- The evaluator may miss unsupported claims or flag subjective marketing expressions.
- Factual warnings may overlap or appear more than once.
- Generated descriptions of changes may mention edits that are not present in the improved script.
- Plain text responses may still contain invalid JSON.
- Execution time depends on the model and API availability.
- Factual consistency checks compare the generated content with the original script. They do not verify information using external sources.
- LLM evaluation scores do not guarantee better social media performance.
- Streaming updates may be delayed by the hosting environment.
- Closing the browser connection does not necessarily stop a workflow that is already running.
- The rate limiter is shared by all users within one backend process and resets when the backend restarts.
- Groq may still reject requests because of its own API or token limits.

The current implementation focuses on the main functionality and the LLM concepts covered in the course.

## Future Improvements

Possible improvements for future versions include:

- Improving prompts and structured output reliability.
- Testing different LLMs.
- Improving factual consistency checks.
- Testing a larger variety of scripts.
- Supporting additional languages.
- Improving asynchronous execution and request cancellation.
- Implementing per-user rate limiting and caching.
- Monitoring token usage.

These improvements are outside the current project scope.

## References

- [GPT-OSS 20B Model Capabilities](https://console.groq.com/docs/model/openai/gpt-oss-20b)
- [Groq Structured Outputs](https://console.groq.com/docs/structured-outputs)
