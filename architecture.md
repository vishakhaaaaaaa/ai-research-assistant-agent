
# StudyBuddy AI - Architecture Diagram

## System Architecture

```mermaid
flowchart TD
    A["User enters a goal"] --> B["StudyBuddy AI Web Interface"]
    B --> C["Flask Application - app.py"]
    C --> D["Agent - agent.py"]

    D --> E["Create Task Plan"]
    E --> F{"Select Required Tool"}

    F --> G["Calculator Tool"]
    F --> H["Web Search Tool"]

    G --> I["Tool Execution Result"]
    H --> J{"Search Successful?"}

    J -->|Yes| I
    J -->|No| K["Recovery and Retry"]
    K --> H

    I --> L["Structured Final Report"]
    L --> M["Display Results on Website"]
    M --> N["User"]
```

## Components

- **Frontend:** HTML, CSS and JavaScript provide the user interface.
- **Flask Application:** Receives the user's goal and connects the frontend with the agent.
- **Agent:** Creates a task plan, selects tools and manages execution.
- **Calculator Tool:** Evaluates arithmetic expressions.
- **Web Search Tool:** Retrieves relevant information from the web.
- **Recovery Mechanism:** Retries web search when a failure occurs.
- **Final Report:** Collects task status, plan and tool results for display.

## Execution Flow

User Goal → Planning → Tool Selection → Tool Execution → Recovery if Required → Final Report → Website
