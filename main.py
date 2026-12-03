"""CLI: python main.py "your goal" [--json] [--live]"""

import argparse
import json
import logging

from agent import Agent, render_markdown


def main():
    parser = argparse.ArgumentParser(description="StudyBuddy research agent")
    parser.add_argument("goal", nargs="?", help="what you want the agent to do")
    parser.add_argument("--json", action="store_true", help="print the JSON report")
    args = parser.parse_args()

    goal = args.goal or input("Enter your goal: ")
    logging.basicConfig(filename="agent.log", level=logging.INFO,
                        format="%(asctime)s %(name)s %(message)s")

    def live(entry):
        extra = {k: v for k, v in entry.items() if k not in ("t", "event")}
        print(f"[{entry['t']}] {entry['event']:<14} {json.dumps(extra, default=str)}")

    report = Agent(on_event=live).run(goal)
    print()
    print(json.dumps(report, indent=2, default=str) if args.json
          else render_markdown(report))


if __name__ == "__main__":
    main()
