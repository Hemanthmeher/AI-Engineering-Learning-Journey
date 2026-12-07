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

from typing import TypedDict, Literal
from langgraph.graph import StateGraph, END, START
from langgraph.types import Command, interrupt
from langgraph.checkpoint.memory import InMemorySaver

class RefundState(TypedDict):
    customer_name: str
    amount: int
    status: str
    final_message: str

def check_policy(state: RefundState):
    print(f"Checking policy for {state['customer_name']} requesting refund of ${state['amount']}")
    if state["amount"] <= 500:
        return {"status": "approved"}
    return {"status": "needs_approval"}

def human_approval(state: RefundState):
    print(f"Human approval needed for {state['customer_name']} requesting refund of ${state['amount']}")
    decision = interrupt({
        "alert": "high-value refund approval request",
        "customer_name": state["customer_name"],
        "amount": state["amount"],
        "instructions": "Please approve or deny the refund request."
    })
    if decision.lower() == "approve":
        return {"status": "approved"}
    return {"status": "denied"}

def process_refund(state: RefundState):
    if state["status"] == "approved":
        msg = f"Refund of ${state['amount']} for {state['customer_name']} has been processed."
    else:
        msg = f"Refund of ${state['amount']} for {state['customer_name']} has been denied."
    return {"final_message": msg}

def route_after_policy(state: RefundState) -> Literal["human_approval", "process_refund"]:
    if state["status"] == "needs_approval":
        return "human_approval"
    return "process_refund"

builder = StateGraph(RefundState)
builder.add_node("check_policy", check_policy)
builder.add_node("human_approval", human_approval)
builder.add_node("process_refund", process_refund)

builder.add_edge(START, "check_policy")
builder.add_conditional_edges("check_policy", route_after_policy)
builder.add_edge("human_approval", "process_refund")
builder.add_edge("process_refund", END)

memory_saver = InMemorySaver()
app = builder.compile(checkpointer=memory_saver)

config = {"configurable": {"thread_id": "001"}}

input_data = {
    "customer_name": "John Doe",
    "amount": 600,
    "status": "",
    "final_message": ""
}

result = app.invoke(input_data, config=config)
print("Paused Output:", result.get("__interrupt__"))