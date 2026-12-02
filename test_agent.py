import json

import agent


def test_agent_executes_tools_selected_by_plan(monkeypatch):
    plan = [
        {"task": "Calculate 15 + 25", "tool": "calculator", "input": "15 + 25"},
        {"task": "Search Java exceptions", "tool": "web_search", "input": "Java exception handling"},
        {"task": "Summarize results", "tool": "none", "input": ""},
    ]

    monkeypatch.setattr(agent, "generate_llm_plan", lambda goal: plan)
    monkeypatch.setattr(
        agent,
        "calculator",
        lambda expression: {"success": True, "result": 40}
    )
    monkeypatch.setattr(
        agent,
        "web_search",
        lambda query: {
            "success": True,
            "results": [
                {
                    "title": "Java Exceptions",
                    "url": "https://example.com/java-exceptions",
                    "snippet": "An exception is an event that disrupts normal program flow."
                }
            ]
        }
    )

    report = json.loads(agent.create_plan("Research Java exceptions and calculate 15 + 25"))

    assert report["status"] == "completed"
    assert report["planner"] == "gemini"
    assert report["tool_results"]["calculator"][0]["result"] == 40
    assert len(report["tool_results"]["web_search"][0]["results"]) == 1


def test_agent_recovers_from_injected_search_failure(monkeypatch):
    plan = [
        {"task": "Search a topic", "tool": "web_search", "input": "test recovery topic"}
    ]
    calls = []

    monkeypatch.setattr(agent, "generate_llm_plan", lambda goal: plan)

    def fake_search(query):
        calls.append(query)
        return {
            "success": True,
            "results": [
                {"title": "Recovered", "url": "https://example.com", "snippet": "Recovered result"}
            ]
        }

    monkeypatch.setattr(agent, "web_search", fake_search)

    report = json.loads(agent.create_plan("test recovery for topic"))

    assert report["status"] == "completed"
    assert len(calls) == 1
    assert "official documentation" in calls[0]
    assert report["recovery_log"]


def test_agent_reports_partial_failure(monkeypatch):
    plan = [
        {"task": "Calculate", "tool": "calculator", "input": "2 + 3"},
        {"task": "Search", "tool": "web_search", "input": "some topic"},
    ]

    monkeypatch.setattr(agent, "generate_llm_plan", lambda goal: plan)
    monkeypatch.setattr(
        agent,
        "calculator",
        lambda expression: {"success": True, "result": 5}
    )
    monkeypatch.setattr(
        agent,
        "web_search",
        lambda query: {"success": False, "error": "search unavailable", "results": []}
    )

    report = json.loads(agent.create_plan("Calculate and search"))

    assert report["status"] == "partially_completed"
    assert report["tool_results"]["calculator"][0]["result"] == 5
    assert report["tool_results"]["web_search"][0]["error"]


def test_empty_goal_returns_helpful_status():
    report = json.loads(agent.create_plan("   "))

    assert report["status"] == "needs_more_information"
    assert report["summary"] == "Please provide a non-empty goal."
