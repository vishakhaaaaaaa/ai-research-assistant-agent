
# StudyBuddy AI - Design Notes

## 1. Design Approach

StudyBuddy AI is a goal-driven research assistant prototype designed to demonstrate task planning, tool usage, execution, and recovery.

The project follows a modular architecture. The frontend collects the user's goal, Flask handles the request, and the agent decides which tools are required.

The agent currently uses a rule-based planning approach to keep execution simple, predictable, and easy to understand.

## 2. Design Decisions

### Modular Tool Design
The calculator and web search are implemented as separate tools. This makes it easier to maintain existing tools and add new tools in the future.

### Visible Planning
The agent creates a plan before executing the task. This helps users understand the steps taken by the agent.

### Multiple Tool Execution
The agent can use more than one tool for a single goal. For example, it can research Java and calculate an arithmetic expression in the same task.

### Failure Recovery
A controlled search failure is used to demonstrate recovery. The agent attempts another search using an alternate query.

### User-Friendly Interface
The Flask application serves a simple web interface with a pastel StudyBuddy AI theme. Results are displayed in readable cards instead of exposing the complete technical report.

## 3. Limitations

- The planner is rule-based and does not yet perform full autonomous reasoning.
- The agent supports only the task patterns implemented in its current logic.
- Web search depends on internet connectivity and the availability of search results.
- Search results may not always be relevant or complete.
- Failure recovery is demonstrated through a controlled test scenario.
- The calculator supports only the arithmetic expressions handled by its implementation.
- The current system does not provide detailed conversational answers for every possible question.

## 4. Future Scope

- Integrate an LLM-based planner for flexible goal understanding.
- Add more tools such as document search, Wikipedia, and weather search.
- Improve tool selection and multi-step task execution.
- Add safer calculator expression handling.
- Add automated tests for tools, planning, and recovery.
- Improve search result summarization.
- Store execution history and allow users to download reports.

## 5. Conclusion

StudyBuddy AI demonstrates the core workflow of a tool-using agent: receiving a goal, planning steps, executing tools, handling a failure, and presenting a structured result.

The prototype provides a foundation for building a more capable autonomous research assistant.
