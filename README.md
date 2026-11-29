# CreatorVoice AI

An AI-powered application that helps content creators improve their short-form video scripts while keeping their original ideas and personal style.

**Live Demo:** [CreatorVoice AI](https://creatorvoice-ai.onrender.com)

## About the Project

CreatorVoice AI was developed as a final project for ITAI-4350 — Projects in Machine Learning at Dallas College.

The idea behind this project came from the challenges content creators face when writing scripts for social media. Sometimes, having a good idea is not enough. Finding an engaging hook, organizing the message, and keeping the audience interested can also be challenging.

CreatorVoice AI helps with this process by analyzing an original script, identifying areas for improvement, and generating a revised version based on the creator's audience, tone, platform, and video duration.

## Main Features

- Script analysis based on hook, clarity, engagement, tone, and originality.
- AI-generated script improvements.
- Three alternative hooks.
- Customizable target audience, tone, platform, and video duration.
- Factual warnings for potentially unsupported claims.
- Real-time workflow progress.
- Support for TikTok, Instagram Reels, and YouTube Shorts.
- Copy options for generated content.

## Technologies Used

| Technology     | Purpose                                      |
| -------------- | -------------------------------------------- |
| Python         | Backend development                          |
| LangChain      | Connecting the application with the LLM      |
| LangGraph      | Coordinating the workflow                    |
| Pydantic       | Input and output validation                  |
| GPT-OSS 20B    | Script analysis, improvement, and evaluation |
| Groq           | LLM inference provider                       |
| FastAPI        | Backend API                                  |
| React          | User interface                               |
| Vite           | Frontend development and build               |
| CSS            | Application styling                          |
| Render         | Application deployment                       |
| Git and GitHub | Version control                              |

## How It Works

The application uses two agents and a final evaluation step coordinated through LangGraph.

### 1. Script Analyzer

The Analyzer reviews the original script using five criteria:

- Hook
- Clarity
- Engagement
- Tone
- Originality

Each criterion receives a score from 1 to 5. The Analyzer also identifies strengths, weaknesses, and suggestions for improvement.

### 2. Script Improver

The Improver receives the original script and filtered feedback from the Analyzer. It generates an improved script and three alternative hooks while considering the creator's preferences and original message.

### 3. Evaluation

The final evaluation reviews the improved script using the same five criteria. It also checks for potentially unsupported claims introduced during the workflow.

These warnings are provided as guidance. The creator can decide whether to use or modify the generated content.

A complete workflow uses three logical LLM calls. Average scores are calculated from the five criteria without an additional LLM call.

## Application Architecture

The frontend and backend are separated to keep the application organized and easier to maintain.

```text
    React Frontend
          |
          v
       FastAPI
          |
          v
       LangGraph
          |
          v
    Script Analyzer
          |
          v
    Script Improver
          |
          v
    Final Evaluation
          |
          v
    Generated Results
```

LangChain connects the workflow with GPT-OSS 20B through Groq. Pydantic validates the input and structured responses, while LangGraph manages the shared state between each step.

If a step fails, the application preserves available results whenever possible instead of discarding the entire response.

## Project Structure

```text
creatorvoice-ai/
├── backend/
│   ├── agents/
│   ├── models/
│   ├── prompts/
│   ├── workflows/
│   ├── factual_review.py
│   ├── llm_config.py
│   ├── main.py
│   └── requirements.txt
├── frontend/
│   ├── public/
│   ├── src/
│   ├── tests/
│   ├── .env.example
│   ├── .gitignore
│   ├── eslint.config.js
│   ├── index.html
│   ├── package-lock.json
│   ├── package.json
│   └── vite.config.js
├── tests/
├── .env.example
├── .gitignore
├── DEVMESSAGES.md
└── README.md
```

## Getting Started

The project was developed using Python 3.13.9 and Node.js 22.16.0.

### 1. Clone the repository

```bash
git clone https://github.com/JenniMont/creatorvoice-ai.git
cd creatorvoice-ai
```

Repository access is required if the repository is private.

### 2. Set up the backend

Create and activate a Python virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Install the dependencies:

```bash
pip install -r backend/requirements.txt
```

### 3. Configure the environment variables

Create a `.env` file in the project root and add the following variables:

```env
GROQ_API_KEY=your_api_key_here
GROQ_MODEL=openai/gpt-oss-20b
```

A valid Groq API key is required to run the LLM workflow.

Additional backend settings:

| Variable                       | Default value           |
| ------------------------------ | ----------------------- |
| `CORS_ALLOWED_ORIGINS`         | `http://localhost:5173` |
| `ANALYSIS_REQUESTS_PER_MINUTE` | `2`                     |

The `.env` file is excluded from Git to protect private credentials.

### 4. Run the backend

From the project root:

```bash
uvicorn backend.main:app --reload
```

The backend will be available at:

- API: http://127.0.0.1:8000
- API Documentation: http://127.0.0.1:8000/docs

### 5. Run the frontend

Open a separate terminal:

```bash
cd frontend
npm ci
npm run dev
```

Open http://localhost:5173 in a web browser.

The frontend uses the local backend by default. The following variables can be configured in the frontend environment when needed:

| Variable              | Default value           |
| --------------------- | ----------------------- |
| `VITE_API_URL`        | `http://127.0.0.1:8000` |
| `VITE_API_TIMEOUT_MS` | `360000`                |

The Groq API key should never be included in the frontend environment.

## API Endpoints

| Method | Endpoint              | Description                                             |
| ------ | --------------------- | ------------------------------------------------------- |
| GET    | `/health`             | Checks if the backend is running                        |
| POST   | `/api/analyze`        | Returns the workflow results                            |
| POST   | `/api/analyze/stream` | Streams workflow progress and returns the final results |

The frontend uses the streaming endpoint to display the progress of the Analyzer, Improver, and Evaluation steps.

Both analysis endpoints share a rate limit of two validated submissions per rolling minute per backend process by default. This helps manage API usage.

Invalid input returns HTTP 422, while requests that exceed the rate limit return HTTP 429.

## Testing

The project includes tests for input validation, structured responses, workflow behavior, factual checks, streaming, and rate limiting.

### Backend

From the project root with the virtual environment activated:

```bash
python -m unittest discover -s tests -v
python -m tests.test_models
python -m tests.test_state
```

### Frontend

From the frontend directory:

```bash
node --test tests/api-stream.test.mjs
npm run lint
npm run build
```

The latest offline review passed 22 backend regression tests and 7 frontend regression tests. The shared-state check, frontend lint, and production build also passed.

A separate workflow smoke test is available:

```bash
python -m tests.test_workflow
```

This test makes live requests to Groq and requires a valid API key.

## Deployment

CreatorVoice AI is hosted on Render using two separate services connected to the same GitHub repository.

- **Frontend:** Render Static Site
- **Backend:** Render Web Service

Live links:

- [CreatorVoice AI](https://creatorvoice-ai.onrender.com)
- [Backend Health Check](https://creatorvoice-ai-backend.onrender.com/health)
- [API Documentation](https://creatorvoice-ai-backend.onrender.com/docs)

The Groq API key is stored as a private environment variable in the backend service.

## Current Limitations

CreatorVoice AI is an academic project, so there are still some areas that could be improved.

- Generated content may contain unsupported claims.
- Factual review compares the generated content with the original script but does not verify information using external sources.
- Quality scores are generated by the LLM and do not represent actual social media performance.
- Response times depend on the LLM provider and hosting environment.
- The free hosting plan may cause a delay when the backend starts after a period of inactivity.
- The current rate limit is shared across users and resets when the backend restarts.
- The application is currently designed for English-language scripts.

Generated scripts should be reviewed before publishing.

## Future Improvements

- Add an interactive chat where users can request further changes to their generated scripts.
- Improve factual review and prompt reliability.
- Compare different LLMs and their response quality.
- Implement caching to reduce repeated LLM requests.
- Add individual user rate limits.
- Support additional languages.
- Monitor token usage and API consumption.

## Development Notes

Additional information about the development process, technical decisions, challenges, and testing can be found in [DEVMESSAGES.md](DEVMESSAGES.md).

## Author

**Jenniffer Montoya**

Bachelor of Applied Technology in Software Development

Dallas College

ITAI-4350 — Projects in Machine Learning

Fall 2026
