"""Planners: turn a goal into steps, repair plans after failures, write answers.

Two implementations share one interface:

* LLMPlanner       - Gemini does the decomposition / replanning / synthesis.
                     Its output is validated; anything invalid falls back.
* HeuristicPlanner - deterministic, no API key needed. Used as the fallback and
                     in tests, so the agent always works offline from the LLM.
"""

import json
import logging
import os
import re
from dataclasses import dataclass, field

from tools import TOOLS

log = logging.getLogger("agent.planner")

MAX_STEPS = 8

MATH_RE = re.compile(
    r"(?<![\w.])\(*\s*\d+(?:\.\d+)?\s*\)*"
    r"(?:\s*(?:\*\*|//|[+\-*/%])\s*\(*\s*\d+(?:\.\d+)?\s*\)*)+"
)
FILLER_RE = re.compile(
    r"\b(simulate (hard )?failure|test recovery|please|calculate|compute|"
    r"research|search( for)?|find( out)?( information)?( about)?|"
    r"tell me about|information about|summari[sz]e|explain|and|also|then)\b",
    re.IGNORECASE,
)


@dataclass
class Step:
    id: int
    description: str
    tool: str
    args: dict
    optional: bool = False        # failure of an optional step is not fatal
    origin: int = 0               # id of the original step this one repairs
    status: str = "pending"       # pending|success|failed|skipped
    attempts: int = 0
    output: dict = field(default_factory=dict)
    error: str = ""


def extract_math(goal):
    return [m.group(0).strip() for m in MATH_RE.finditer(goal)]


def extract_topic(goal):
    text = MATH_RE.sub(" ", goal)
    text = FILLER_RE.sub(" ", text)
    text = re.sub(r"[^\w\s\-+#.']", " ", text)
    return re.sub(r"\s+", " ", text).strip(" .")


class HeuristicPlanner:
    name = "heuristic"

    def plan(self, goal):
        steps, n = [], 0

        def add(**kw):
            nonlocal n
            n += 1
            steps.append(Step(id=n, origin=n, **kw))

        for expr in extract_math(goal):
            add(description=f"Calculate {expr}", tool="calculator",
                args={"expression": expr})

        topic = extract_topic(goal)
        if len(re.findall(r"[A-Za-z]{2,}", topic)) >= 1:
            add(description=f"Search the web for '{topic}'",
                tool="web_search", args={"query": topic})
            add(description="Read the best search result for more detail",
                tool="fetch_url", args={"url": "$top_url"}, optional=True)
        return steps

    def replan(self, goal, failed, tried_tools_args):
        """Return one alternative step for a failed step, or None."""
        topic = failed.args.get("query") or failed.args.get("topic")
        topic = re.sub(r"\s+overview$", "", topic or "")
        if failed.tool == "web_search" and topic:
            alt_query = f"{topic} overview"
            if ("web_search", alt_query) not in tried_tools_args:
                return Step(id=0, origin=failed.origin,
                            description=f"Retry search with a rephrased query '{alt_query}'",
                            tool="web_search", args={"query": alt_query})
            if ("wikipedia_summary", topic) not in tried_tools_args:
                return Step(id=0, origin=failed.origin,
                            description=f"Fall back to Wikipedia for '{topic}'",
                            tool="wikipedia_summary", args={"topic": topic})
        return None

    def synthesize(self, goal, steps):
        lines = []
        for s in steps:
            if s.status != "success":
                continue
            if s.tool == "calculator":
                lines.append(f"- **{s.output['expression']} = {s.output['result']}**")
            elif s.tool in ("web_search", "wikipedia_summary"):
                for r in s.output.get("results", [])[:3]:
                    snippet = (r.get("snippet") or "").strip()
                    lines.append(f"- {r.get('title')}: {snippet} ({r.get('url')})")
            elif s.tool == "fetch_url":
                lines.append(f"- Page excerpt: {s.output.get('text', '')[:500]}")
        if not lines:
            return "No result could be produced."
        return ("Extractive summary (no LLM configured, so snippets are shown "
                "as retrieved):\n" + "\n".join(lines))


class LLMPlanner:
    """Gemini-backed planner. ``generate`` is injectable so tests need no key."""

    def __init__(self, generate=None, model=None):
        self.model = model or os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
        self.name = f"llm:{self.model}"
        self.generate = generate or self._gemini_generate
        self.fallback = HeuristicPlanner()

    def _gemini_generate(self, prompt):
        from google import genai
        from google.genai import types

        client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
        response = client.models.generate_content(
            model=self.model,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json", temperature=0.2),
        )
        return response.text

    # ---- helpers --------------------------------------------------------

    @staticmethod
    def _tool_doc():
        return "\n".join(
            f"- {name}({', '.join(t['args'])}): {t['description']}"
            for name, t in TOOLS.items())

    @staticmethod
    def parse_steps(raw, first_id=1):
        """Validate LLM JSON. Raises ValueError on anything unsafe/invalid."""
        data = json.loads(raw)
        items = data["steps"] if isinstance(data, dict) else data
        if not isinstance(items, list) or not items:
            raise ValueError("no steps")
        steps = []
        for i, item in enumerate(items[:MAX_STEPS]):
            tool, args = item.get("tool"), item.get("args", {})
            if tool not in TOOLS:
                raise ValueError(f"unknown tool {tool!r}")
            if set(args) != set(TOOLS[tool]["args"]):
                raise ValueError(f"bad args for {tool}: {sorted(args)}")
            sid = first_id + i
            steps.append(Step(
                id=sid, origin=sid, tool=tool,
                args={k: str(v) for k, v in args.items()},
                description=str(item.get("description", f"Run {tool}"))[:200],
                optional=bool(item.get("optional", False))))
        return steps

    # ---- interface ------------------------------------------------------

    def plan(self, goal):
        prompt = (
            "You are the planner of a tool-using research agent.\n"
            f"Goal: {goal}\n\nAvailable tools:\n{self._tool_doc()}\n\n"
            "Decompose the goal into at most 6 ordered steps. Return JSON "
            '{"steps":[{"description":str,"tool":str,"args":{...},'
            '"optional":bool}]}. Use only the tools above, with exactly the '
            "listed argument names. Use each arithmetic expression as a "
            "separate calculator step. Mark enrichment steps optional.")
        try:
            return self.parse_steps(self.generate(prompt))
        except Exception as error:
            log.warning("LLM plan failed (%s); using heuristic planner", error)
            self.name = f"{self.name} (plan fell back to heuristic)"
            return self.fallback.plan(goal)

    def replan(self, goal, failed, tried_tools_args):
        prompt = (
            f"Goal: {goal}\nA step failed.\nTool: {failed.tool}\n"
            f"Args: {json.dumps(failed.args)}\nError: {failed.error}\n"
            f"Already tried (tool, input): {sorted(tried_tools_args)}\n\n"
            f"Available tools:\n{self._tool_doc()}\n\n"
            "Propose ONE different step that could still achieve the same "
            'sub-goal. Return JSON {"steps":[{...one step...}]}. Never repeat '
            "something already tried.")
        try:
            step = self.parse_steps(self.generate(prompt))[0]
            key = (step.tool, next(iter(step.args.values())))
            if key in tried_tools_args:
                raise ValueError("LLM repeated a tried action")
            step.origin = failed.origin
            step.id = 0
            return step
        except Exception as error:
            log.warning("LLM replan failed (%s); using heuristic", error)
            return self.fallback.replan(goal, failed, tried_tools_args)

    def synthesize(self, goal, steps):
        observations = []
        for s in steps:
            if s.status == "success":
                observations.append({"tool": s.tool, "args": s.args,
                                     "output": s.output})
        prompt = (
            f"Goal: {goal}\n\nTool observations (JSON):\n"
            f"{json.dumps(observations, default=str)[:12000]}\n\n"
            "Write the final answer in Markdown: a brief direct answer, then "
            "bullet points. Use ONLY facts from the observations and mention "
            "the source URL for each claim. If something could not be "
            'determined, say so. Return JSON {"answer": "<markdown>"}.')
        try:
            answer = json.loads(self.generate(prompt))["answer"]
            if not isinstance(answer, str) or not answer.strip():
                raise ValueError("empty answer")
            return answer
        except Exception as error:
            log.warning("LLM synthesis failed (%s); using extractive summary", error)
            return self.fallback.synthesize(goal, steps)


def get_planner():
    """Gemini if GEMINI_API_KEY is set, otherwise the deterministic planner."""
    if os.getenv("GEMINI_API_KEY"):
        return LLMPlanner()
    return HeuristicPlanner()
