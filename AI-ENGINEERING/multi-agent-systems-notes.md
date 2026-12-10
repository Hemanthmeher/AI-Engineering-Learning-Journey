# Multi-Agent Systems & Architectures (LangGraph Notes)

Today I covered the fundamentals of Multi-Agent Systems in LangGraph (Lectures 209 to 213). Instead of relying on a single monolithic agent to handle everything, breaking down a complex workflow across multiple specialized agents makes reasoning cleaner, reduces prompt confusion, and scales much better in real-world applications.

---

## 1. Single Agent vs. Multi-Agent Systems

When a task has too many steps or requires multiple tools, a single agent tends to lose focus, mix up instructions, or produce shallow answers.

- **Single Agent:** One LLM handles every sub-task sequentially (searching, comparing, validating, formatting). As the toolset and instructions grow, reliability drops.
- **Multi-Agent System:** The problem is divided into specialized roles, where each agent is an independent LLM paired with its own prompt and tools.

### Laptop Buying Example (Budget: Under ₹70,000)
Suppose a user asks: *"Which is the best laptop under ₹70,000?"*
Instead of one agent doing everything, we split the responsibility across four specialized worker agents:
1. **Product Search Agent:** Finds top-performing laptops within the ₹70,000 budget.
2. **Price Comparison Agent:** Checks deals, bank offers, and discounts across platforms.
3. **Review Analysis Agent:** Evaluates customer ratings, pros, and cons for the shortlisted models.
4. **Delivery Check Agent:** Verifies stock availability and delivery timelines for the user's location.

By combining outputs from each specialist, the final recommendation is far more accurate and well-reasoned.

---

## 2. Supervisor Multi-Agent Architecture

Once we have multiple agents, the main engineering question is: **who controls the workflow and decides which agent runs next?**

In a **Supervisor Architecture**, we introduce a central decision-making node—the **Supervisor Agent**.

- **Role of the Supervisor:** It acts like a team manager. It does **not** execute domain tasks or call external tools itself. Its only job is to understand the user query, route sub-tasks to the right worker agent, collect their outputs, and decide when the task is complete.
- **Execution Flow:**
  1. The user query arrives at the `supervisor_agent`.
  2. The supervisor analyzes the request and delegates the task to the most suitable worker (e.g., `research_agent`).
  3. The worker completes its part and returns the result back to the supervisor.
  4. The supervisor checks if more work is needed (e.g., routing next to `computation_agent`) or finishes by compiling the final response (`__end__`).
- **Hierarchical Supervisor:** For larger systems, a top-level supervisor can delegate to sub-supervisors, which in turn manage their own teams of worker agents.

---

## 3. Network Multi-Agent Architecture

Unlike the centralized supervisor approach, the **Network Architecture** is completely decentralized—there is **no central manager or boss agent**.

- **Peer-to-Peer Handoffs:** Every agent acts as an equal peer. Once an agent finishes its work, it directly decides which agent should take over next and hands off the state to that agent.
- **Example (Exam Preparation Assistant):**
  1. **Subject Expert Agent** identifies key syllabus topics and hands off directly to the planner.
  2. **Study Planner Agent** builds a day-by-day schedule around those topics and passes control to the question generator (or loops back to the Subject Expert if clarification is needed).
  3. **Practice Question Generator Agent** creates mock MCQs/questions and delivers the final output to the user.

---

## 4. Supervisor vs. Network: Key Takeaways

| Aspect | Supervisor Architecture | Network Architecture |
| :--- | :--- | :--- |
| **Control Flow** | Centralized — a single supervisor routes every step | Decentralized — agents hand off directly to peers |
| **Communication** | Workers only report back to the supervisor | Agents communicate directly with each other |
| **Best Use Case** | Predictable pipelines, strict ordering, clear oversight | Dynamic collaboration, flexible routing, iterative tasks |
| **Main Trade-off** | Supervisor can become a bottleneck or single point of failure | Harder to trace; risk of infinite loops without strict exit conditions |

---

## 5. System Architecture Preview (Upcoming Mini-Project)

In the next implementation step, I will build a **Supervisor Multi-Agent System** in LangGraph with the following graph structure:
- **`__start__` -> `supervisor_agent`**: Entry point that inspects the incoming query.
- **Worker Nodes (`research_agent`, `computation_agent`)**: Specialized agents that perform research or calculations and report back to the supervisor.
- **`supervisor_agent` -> `__end__`**: Once all required information is gathered, the supervisor routes to `__end__` to return the final answer.

from typing import Literal, TypedDict
from langgraph.graph import StateGraph, START, END
from node import planner_agent, tool_agent, executor_agent
from pydantic import BaseModel

class supervisedGraphInput(BaseModel):
    next_agent: Literal['planner', 'tool', 'executor']
    reason:str

class AgentState(TypedDict):
    input:str
    plan:str
    tool:str
    output:str
    tool_output: str
    next:str

def supervised_node(state:AgentState):
    if not state.get("plan"):
        decision = "planner"
    elif not state.get("tool"):
        decision = "tool"
    elif not state.get("output"):
        decision = "executor"
    else:
        decision = "FINISH"
    return {"next": decision}

def route_supervisor(state: AgentState) -> str:
    if state["next"] == "FINISH":
        return END
    return state["next"]

b=StateGraph(AgentState)
b.add_node("supervisor", supervised_node)
b.add_node("planner", planner_agent)
b.add_node("tool", tool_agent)
b.add_node("executor", executor_agent)

b.add_edge(START, "supervisor")
b.add_conditional_edges("supervisor", route_supervisor,{
    'planner': 'planner',
    'tool': 'tool',
    'executor': 'executor',
    'FINISH': END
})
b.add_edge("planner", "supervisor")
b.add_edge("tool", "supervisor")
b.add_edge("executor", "supervisor")

app=b.compile()
