# StudyBuddy AI — Research Assistant Agent

A tool-using AI research assistant built with Python and Flask. StudyBuddy accepts a high-level goal, asks Gemini to create a structured plan, executes available tools, retries a failed web-search step once, and returns a structured execution report.

<img width="942" height="412" alt="StudyBuddy interface" src="https://github.com/user-attachments/assets/fc156930-fafd-491f-81ef-b3d89074830b" />
<img width="923" height="352" alt="StudyBuddy result" src="https://github.com/user-attachments/assets/d5086133-d034-47ab-86dc-c249a2562c76" />
<img width="935" height="379" alt="StudyBuddy execution" src="https://github.com/user-attachments/assets/cf8ad9f1-eca3-4139-b9a2-bc247ff89d34" />
<img width="909" height="428" alt="StudyBuddy report" src="https://github.com/user-attachments/assets/f6d6fec2-906a-4e43-b054-f2a234e699df" />

## Features

- Accepts a high-level user goal
- Uses a Gemini-based planner to create a bounded plan of 2–5 steps
- Selects from the available `web_search`, `calculator`, and `none` step types
- Executes selected tools and records their outputs
- Retries a failed web-search step once with an alternate query
- Includes a controlled failure scenario for repeatable recovery testing
- Produces a structured execution report with status and recovery information
- Offers a Flask web interface and a terminal entry point

## Tech Stack

- Python
- Google GenAI SDK (Gemini planning)
- Flask, HTML, CSS, JavaScript
- DuckDuckGo Search (`ddgs`)
- Python `ast`-based safe calculator
- pytest

## Architecture

```mermaid
flowchart TD
    U[User goal] --> UI[Web UI or CLI]
    UI --> APP[Flask app or main.py]
    APP --> AG[Agent: agent.py]
    AG --> PL[Gemini planner: planner.py]
    PL -->|Structured steps| AG
    AG --> CAL[Calculator tool: tools.py]
    AG --> WEB[Web search tool: tools.py]
    CAL --> AG
    WEB -->|Results or error| AG
    AG -->|Retry once with alternate query| WEB
    AG --> REP[Structured execution report]
    REP --> UI
```

## Project Structure

```text
ai-research-assistant-agent/
├── agent.py          # Plan execution, tool routing, recovery, report
├── planner.py        # Gemini plan generation and plan validation
├── tools.py          # Calculator and web-search tools
├── main.py           # Terminal entry point
├── app.py            # Flask web application
├── templates/
│   └── index.html    # Web interface
├── test_agent.py     # Agent planning/execution/recovery tests
├── test_tools.py     # Tool tests
├── architecture.md   # Architecture notes
├── design_notes.md   # Design write-up
├── sample_runs.md    # Example runs and output
├── requirements.txt
└── .env.example
```

## Setup

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure Gemini

Create a local `.env` file from the example and add your own API key:

```bash
cp .env.example .env
```

Then set `GEMINI_API_KEY` in `.env`. The default model is `gemini-2.5-flash`; you can override it with `GEMINI_MODEL`.

**Never commit your real `.env` file or API key.**

### 3. Run tests

```bash
pytest -v
```

### 4. Run from the terminal

```bash
python main.py
```

Enter a goal when prompted.

### 5. Run the web app

```bash
python app.py
```

Open `http://127.0.0.1:5000`. In GitHub Codespaces, open the **Ports** tab and use the forwarded port 5000 link.

## Example Goals

**Calculator**

```text
Calculate 125 * 8
```

**Web research**

```text
Research recent Java programming trends and provide source URLs.
```

**Multiple tools**

```text
Research Java programming and calculate 15 + 25.
```

**Recovery demonstration**

```text
Test recovery: research the latest Java trends and provide a short report.
```

The recovery example triggers a controlled search failure, then the agent retries once with an alternate query. Recovery details are included in the execution report.

## Agent Workflow

1. Receive and validate the user's goal.
2. Generate and validate a structured plan with Gemini.
3. Print the plan as a visible execution trace.
4. Route each step to the selected tool.
5. Capture tool outputs and handle failures.
6. Retry a failed search once with an alternate query.
7. Return a structured report with task results, status, and recovery log.

## Design Decisions

- Gemini creates a bounded plan; the agent validates tool names and required step fields before execution.
- Tool implementations are separated from orchestration to keep the agent modular and testable.
- The planner uses a structured JSON response schema.
- A single retry keeps recovery bounded and avoids unending loops.
- Controlled failure injection makes the recovery path reproducible in tests and demos.

## Limitations

- The planner requires a valid Gemini API key and an available model/API quota.
- Only the calculator, web search, and no-tool step types are supported.
- Search results can be incomplete, outdated, or irrelevant; source relevance should be reviewed.
- Recovery currently retries web search once and is demonstrated with a controlled failure.
- The agent does not guarantee exhaustive research or expert-verified conclusions.

## Tests

Run `pytest -v` to execute the automated tests. The test suite covers tool routing, successful execution, recovery retry behavior, partial failures, and empty-goal handling.

## Design Documents and Example Runs

- [Architecture](architecture.md)
- [Design notes](design_notes.md)
- [Sample runs](sample_runs.md)

## Author

Vishakha — [GitHub](https://github.com/vishakhabtcsai26)
