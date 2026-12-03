# Write-up: StudyBuddy AI agent

**Goal chosen:** research assistant (research a topic + do arithmetic) with live data from web search / Wikipedia. No dataset; all data fetched at run time.

## Design decisions
- **Plan -> act -> observe -> recover loop** (`agent.py`). The plan is a queue of typed steps; recovery inserts a repaired step at the front, so the rest of the plan continues.
- **LLM planner with a safety net.** Gemini proposes steps as JSON; I validate tool names and argument names against the registry and cap the step count. Any invalid output falls back to a heuristic planner, so the agent never depends on the model behaving.
- **Layered recovery instead of one retry:** retry transient errors (backoff) -> rephrase on empty results -> switch tool (Wikipedia) -> report honestly. Budgets (2 attempts/step, 3 replans) stop infinite loops. "Successful but empty" results count as failures.
- **Real fault injection.** `FaultInjector` raises `TimeoutError` inside the tool path, so recovery code is exercised for real (not a skipped call).
- **Safety:** calculator parses an AST (no `eval`, exponent/size limits); `fetch_url` allows only public http(s) hosts.
- **Honest status:** `completed` / `partial` / `failed` / `needs_clarification`, with per-step attempts and errors in the report.
- **Tests:** 22 pytest tests with fake tools (no internet): planning, each recovery path, total failure, optional-step degradation, LLM-output validation.

## Limitations
- Without an API key the planner is rule-based and the answer is extractive, not synthesized prose.
- Plans are linear; no parallel steps or step-to-step data passing beyond `$top_url`.
- No fact-checking across sources; answer quality depends on search snippets. DuckDuckGo scraping can be rate-limited.
- Gemini path is tested against a fake model only; sample transcripts in `samples/` made offline use `[MOCK]` data.
- Single-process, no persistence of run history.

## With more time
- Real LLM evaluation harness (goal -> expected-tool-use checks, answer grounding score).
- Parallel tool execution, per-tool circuit breakers, caching.
- Citation-grounded synthesis with claim -> source verification.
- Persistent run history and downloadable reports in the UI.
