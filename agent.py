import json
import re

from tools import calculator, web_search
from planner import create_plan as generate_llm_plan


def _fallback_plan(goal, expression):
    """Create a small deterministic plan if the LLM planner is unavailable."""
    steps = []

    if expression:
        steps.append({
            "task": f"Calculate {expression}",
            "tool": "calculator",
            "input": expression
        })

    # Conservative fallback: use web search for non-math goals too.
    if not expression or any(
        word in goal.lower()
        for word in ("research", "search", "find", "explain", "information",
                     "summarize", "what", "who", "when", "why", "how")
    ):
        steps.append({
            "task": "Search the web for information relevant to the goal",
            "tool": "web_search",
            "input": goal
        })

    if not steps:
        steps.append({
            "task": "Search the web for information relevant to the goal",
            "tool": "web_search",
            "input": goal
        })

    steps.append({
        "task": "Prepare a structured report from the tool results",
        "tool": "none",
        "input": ""
    })

    return steps


def _extract_expression(text):
    """Extract a simple arithmetic expression from a goal or planned input."""
    match = re.search(
        r"(?<![\w.])\d+(?:\.\d+)?\s*[+\-*/%]\s*\d+(?:\.\d+)?(?![\w.])",
        text or ""
    )
    return match.group(0) if match else None


def create_plan(goal):
    """
    Plan and execute a user goal with visible reasoning trace, tool calls,
    bounded search recovery, and a structured JSON report.
    """

    if not isinstance(goal, str) or not goal.strip():
        return json.dumps({
            "agent": "AI Research Assistant",
            "goal": goal,
            "status": "needs_more_information",
            "plan": [],
            "execution_log": [],
            "tool_results": {},
            "recovery_log": [],
            "summary": "Please provide a non-empty goal."
        }, indent=2)

    goal = goal.strip()
    goal_lower = goal.lower()

    print("\n" + "=" * 50)
    print("AI RESEARCH ASSISTANT")
    print("=" * 50)

    execution_log = []
    tool_results = {}
    recovery_log = []

    expression = _extract_expression(goal)

    # Assignment demo: intentionally fail the first search to demonstrate recovery.
    simulate_failure = (
        "simulate failure" in goal_lower
        or "test recovery" in goal_lower
    )

    # Ask the LLM to plan; retain a deterministic fallback for API errors.
    try:
        planned_steps = generate_llm_plan(goal)
        planner_used = "gemini"
    except Exception as error:
        print(f"LLM planner unavailable: {error}")
        print("Using rule-based fallback planner.")
        planned_steps = _fallback_plan(goal, expression)
        planner_used = "rule_based_fallback"

    # Validate the plan again at the execution boundary.
    allowed_tools = {"web_search", "calculator", "none"}
    validated_steps = []

    for step in planned_steps[:5]:
        if not isinstance(step, dict):
            continue

        tool_name = step.get("tool")
        task = str(step.get("task", "")).strip()
        tool_input = str(step.get("input", "")).strip()

        if tool_name not in allowed_tools or not task:
            continue

        if tool_name == "calculator":
            tool_input = _extract_expression(tool_input) or expression or tool_input

        if tool_name == "web_search" and not tool_input:
            tool_input = goal

        validated_steps.append({
            "task": task,
            "tool": tool_name,
            "input": tool_input
        })

    if not validated_steps:
        validated_steps = _fallback_plan(goal, expression)
        planner_used = "rule_based_fallback"

    print("\nPLANNING TRACE")
    print("-" * 50)
    for index, step in enumerate(validated_steps, start=1):
        print(
            f"Step {index}: {step['task']} "
            f"[tool={step['tool']}, input={step['input']}]"
        )

    # Execute the tools selected by the planner, not keyword-based conditions.
    search_failure_injected = False
    tool_execution_statuses = []

    for index, step in enumerate(validated_steps, start=1):
        tool_name = step["tool"]
        task = step["task"]
        tool_input = step["input"]

        if tool_name == "none":
            execution_log.append({
                "step": index,
                "task": task,
                "tool": "none",
                "status": "completed",
                "message": "Reasoning/summarization step recorded."
            })
            continue

        execution_log.append({
            "step": index,
            "task": task,
            "tool": tool_name,
            "status": "started",
            "input": tool_input
        })

        print(f"\n[TOOL] {tool_name}: {tool_input}")

        if tool_name == "calculator":
            try:
                calculation = calculator(tool_input)
            except Exception as error:
                calculation = {"success": False, "error": str(error)}

            if calculation.get("success"):
                result_item = {
                    "task": task,
                    "expression": tool_input,
                    "result": calculation.get("result")
                }
                tool_results.setdefault("calculator", []).append(result_item)
                execution_log.append({
                    "step": index,
                    "tool": "calculator",
                    "status": "success",
                    "output": calculation.get("result")
                })
                tool_execution_statuses.append("success")
                print(f"Calculator result: {calculation.get('result')}")
            else:
                error_message = calculation.get("error", "Calculator failed")
                tool_results.setdefault("calculator", []).append({
                    "task": task,
                    "expression": tool_input,
                    "error": error_message
                })
                execution_log.append({
                    "step": index,
                    "tool": "calculator",
                    "status": "failed",
                    "error": error_message
                })
                tool_execution_statuses.append("failed")
            continue

        if tool_name == "web_search":
            search_query = tool_input or goal
            search = None

            # Inject exactly one failure for the requested recovery demo.
            if simulate_failure and not search_failure_injected:
                search_failure_injected = True
                search = {
                    "success": False,
                    "error": "Intentional failure injection for recovery test"
                }
                execution_log.append({
                    "step": index,
                    "tool": "web_search",
                    "status": "simulated_failure",
                    "query": search_query
                })
                recovery_log.append({
                    "failure": "First search attempt intentionally failed",
                    "recovery": "Retry with an alternate query"
                })
            else:
                try:
                    search = web_search(search_query)
                except Exception as error:
                    search = {"success": False, "error": str(error)}

            search_ok = (
                search
                and search.get("success")
                and bool(search.get("results"))
            )

            if not search_ok:
                alternate_query = f"{search_query} official documentation".strip()
                execution_log.append({
                    "step": index,
                    "tool": "web_search",
                    "status": "retrying",
                    "query": alternate_query
                })
                recovery_log.append({
                    "failure": search.get("error", "Search returned no results")
                    if search else "Search did not return a response",
                    "recovery": "Retry once with an alternate query",
                    "retry_query": alternate_query
                })

                try:
                    search = web_search(alternate_query)
                except Exception as error:
                    search = {"success": False, "error": str(error)}

                search_ok = (
                    search
                    and search.get("success")
                    and bool(search.get("results"))
                )

            if search_ok:
                formatted_results = [
                    {
                        "title": item.get("title") or "Untitled",
                        "url": item.get("url") or "",
                        "snippet": item.get("snippet") or ""
                    }
                    for item in search["results"][:5]
                ]
                tool_results.setdefault("web_search", []).append({
                    "task": task,
                    "query": search_query,
                    "results": formatted_results
                })
                execution_log.append({
                    "step": index,
                    "tool": "web_search",
                    "status": "success",
                    "results_found": len(formatted_results)
                })
                tool_execution_statuses.append("success")
                print(f"Search completed: {len(formatted_results)} results.")
            else:
                error_message = (
                    search.get("error", "No results after retry")
                    if search else "Search failed without a response"
                )
                tool_results.setdefault("web_search", []).append({
                    "task": task,
                    "query": search_query,
                    "error": error_message,
                    "results": []
                })
                execution_log.append({
                    "step": index,
                    "tool": "web_search",
                    "status": "failed_after_retry",
                    "error": error_message
                })
                tool_execution_statuses.append("failed")

    if not tool_execution_statuses:
        final_status = "completed" if validated_steps else "needs_more_information"
    elif all(status == "success" for status in tool_execution_statuses):
        final_status = "completed"
    elif any(status == "success" for status in tool_execution_statuses):
        final_status = "partially_completed"
    else:
        final_status = "failed"

    summary_by_status = {
        "completed": "All selected tool tasks completed successfully.",
        "partially_completed": "Some tasks completed, but one or more tools failed.",
        "failed": "The selected tool tasks failed, including after recovery attempts.",
        "needs_more_information": "The agent could not create an executable plan."
    }

    report = {
        "agent": "AI Research Assistant",
        "goal": goal,
        "status": final_status,
        "planner": planner_used,
        "plan": validated_steps,
        "execution_log": execution_log,
        "tool_results": tool_results,
        "recovery_log": recovery_log,
        "summary": summary_by_status[final_status]
    }

    print("\nFINAL REPORT")
    print("-" * 50)
    print(json.dumps(report, indent=2, default=str))

    return json.dumps(report, indent=2, default=str)
