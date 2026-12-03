"""Goal-driven research agent: plan -> act -> observe -> recover -> report."""

import json
import logging
import re
import time
from collections import defaultdict, deque
from datetime import datetime, timezone

from planner import Step, get_planner
from tools import TOOLS

log = logging.getLogger("agent")

MAX_ATTEMPTS = 2   # tries per step for retryable (transient) errors
MAX_REPLANS = 3    # how many times the plan may be repaired per goal


class FaultInjector:
    """Makes the first N calls of a tool raise TimeoutError.

    This is a *real* failure inside the tool call path (not a skipped call), so
    the retry / rephrase / fallback logic is exercised for real.
    """

    def __init__(self, failures=None):
        self.remaining = dict(failures or {})

    @classmethod
    def from_goal(cls, goal):
        text = goal.lower()
        if "simulate hard failure" in text:
            return cls({"web_search": 4})   # exhausts retries + rephrase -> Wikipedia
        if "simulate failure" in text or "test recovery" in text:
            return cls({"web_search": 1})   # a retry fixes it
        return cls()

    def check(self, tool):
        if self.remaining.get(tool, 0) > 0:
            self.remaining[tool] -= 1
            raise TimeoutError(f"[injected fault] {tool} timed out")


class Agent:
    def __init__(self, planner=None, fault=None, sleep=time.sleep, on_event=None):
        self.planner = planner or get_planner()
        self.fault = fault
        self.sleep = sleep
        self.on_event = on_event
        self.trace = []

    # ---- tracing --------------------------------------------------------

    def _event(self, kind, **data):
        entry = {"t": datetime.now(timezone.utc).strftime("%H:%M:%S"),
                 "event": kind, **data}
        self.trace.append(entry)
        log.info("%s %s", kind, json.dumps(data, default=str)[:300])
        if self.on_event:
            self.on_event(entry)

    # ---- single step ----------------------------------------------------

    def _resolve_args(self, step, done):
        args = {}
        for key, value in step.args.items():
            if value == "$top_url":
                urls = [r.get("url") for s in reversed(done)
                        if s.status == "success"
                        for r in s.output.get("results", []) if r.get("url")]
                if not urls:
                    raise LookupError("no URL available from earlier steps")
                value = urls[0]
            args[key] = value
        return args

    @staticmethod
    def _validate(tool, result):
        """Treat 'successful but useless' output as a failure too."""
        if not result.get("success"):
            return result
        if tool in ("web_search", "wikipedia_summary") and not result.get("results"):
            return {**result, "success": False, "retryable": False,
                    "error": "Tool returned no results."}
        return result

    def _call(self, step, args):
        try:
            if self.fault:
                self.fault.check(step.tool)
            result = TOOLS[step.tool]["fn"](**args)
        except TimeoutError as error:
            result = {"success": False, "error": str(error), "retryable": True}
        except Exception as error:   # a tool must never crash the agent
            result = {"success": False, "error": f"{type(error).__name__}: {error}",
                      "retryable": False}
        return self._validate(step.tool, result)

    def _execute(self, step, done, recovery_log):
        try:
            args = self._resolve_args(step, done)
        except LookupError as error:
            step.status, step.error = "skipped", str(error)
            self._event("step_skipped", step=step.id, reason=step.error)
            return False

        for attempt in range(1, MAX_ATTEMPTS + 1):
            step.attempts = attempt
            self._event("tool_call", step=step.id, tool=step.tool, args=args,
                        attempt=attempt)
            result = self._call(step, args)

            if result.get("success"):
                step.status, step.output, step.error = "success", result, ""
                self._event("observation", step=step.id, status="ok",
                            summary=self._summarise(step.tool, result))
                return True

            step.error = result.get("error", "unknown error")
            self._event("observation", step=step.id, status="error",
                        error=step.error, retryable=result.get("retryable", False))

            if result.get("retryable") and attempt < MAX_ATTEMPTS:
                recovery_log.append({"failed_step": step.id, "error": step.error,
                                     "action": "retry same call with backoff"})
                self._event("recovery", step=step.id,
                            action=f"transient error -> retrying (attempt {attempt + 1})")
                self.sleep(0.5 * attempt)
                continue
            break

        step.status = "failed"
        return False

    @staticmethod
    def _summarise(tool, result):
        if tool == "calculator":
            return f"{result['expression']} = {result['result']}"
        if tool == "fetch_url":
            return f"read {len(result.get('text', ''))} chars from {result['url']}"
        return f"{len(result.get('results', []))} results"

    # ---- main loop ------------------------------------------------------

    def run(self, goal):
        started = time.time()
        self.trace = []
        if self.fault is None:
            self.fault = FaultInjector.from_goal(goal)

        self._event("goal", goal=goal, planner=self.planner.name)
        steps = self.planner.plan(goal)

        if not steps:
            self._event("clarification_needed",
                        reason="could not find a calculation or topic in the goal")
            return self._report(goal, [], [], [], started, "")

        initial_plan = [f"{s.id}. {s.description} [{s.tool}]" for s in steps]
        self._event("plan", steps=initial_plan)

        queue, done, recovery_log = deque(steps), [], []
        tried = defaultdict(set)
        next_id, replans = len(steps) + 1, 0

        while queue:
            step = queue.popleft()
            if step.id == 0:
                step.id, next_id = next_id, next_id + 1
            tried[step.origin].add((step.tool, next(iter(step.args.values()), "")))

            ok = self._execute(step, done, recovery_log)
            done.append(step)
            if ok or step.status == "skipped":
                continue
            if step.optional:
                self._event("degraded",
                            note=f"optional step {step.id} failed; continuing without it")
                continue
            if replans >= MAX_REPLANS:
                self._event("give_up", step=step.id, reason="replan budget exhausted")
                continue

            alt = self.planner.replan(goal, step, tried[step.origin])
            if alt is None:
                self._event("give_up", step=step.id, reason="no alternative strategy left")
                continue
            replans += 1
            alt.id = 0
            queue.appendleft(alt)
            recovery_log.append({"failed_step": step.id, "error": step.error,
                                 "action": alt.description})
            self._event("replan", failed_step=step.id, error=step.error,
                        new_step=f"{alt.description} [{alt.tool}]")

        answer = self.planner.synthesize(goal, done)
        return self._report(goal, steps, done, recovery_log, started, answer)

    # ---- reporting ------------------------------------------------------

    def _report(self, goal, planned, done, recovery_log, started, answer):
        groups = defaultdict(list)
        for s in done:
            if not s.optional:
                groups[s.origin].append(s)
        ok_groups = sum(any(s.status == "success" for s in g) for g in groups.values())

        if not planned:
            status = "needs_clarification"
            summary = ("I couldn't find anything to calculate or research in that "
                       "goal. Try e.g. 'Research quantum computing and calculate 12 * 7'.")
        elif ok_groups == len(groups):
            status = "completed"
            summary = f"Completed all {len(groups)} task{'s' if len(groups) != 1 else ''}."
        elif ok_groups:
            status = "partial"
            summary = f"Completed {ok_groups} of {len(groups)} tasks; see failures below."
        else:
            status, summary = "failed", "No task could be completed."

        successes = [s for s in done if s.status == "success"]
        calcs = [{"expression": s.output["expression"], "result": s.output["result"]}
                 for s in successes if s.tool == "calculator"]
        calc_errors = [s.error for s in done if s.tool == "calculator" and s.status == "failed"]
        search = next((s for s in successes
                       if s.tool in ("web_search", "wikipedia_summary")), None)
        search_failed = [s for s in done if s.tool in ("web_search", "wikipedia_summary")]

        tool_results = {}
        if calcs or calc_errors:
            tool_results["calculator"] = (
                {**calcs[0]} if calcs else {"error": calc_errors[0]})
            tool_results["calculations"] = calcs
        if search:
            tool_results["web_search"] = {
                "query": search.args.get("query") or search.args.get("topic"),
                "source_tool": search.tool,
                "results": search.output["results"][:5]}
        elif search_failed:
            tool_results["web_search"] = {
                "query": search_failed[0].args.get("query"),
                "error": search_failed[-1].error, "results": []}

        sources = []
        for s in successes:
            for r in s.output.get("results", []):
                if r.get("url") and r["url"] not in sources:
                    sources.append(r["url"])

        return {
            "agent": "StudyBuddy AI",
            "goal": goal,
            "status": status,
            "summary": summary,
            "planner": self.planner.name,
            "plan": [f"{s.description}" for s in planned],
            "steps": [{"id": s.id, "description": s.description, "tool": s.tool,
                       "args": s.args, "status": s.status, "attempts": s.attempts,
                       "error": s.error} for s in done],
            "final_answer": answer,
            "sources": sources,
            "tool_results": tool_results,
            "recovery_log": recovery_log,
            "execution_log": self.trace,
            "duration_s": round(time.time() - started, 2),
        }


def run_agent(goal, **kwargs):
    return Agent(**kwargs).run(goal)


def create_plan(goal):
    """Backward-compatible entry point: returns the report as a JSON string."""
    return json.dumps(run_agent(goal), indent=2, default=str)


def render_markdown(report):
    """Human-readable version of the report (used for CLI and sample logs)."""
    out = [f"# Agent report", "", f"**Goal:** {report['goal']}",
           f"**Status:** {report['status']} - {report['summary']}",
           f"**Planner:** {report['planner']}  |  **Duration:** {report['duration_s']}s",
           "", "## Plan"]
    out += [f"{i}. {p}" for i, p in enumerate(report["plan"], 1)] or ["(none)"]
    out += ["", "## Execution trace"]
    for e in report["execution_log"]:
        extra = {k: v for k, v in e.items() if k not in ("t", "event")}
        out.append(f"- `{e['t']}` **{e['event']}** {json.dumps(extra, default=str)}")
    out += ["", "## Steps"]
    for s in report["steps"]:
        err = f" - error: {s['error']}" if s["error"] else ""
        out.append(f"- step {s['id']} `{s['tool']}` {s['status']} "
                   f"(attempts: {s['attempts']}){err}")
    out += ["", "## Final answer", report["final_answer"] or "_none_"]
    if report["sources"]:
        out += ["", "## Sources"] + [f"- {u}" for u in report["sources"]]
    return "\n".join(out)
