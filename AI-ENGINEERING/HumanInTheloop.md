# Human-in-the-Loop (HITL) in LangGraph and LangChain

## What is Human-in-the-Loop?

Human-in-the-Loop (HITL) means pausing an AI workflow or agent when it is about to take an important or irreversible action, waiting for a human decision, and then continuing from that exact point.

Real examples:
- Approving a high-value refund or payment
- Sending an external email or message
- Deleting or modifying production data
- Reviewing a risky operation before execution

If an action is safe (like reading data or a low-value check), the system can run without stopping. If it is risky, it pauses for human review.

---

## Core Building Blocks in LangGraph

To pause and resume properly, three things work together:

1. **Checkpointer (`InMemorySaver` / `MemorySaver` / persistent DB):** Saves the state when execution pauses so nothing is lost. Without a checkpointer, `interrupt()` cannot resume cleanly.
2. **`thread_id` (inside `config["configurable"]`):** Identifies which specific conversation or task run is paused. You must pass the same `thread_id` when resuming.
3. **`interrupt()` and `Command(resume=...)`:**
   - `interrupt(...)` pauses execution inside a node and sends review details out.
   - `Command(resume=...)` continues the paused run and passes the human's response back into the interrupted node.

---

## How Resume Actually Works

A common mistake is assuming code resumes strictly from the line after `interrupt(...)`.

In LangGraph, when you resume with `Command(resume=...)` and the same `thread_id`:
- The graph loads the saved checkpoint for that `thread_id`.
- The paused node runs again from the start of that node, and when it reaches `interrupt(...)`, it receives the resume value instead of pausing again.
- After that, the node returns its state update and the graph moves to the next node.

---

## Custom Workflow (`StateGraph`) vs Middleware (`HumanInTheLoopMiddleware`)





### 1. `HumanInTheLoopMiddleware` (Agent + Tools)
Use this when building a tool-calling agent with `create_agent` and want to pause before specific tools run.

Key details:
- Configured via `interrupt_on` per tool (for example, allowing `approve`, `edit`, and `reject` on a sensitive tool, and setting safe read-only tools to `False`).
- Also requires a checkpointer and `thread_id` because it relies on LangGraph interrupts under the hood.
- Note on older LangChain code: older patterns like `create_react_agent` or `create_tool_calling_agent` paired with `AgentExecutor` are legacy. Modern `create_agent` handles the agent loop directly with tools, memory, and middleware.

---

## Key Takeaways for My Projects

- Keep `interrupt()` payloads clear so the reviewer sees what is happening and what decision is expected.
- Test both paths (approved/continued vs rejected/denied) to verify state updates and final output.
- In real apps (like APIs or backends), store thread state persistently and guard against duplicate resume calls.