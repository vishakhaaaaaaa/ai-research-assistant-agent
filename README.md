# StudyBuddy AI - Research Assistant Agent

An autonomous, tool-using agent. Give it a high-level goal; it **plans**, **calls tools**, **recovers from failures**, and returns a **structured report** (JSON + Markdown) with a full trace.

![architecture](docs/architecture.png)

## What it does

1. Takes a natural-language goal (web UI or CLI).
2. **Plans**: decomposes it into ordered steps (Gemini LLM if `GEMINI_API_KEY` is set, otherwise a deterministic heuristic planner). LLM output is schema-validated; invalid plans fall back automatically.
3. **Acts** with 4 tools: `calculator` (AST-based, no `eval`), `web_search` (DuckDuckGo), `fetch_url` (reads a page, SSRF-guarded), `wikipedia_summary`.
4. **Self-corrects**:
   - transient error (timeout) -> retry with backoff
   - empty / failed result -> replan: rephrase query, then switch tool (web search -> Wikipedia)
   - optional step fails -> continue gracefully; required step unrecoverable -> reported as `partial`/`failed`, never hidden
   - vague goal -> `needs_clarification` instead of guessing
5. **Reports**: status, plan, per-step attempts/errors, timestamped trace, recovery log, final answer, sources.

## Setup

```bash
git clone https://github.com/vishakhaaaaaaa/ai-research-assistant-agent.git
cd ai-research-assistant-agent
pip install -r requirements.txt
export GEMINI_API_KEY=your_key   # optional; without it the heuristic planner is used
```

### Run

```bash
python app.py                                        # web UI at http://127.0.0.1:5000
python main.py "Research quantum computing and calculate 12 * 7"   # CLI (live trace)
python main.py "..." --json                          # JSON report
python run_samples.py                                # regenerate samples/ (live)
pytest -q                                            # tests (no internet needed)
```

In GitHub Codespaces, open the **Ports** tab for port 5000.

### Deliberate failure demos

Add a phrase to any goal. A real `TimeoutError` is injected into the tool call path:

| Phrase | What happens |
|---|---|
| `simulate failure` | first `web_search` times out -> **retry** succeeds |
| `simulate hard failure` | search fails 4x -> retries exhausted -> **rephrased query** fails -> **Wikipedia fallback** succeeds |

### Offline mode

`AGENT_MOCK=1` swaps network tools for placeholder data (see `mock_backend.py`). It exists only for tests/demos without internet; outputs are labelled `[MOCK]`.

## Layout

```
app.py            Flask API (/run-agent)         planner.py   LLM + heuristic planners
agent.py          control loop, retries, report  tools.py     tool implementations + registry
main.py           CLI                            mock_backend.py  offline stubs
run_samples.py    makes samples/*                test_*.py    pytest suite
docs/             architecture diagram           WRITEUP.md   design decisions & limitations
```

## Assumptions

- DuckDuckGo (via `ddgs`) and Wikipedia are the live data sources; no dataset is used.
- Without an API key the "summary" is extractive (snippets as retrieved), not an LLM-written answer.
- The Gemini path is schema-validated and unit-tested with a fake model; run it with your own key.

## Limitations

See [WRITEUP.md](WRITEUP.md).

## Author

Vishakha - [vishakhabtcsai26](https://github.com/vishakhabtcsai26)
