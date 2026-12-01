# StudyBuddy AI — Research Assistant Agent

A cute, tool-using AI research assistant built with Python and Flask.

StudyBuddy AI accepts a user goal, creates a step-by-step plan, uses available tools to complete tasks, handles tool failures through a retry mechanism, and presents the results in a friendly web interface.

<img width="942" height="412" alt="image" src="https://github.com/user-attachments/assets/fc156930-fafd-491f-81ef-b3d89074830b" />
<img width="923" height="352" alt="image" src="https://github.com/user-attachments/assets/d5086133-d034-47ab-86dc-c249a2562c76" />
<img width="935" height="379" alt="image" src="https://github.com/user-attachments/assets/cf8ad9f1-eca3-4139-b9a2-bc247ff89d34" />
<img width="909" height="428" alt="image" src="https://github.com/user-attachments/assets/f6d6fec2-906a-4e43-b054-f2a234e699df" />




## Features

- Accepts high-level goals from the user
- Creates a visible task plan
- Uses a calculator tool for arithmetic expressions
- Uses web search to find relevant information
- Supports multiple tools in a single goal
- Demonstrates failure recovery and retry
- Generates a structured execution report
- Displays results through a pastel-themed web interface

## Tech Stack

- Python
- Flask
- HTML, CSS, JavaScript
- DuckDuckGo Search (`ddgs`)
- Pydantic
- Google GenAI SDK (dependency for potential LLM integration)

## Architecture

```text
User
 |
 v
StudyBuddy AI Web Interface
(HTML, CSS, JavaScript)
 |
 v
Flask Application (app.py)
 |
 v
Agent (agent.py)
 |
 +-------------------+
 |                   |
 v                   v
Calculator Tool    Web Search Tool
(tools.py)        (tools.py)
 |                   |
 v                   v
Calculation       Search Results
 |
 +-------------------+
         |
         v
  Structured Report
         |
         v
  Results on Website
```

## Project Structure

```text
ai-research-assistant-agent/
│
├── app.py
├── agent.py
├── tools.py
├── main.py
├── requirements.txt
├── README.md
│
└── templates/
    └── index.html
```

## Setup and Installation

### 1. Clone the repository

```bash
git clone https://github.com/vishakhaaaaaaa/ai-research-assistant-agent.git
cd ai-research-assistant-agent
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Run the application

```bash
python app.py
```

Open the application at:

```text
http://127.0.0.1:5000
```

In GitHub Codespaces, open the **Ports** tab and access port 5000.

## How to Use

Enter a goal in the StudyBuddy AI interface and click "Let's go, buddy!"

### Example 1: Calculator

```text
Calculate 125 * 8
```

Expected calculation:

```text
125 * 8 = 1000
```

### Example 2: Web Research

```text
Research Java programming
```

The agent searches the web and displays relevant links and snippets.

### Example 3: Multiple Tools

```text
Research Java and calculate 15 + 25
```

The agent uses both the web search and calculator tools and displays their results.

### Example 4: Failure Recovery

```text
Research Java and calculate 15 + 25 simulate failure
```

This prompt triggers a controlled search failure for testing. The agent attempts recovery by retrying with an alternate query.

## Agent Workflow

1. Receive the user's goal.
2. Create a task plan.
3. Identify the required tools.
4. Execute the calculator and/or web search.
5. Detect tool failures and attempt recovery.
6. Prepare a structured report.
7. Display the results in the web interface.

## Design Decisions

- A rule-based planner is used to keep the prototype simple and predictable.
- Tools are separated from the agent logic for modularity.
- Flask connects the backend agent with the web interface.
- The frontend displays user-friendly results instead of raw technical logs.
- A controlled failure scenario makes recovery behavior reproducible during testing.

## Limitations

- The current planner is rule-based and does not provide full autonomous LLM reasoning.
- The calculator supports only the arithmetic expressions handled by its implementation.
- Web search depends on internet connectivity and the availability of search results.
- Search results may be incomplete or irrelevant.
- The failure recovery scenario is currently demonstrated through a simulated failure.
- The agent does not yet generate detailed natural-language answers for every possible question.

## Future Improvements

- Integrate an LLM-based planner for more flexible task understanding.
- Add more tools such as Wikipedia, weather, and document search.
- Improve calculator validation and error handling.
- Add automated unit and integration tests.
- Improve search result ranking and summarization.
- Add persistent execution history and downloadable reports.

## Author

Vishakha

GitHub: [vishakhabtcsai26](https://github.com/vishakhabtcsai26)
