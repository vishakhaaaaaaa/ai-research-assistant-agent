
import re
import json

from tools import calculator, web_search


def create_plan(goal):
    """
    A simple goal-based agent that:
    1. Creates a visible plan
    2. Executes calculator and web-search tools
    3. Recovers from search failures
    4. Returns a structured JSON report
    """

    print("\n" + "=" * 50)
    print("AI RESEARCH ASSISTANT")
    print("=" * 50)

    goal_lower = goal.lower()

    execution_log = []
    plan = []
    tool_results = {}
    recovery_log = []

    # -------------------------------------------------
    # Step 1: Identify tasks from the user's goal
    # -------------------------------------------------

    calculation_match = re.search(
        r"\d+(?:\.\d+)?\s*[\+\-\*/]\s*\d+(?:\.\d+)?",
        goal
    )

    expression = (
        calculation_match.group(0)
        if calculation_match
        else None
    )

    research_requested = any(
        word in goal_lower
        for word in [
            "research",
            "search",
            "find",
            "information",
            "explain",
            "python",
            "java",
            "summarize"
        ]
    )

    # Detect deliberate failure demonstration
    simulate_failure = (
        "simulate failure" in goal_lower
        or "test recovery" in goal_lower
    )

    # -------------------------------------------------
    # Step 2: Create a plan
    # -------------------------------------------------

    if expression:
        plan.append(
            f"Use calculator tool to evaluate: {expression}"
        )

    if research_requested:
        plan.append(
            "Search the web for relevant information"
        )

    if not plan:
        plan.append(
            "Analyze the goal and identify suitable tools"
        )

    if research_requested:
        plan.append(
            "Check search results and recover if search fails"
        )

    plan.append(
        "Prepare a structured final report"
    )

    print("\nPLANNING TRACE")
    print("-" * 50)

    for index, step in enumerate(plan, start=1):
        print(f"Step {index}: {step}")

    # -------------------------------------------------
    # Step 3: Execute calculator tool
    # -------------------------------------------------

    if expression:
        print("\n[TOOL] Calculator")

        execution_log.append({
            "step": "Calculator",
            "status": "started",
            "input": expression
        })

        try:
            calculation = calculator(expression)

            if calculation.get("success"):
                calculation_result = calculation.get("result")

                tool_results["calculator"] = {
                    "expression": expression,
                    "result": calculation_result
                }

                execution_log.append({
                    "step": "Calculator",
                    "status": "success",
                    "output": calculation_result
                })

                print(
                    f"Calculator result: "
                    f"{expression} = {calculation_result}"
                )

            else:
                error_message = calculation.get(
                    "error",
                    "Unknown calculator error"
                )

                tool_results["calculator"] = {
                    "error": error_message
                }

                execution_log.append({
                    "step": "Calculator",
                    "status": "failed",
                    "error": error_message
                })

                print(f"Calculator failed: {error_message}")

        except Exception as error:
            tool_results["calculator"] = {
                "error": str(error)
            }

            execution_log.append({
                "step": "Calculator",
                "status": "failed",
                "error": str(error)
            })

            print(f"Calculator exception: {error}")

    # -------------------------------------------------
    # Step 4: Execute web search tool
    # -------------------------------------------------

    if research_requested:
        print("\n[TOOL] Web Search")

        # Create a cleaner search query
        search_query = re.sub(
            r"\b(research|search|find information about|"
            r"calculate|please|and calculate)\b",
            "",
            goal,
            flags=re.IGNORECASE
        )

        if expression:
            search_query = search_query.replace(
                expression,
                ""
            )

        search_query = search_query.strip()

        if not search_query:
            search_query = goal

        # ---------------------------------------------
        # First attempt
        # ---------------------------------------------

        execution_log.append({
            "step": "Web Search",
            "status": "started",
            "query": search_query
        })

        search = None

        # Deliberately simulate one failure for testing
        if simulate_failure:
            print(
                "Simulated failure: "
                "first search attempt failed intentionally."
            )

            recovery_log.append({
                "failure": "Deliberately simulated search failure",
                "recovery": "Retrying with an alternate query"
            })

            execution_log.append({
                "step": "Web Search",
                "status": "simulated_failure",
                "message": "Failure injected for recovery testing"
            })

        else:
            try:
                search = web_search(search_query)

            except Exception as error:
                search = {
                    "success": False,
                    "error": str(error)
                }

        # ---------------------------------------------
        # Recovery / retry
        # ---------------------------------------------

        search_has_results = (
            search is not None
            and search.get("success")
            and search.get("results")
        )

        if not search_has_results:
            print(
                "Search failed or returned no results. "
                "Trying recovery..."
            )

            alternate_query = search_query + " official documentation"

            recovery_log.append({
                "failure": (
                    "Search failed or returned no results"
                    if not simulate_failure
                    else "Simulated first-attempt failure"
                ),
                "recovery": "Retry search with alternate query",
                "retry_query": alternate_query
            })

            execution_log.append({
                "step": "Web Search Recovery",
                "status": "retrying",
                "query": alternate_query
            })

            try:
                search = web_search(alternate_query)

            except Exception as error:
                search = {
                    "success": False,
                    "error": str(error)
                }

        # ---------------------------------------------
        # Store search output
        # ---------------------------------------------

        if (
            search
            and search.get("success")
            and search.get("results")
        ):
            formatted_results = []

            for item in search["results"][:5]:
                formatted_results.append({
                    "title": item.get("title", "Untitled"),
                    "url": item.get("url", ""),
                    "snippet": item.get("snippet", "")
                })

            tool_results["web_search"] = {
                "query": search_query,
                "results": formatted_results
            }

            execution_log.append({
                "step": "Web Search",
                "status": "success",
                "results_found": len(formatted_results)
            })

            print(
                f"Web search completed. "
                f"Found {len(formatted_results)} results."
            )

        else:
            error_message = (
                search.get("error", "No results found")
                if search
                else "Search could not be completed"
            )

            tool_results["web_search"] = {
                "query": search_query,
                "error": error_message,
                "results": []
            }

            execution_log.append({
                "step": "Web Search",
                "status": "failed_after_retry",
                "error": error_message
            })

            print(
                "Web search could not be completed "
                "even after retry."
            )

    # -------------------------------------------------
    # Step 5: Prepare final structured report
    # -------------------------------------------------

    if tool_results:
        final_status = "completed"
    else:
        final_status = "needs_more_information"

    report = {
        "agent": "AI Research Assistant",
        "goal": goal,
        "status": final_status,
        "plan": plan,
        "execution_log": execution_log,
        "tool_results": tool_results,
        "recovery_log": recovery_log,
        "summary": (
            "The agent completed the available tasks."
            if final_status == "completed"
            else "The agent could not identify a suitable tool."
        )
    }

    print("\nFINAL REPORT")
    print("-" * 50)
    print(json.dumps(report, indent=2, default=str))

    # Return JSON text so the existing website can display it
    return json.dumps(report, indent=2, default=str)
