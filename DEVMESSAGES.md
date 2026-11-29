# CreatorVoice AI – Development Notes

This file documents the main challenges found during development, the decisions made, the solutions implemented, and the current limitations of the application.

## Factual Integrity in the Two-Agent Workflow

During the initial integration tests, the Script Improver generated personal experiences, statistics, and promises that were not included in the original script.

These responses passed Pydantic validation because they followed the expected structure. However, Pydantic validates data types and structure, not factual accuracy.

A final evaluation stage was added to review the quality of the improved script and its consistency with the original content.

The original Analyzer response remains in the shared state, while the Improver receives filtered feedback to reduce unsupported suggestions.

A complete workflow uses three logical LLM calls:

- Script Analyzer
- Script Improver
- Final Evaluation

Early failures may skip later stages, and provider retries may increase the number of attempts.

There is no automatic revision loop. Factual warnings are displayed so users can review the generated content before publishing.

## Structured Output Challenges

The final evaluator had problems generating valid structured responses. Four different approaches were tested.

### 1. Function Calling

ChatGroq's default structured output method worked for the Analyzer and Improver, but the final evaluator sometimes returned an HTTP 400 error:

`tool_use_failed`

The error occurred before the response reached local Pydantic validation.

### 2. Strict JSON Schema

The first tests were successful, but later requests returned:

`json_validate_failed`

The exact reason for these failures could not be identified.

### 3. JSON Object Mode

The offline tests passed, but only one out of three live tests completed successfully. The other two returned the same `json_validate_failed` error.

### 4. Plain Text and Pydantic Validation

The final approach requests a plain text response containing a JSON object. The prompt includes a JSON example and instructions about the required fields.

The response is validated locally using:

```python
FactualReview.model_validate_json(response.content, strict=True)
```

Three consecutive live tests completed successfully after this change.

This approach was selected because it worked better during integration testing, although invalid JSON is still possible.

The Analyzer and Improver continue to use function calling.

## Workflow Error Handling

Conditional edges were added to LangGraph to control what happens when a stage fails.

| Status     | Description                                         |
| ---------- | --------------------------------------------------- |
| `running`  | The workflow is processing.                         |
| `complete` | All stages completed successfully.                  |
| `partial`  | A stage failed, but previous results are available. |
| `failed`   | The Analyzer could not complete its task.           |

If the Analyzer fails, the workflow stops. If the Improver fails, the original analysis is preserved.

If the final evaluation fails, the improved script, alternative hooks, original analysis, and available local factual findings are preserved.

Specific exceptions are handled within the workflow stages. Validation diagnostics include field paths and error codes, while provider diagnostics may include the exception type, HTTP status, error code, and request ID.

Raw model responses and private input values are not included in these diagnostics.

## Creative Freedom and Factual Consistency

Content creators often use humor, fictional stories, imaginary situations, and dramatization. These types of content should not automatically be considered hallucinations.

The prompts were updated to allow creative content while reducing unsupported claims presented as real information.

The current implementation includes:

- Support for fictional stories, humor, parody, and hypothetical situations.
- Filtering of unsupported suggestions before they reach the Improver.
- Local checks for certain personal experiences, statistics, and guarantees.
- Separate evaluation of script quality and factual consistency.

Factual warnings are advisory and do not prevent users from receiving their generated scripts.

## Frontend and Backend Integration

The backend was implemented using FastAPI, while the frontend was built with React and Vite.

The initial results dashboard displayed evaluation scores, execution times, and other technical information.

The interface was later simplified because content creators mainly need the improved script, alternative hooks, and factual warnings.

Technical information remains available in the browser console during frontend development but is not displayed in the production interface.

The frontend also handles loading states, incomplete results, API errors, and duplicate submissions while a request is processing.

## Stage-Based Streaming

The first version of the API returned results only after the entire workflow finished.

A streaming endpoint was added to show users which stage is running:

`POST /api/analyze/stream`

The original `/api/analyze` endpoint remains available.

The streaming implementation uses LangGraph events, FastAPI's `StreamingResponse`, and NDJSON to communicate progress to the frontend.

The updates come from the actual workflow execution rather than simulated progress.

Stage-based streaming was selected instead of token-by-token streaming to keep the implementation simple. It does not require additional LLM calls.

## Rate Limiting

A basic in-memory rate limiter was added to reduce excessive Groq API usage.

Both analysis endpoints share a default limit of two validated submissions per rolling minute per backend process.

The limit can be configured using:

`ANALYSIS_REQUESTS_PER_MINUTE`

When the limit is reached, the backend returns HTTP `429` with a `Retry-After` header. The frontend asks the user to wait before submitting another request.

Caching was considered but was not implemented due to the current project scope and time constraints.

## Deployment

GitHub Pages was initially considered for hosting the application. However, it only supports static websites and cannot run the Python backend.

Render was selected because it allows both parts of the application to be hosted separately using the same GitHub repository.

| Service         | Configuration      |
| --------------- | ------------------ |
| Frontend        | Render Static Site |
| Backend         | Render Web Service |
| Python version  | 3.13.9             |
| Node.js version | 22.16.0            |
| Hosting plan    | Free               |

FastAPI and Uvicorn were added to the backend requirements before deployment.

The Groq API key is stored as a private backend environment variable in Render. The frontend connects to the backend using `VITE_API_URL`.

CORS was updated to support configurable origins, allowing both local development and the deployed frontend to access the backend.

Both services were successfully deployed, and the application was tested through the public website.

The frontend, backend health endpoint, and API documentation returned HTTP 200 during deployment verification.

- Frontend: https://creatorvoice-ai.onrender.com
- Backend: https://creatorvoice-ai-backend.onrender.com
- API documentation: https://creatorvoice-ai-backend.onrender.com/docs

## Testing and Results

### Live Integration Testing

Three different types of scripts were tested through the FastAPI backend. All three completed the workflow and generated three alternative hooks.

| Content Type | Original Score | Improved Score | Factual Warnings | Stage Time Total |
| ------------ | -------------: | -------------: | ---------------: | ---------------: |
| Educational  |            2.8 |            3.8 |                0 |            3.64s |
| Commercial   |            2.6 |            4.0 |                3 |            3.48s |
| Fictional    |            4.2 |            4.4 |                0 |            2.66s |

Average results:

- Original score: 3.20/5
- Improved score: 4.07/5
- Stage execution time: 3.26 seconds

The educational script preserved the original Python concepts. The commercial script included more persuasive language but generated some factual warnings. The fictional script added creative dialogue without generating factual warnings.

An earlier test using the same input three times produced execution times ranging from 3.25 to 29.01 seconds.

These results show that response times can vary even when using the same input and model.

The scores represent the LLM's assessment, not actual social media performance.

### Partial Workflow Testing

During frontend integration testing, the final evaluator failed after the Improver generated a commercial script containing an unsupported 10% discount.

The local factual checks detected the discount even though the final evaluation was unavailable.

The frontend still displayed the improved script, alternative hooks, and available warning.

This test showed that useful results can be preserved when a later workflow stage fails.

### Offline Regression Testing

The following checks passed after implementing streaming and rate limiting. They were repeated successfully after deployment and the final interface updates.

| Test                      | Result    |
| ------------------------- | --------- |
| Backend regression tests  | 22 passed |
| Frontend regression tests | 7 passed  |
| Shared-state check        | Passed    |
| Frontend ESLint           | Passed    |
| Frontend production build | Passed    |

The offline tests use mocked model responses and do not consume Groq API requests.

Testing commands are available in [README.md](README.md).

Live rate-limiting testing passed in the deployed environment. Excessive requests were rejected with HTTP 429 and a Retry-After header.

## Known Limitations

- The application currently supports English-language scripts.
- The LLM can still generate unsupported information or invalid structured responses.
- Local factual checks cover a limited number of English expressions.
- Factual warnings may overlap, miss unsupported claims, or flag subjective expressions.
- Factual consistency checks do not verify information using external sources.
- LLM evaluation scores do not guarantee better social media performance.
- Response times depend on the model, API availability, and hosting environment.
- The free hosting plan may cause delays after periods of inactivity.
- Closing the browser does not necessarily stop an active workflow.
- The API does not include user authentication.
- The rate limiter is shared across users and resets when the backend restarts.
- Groq may still reject requests because of its own API or token limits.

The current implementation focuses on the main functionality and the LLM concepts covered in the course.

## Future Improvements

- Add an interactive chat for further script improvements.
- Expand language support, starting with Spanish and gradually adding other languages.
- Improve prompts, factual checks, and structured output reliability.
- Compare different LLMs and test a larger variety of scripts.
- Improve asynchronous execution and request cancellation.
- Implement per-user rate limiting and caching.
- Monitor token usage and API consumption.

These improvements are outside the current project scope.

## References

- [GPT-OSS 20B Model Capabilities](https://console.groq.com/docs/model/openai/gpt-oss-20b)
- [Groq Structured Outputs](https://console.groq.com/docs/structured-outputs)
