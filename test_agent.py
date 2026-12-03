"""Agent tests. Network tools are replaced by fakes, so no internet is needed."""

import json

import pytest

import agent as agent_module
from agent import Agent, FaultInjector
from planner import HeuristicPlanner, LLMPlanner, extract_math, extract_topic


def ok_search(query, **_):
    return {"success": True, "query": query,
            "results": [{"title": "T", "url": "https://x.test/a", "snippet": "s"}]}


@pytest.fixture
def fake_tools(monkeypatch):
    """Replace network tools; returns a call log."""
    calls = []

    def wrap(name, fn):
        def inner(**kw):
            calls.append((name, kw))
            return fn(**kw)
        monkeypatch.setitem(agent_module.TOOLS, name,
                            {**agent_module.TOOLS[name], "fn": inner})

    wrap("web_search", lambda query: ok_search(query))
    wrap("fetch_url", lambda url: {"success": True, "url": url, "text": "page text"})
    wrap("wikipedia_summary", lambda topic: {
        "success": True, "topic": topic,
        "results": [{"title": "W", "url": "https://en.wikipedia.org/wiki/W",
                     "snippet": "wiki"}]})
    return calls


def make_agent(**kw):
    return Agent(planner=HeuristicPlanner(), sleep=lambda _: None, **kw)


# ---- planning -------------------------------------------------------------

def test_extract_math_and_topic():
    goal = "Research Java and calculate 15 + 25 and (2+3)*4"
    assert extract_math(goal) == ["15 + 25", "(2+3)*4"]
    assert extract_topic(goal) == "Java"


def test_plan_uses_two_tools_for_mixed_goal(fake_tools):
    report = make_agent().run("Research Java and calculate 15 + 25")
    assert report["status"] == "completed"
    tools = {s["tool"] for s in report["steps"]}
    assert {"calculator", "web_search", "fetch_url"} <= tools
    assert report["tool_results"]["calculator"]["result"] == 40


def test_ambiguous_goal_asks_for_clarification(fake_tools):
    report = make_agent().run("???")
    assert report["status"] == "needs_clarification"
    assert fake_tools == []          # no tool was called on a vague goal


# ---- recovery -------------------------------------------------------------

def test_transient_failure_is_retried(fake_tools):
    report = make_agent().run("Research Java simulate failure")
    assert report["status"] == "completed"
    search = [s for s in report["steps"] if s["tool"] == "web_search"][0]
    assert search["attempts"] == 2
    assert report["recovery_log"][0]["action"].startswith("retry")


def test_hard_failure_falls_back_to_wikipedia(fake_tools):
    report = make_agent().run("Research Java simulate hard failure")
    assert report["status"] == "completed"
    used = [s["tool"] for s in report["steps"]]
    assert used.count("web_search") == 2          # original + rephrased
    assert "wikipedia_summary" in used
    assert any("Wikipedia" in r["action"] for r in report["recovery_log"])
    assert report["tool_results"]["web_search"]["source_tool"] == "wikipedia_summary"


def test_empty_results_trigger_rephrase(monkeypatch, fake_tools):
    def search(query):
        if query == "Rust":
            return {"success": True, "query": query, "results": []}
        return ok_search(query)
    monkeypatch.setitem(agent_module.TOOLS, "web_search",
                        {**agent_module.TOOLS["web_search"], "fn": search})
    report = make_agent().run("Research Rust")
    assert report["status"] == "completed"
    assert any("rephrased" in r["action"] for r in report["recovery_log"])


def test_total_failure_is_reported_not_hidden(monkeypatch):
    def boom(**kw):
        raise RuntimeError("down")
    for name in ("web_search", "wikipedia_summary"):
        monkeypatch.setitem(agent_module.TOOLS, name,
                            {**agent_module.TOOLS[name], "fn": boom})
    report = make_agent().run("Research Java and calculate 2 + 2")
    assert report["status"] == "partial"
    assert report["tool_results"]["calculator"]["result"] == 4
    assert report["tool_results"]["web_search"]["error"]


def test_calculator_error_does_not_crash(fake_tools):
    report = make_agent().run("calculate 5 / 0")
    assert report["status"] == "failed"
    assert "zero" in report["tool_results"]["calculator"]["error"].lower()


def test_optional_step_failure_is_graceful(monkeypatch, fake_tools):
    monkeypatch.setitem(agent_module.TOOLS, "fetch_url",
                        {**agent_module.TOOLS["fetch_url"],
                         "fn": lambda url: {"success": False, "error": "403",
                                            "retryable": False}})
    report = make_agent().run("Research Java")
    assert report["status"] == "completed"
    assert any(e["event"] == "degraded" for e in report["execution_log"])


def test_fault_injector_counts_down():
    fault = FaultInjector({"web_search": 1})
    with pytest.raises(TimeoutError):
        fault.check("web_search")
    fault.check("web_search")        # second call passes


# ---- LLM planner (fake model, no key) -------------------------------------

def test_llm_plan_is_validated():
    good = json.dumps({"steps": [
        {"description": "d", "tool": "web_search", "args": {"query": "q"}}]})
    assert LLMPlanner(generate=lambda p: good).plan("g")[0].tool == "web_search"


@pytest.mark.parametrize("bad", [
    "not json",
    json.dumps({"steps": [{"tool": "rm_rf", "args": {"x": "1"}}]}),
    json.dumps({"steps": [{"tool": "calculator", "args": {"wrong": "1"}}]}),
])
def test_invalid_llm_plan_falls_back(bad):
    planner = LLMPlanner(generate=lambda p: bad)
    steps = planner.plan("Research Java")
    assert steps and steps[0].tool == "web_search"
    assert "fell back" in planner.name


def test_llm_synthesis_failure_falls_back(fake_tools):
    def generate(prompt):
        if "Decompose" in prompt:
            return json.dumps({"steps": [
                {"description": "d", "tool": "web_search", "args": {"query": "q"}}]})
        return "garbage"
    report = Agent(planner=LLMPlanner(generate=generate), sleep=lambda _: None).run("q")
    assert report["status"] == "completed"
    assert "Extractive summary" in report["final_answer"]
