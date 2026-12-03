import json
import logging

from flask import Flask, jsonify, render_template, request

from agent import run_agent

logging.basicConfig(filename="agent.log", level=logging.INFO,
                    format="%(asctime)s %(name)s %(message)s")

app = Flask(__name__)
MAX_GOAL_CHARS = 500


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/run-agent", methods=["POST"])
def run():
    data = request.get_json(silent=True) or {}
    goal = str(data.get("goal", "")).strip()

    if not goal:
        return jsonify({"result": "Please enter your goal."}), 400
    if len(goal) > MAX_GOAL_CHARS:
        return jsonify({"result": f"Goal is too long (max {MAX_GOAL_CHARS} characters)."}), 400

    try:
        report = run_agent(goal)
    except Exception:
        logging.exception("agent crashed")
        return jsonify({"result": "Something went wrong inside the agent."}), 500

    return jsonify({"result": json.dumps(report, default=str)})


if __name__ == "__main__":
    app.run()
