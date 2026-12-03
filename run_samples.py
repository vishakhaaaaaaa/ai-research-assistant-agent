"""Generate sample run transcripts into samples/.

Live (real web, run this in Codespaces for your submission):
    python run_samples.py
Offline demo (placeholder tool data, clearly labelled MOCK):
    AGENT_MOCK=1 python run_samples.py
"""

import json
import os
from pathlib import Path

from agent import Agent, render_markdown

GOALS = [
    "Research quantum computing and calculate 12 * 7",
    "Research Rust programming language simulate failure",
    "Research solid state batteries simulate hard failure",
]


def main():
    mock = os.getenv("AGENT_MOCK") == "1"
    out = Path("samples")
    out.mkdir(exist_ok=True)
    banner = ("> **MOCK MODE**: tool outputs are placeholder data for an offline "
              "demo, not real web results.\n\n" if mock else
              "> Live run: tool outputs come from real web search.\n\n")
    for i, goal in enumerate(GOALS, 1):
        report = Agent().run(goal)
        (out / f"run_{i}.md").write_text(banner + render_markdown(report))
        (out / f"run_{i}.json").write_text(json.dumps(report, indent=2, default=str))
        print(f"run {i}: {report['status']} <- {goal}")


if __name__ == "__main__":
    main()
