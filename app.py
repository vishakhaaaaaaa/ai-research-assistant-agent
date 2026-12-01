
from flask import Flask, render_template, request, jsonify
from agent import create_plan

app = Flask(__name__)


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/run-agent", methods=["POST"])
def run_agent():
    data = request.get_json()

    goal = data.get("goal", "").strip()

    if not goal:
        return jsonify({"result": "Please enter your goal."}), 400

    result = create_plan(goal)

    return jsonify({"result": result})


if __name__ == "__main__":
    app.run(debug=True)
