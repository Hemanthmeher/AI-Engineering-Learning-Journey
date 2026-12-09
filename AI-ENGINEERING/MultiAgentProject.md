# Multi-Agent Task Automation System Notes (Lectures 222 - 228)

## Overview
Instead of building one big prompt that tries to plan, pick tools, and generate the final response all at once, we split the responsibility across three focused agents sharing a common state dictionary. Each agent reads what it needs from the state, runs its step, and writes its output back to the state.

---

## 1. What Multi-Agent Collaboration Actually Means (Lectures 222 - 223)
A single agent handles everything in one loop, which gets messy when tasks need planning, decision-making, and execution. In this multi-agent setup, the workflow is divided into three clear roles:

1. **Planner Agent (Thinking):** Breaks the user task into clear, ordered steps before taking any action.
2. **Tool Selection Agent (Decision Making):** Looks at the user request and picks the right capability (`email`, `linkedin`, `summary`, or `general`).
3. **Executor Agent (Action):** Takes both the plan from the planner and the selected tool from the tool agent, then generates the final output.

Each node communicates through a shared state dictionary rather than calling each other directly.

---

## 2. Project Folder Structure (Lecture 224)
Keeping files separated makes the graph easy to maintain and debug:

- `.env` — Stores `GROQ_API_KEY`.
- `tools.py` — Holds the actual action functions (`email_tool`, `linkedin_tool`, `summary_tool`).
- `nodes.py` — Defines the agent functions (`planner_agent`, `tool_agent`, `executor_agent`) and LLM setup.
- `graph.py` — Connects the nodes together using LangGraph `StateGraph` (upcoming lecture).

---

## 3. Environment Setup and LLM Initialization (Lecture 225)
We load the API key from `.env` using `override=True` so that any stale system-level environment variable is ignored and the latest `.env` value is always used. `temperature=0` keeps responses consistent and predictable.

```python
from langchain_groq import ChatGroq
from langchain_core.messages import HumanMessage
from dotenv import load_dotenv
import os

load_dotenv(dotenv_path=".env", override=True)

llm = ChatGroq(
    model="llama-3.1-8b-instant",
    groq_api_key=os.getenv("GROQ_API_KEY"),
    temperature=0
)
```

---

## 4. Planner Agent (Lecture 225)
The planner does not execute the task. Its only job is to read `state["input"]` and return a step-by-step plan under the `"plan"` key.

```python
def planner_agent(state):
    user_input = state["input"]

    prompt = f"""
You are a planner agent.

Break this task into clear steps:

Task: {user_input}
"""

    response = llm.invoke([HumanMessage(content=prompt)])

    return {"plan": response.content}
```

Key takeaway: Every node expects a dictionary (`{"input": "..."}`) as input and returns a dictionary (`{"plan": "..."}`) to update the shared state. Passing a raw string directly throws a `TypeError`.

---

## 5. Adding Capabilities via `tools.py` (Lecture 226)
An LLM alone can only generate plans or text. Tools give the system specific capabilities. In `tools.py`, we define three focused helper functions:

- `email_tool(task)` — Drafts a polite, structured email.
- `linkedin_tool(task)` — Formats a LinkedIn post with relevant hashtags.
- `summary_tool(text)` — Produces a concise summary of given content.

```python
def email_tool(task: str) -> str:
    prompt = f"""
You are an email assistant.
Write a clear, polite, and well-structured email for this task:

Task: {task}
"""
    response = llm.invoke([HumanMessage(content=prompt)])
    return response.content
```

---

## 6. Tool Selection Agent (Lecture 227)
The tool selection agent acts as a router. It inspects the user task and outputs strictly one word from the allowed options (`email`, `linkedin`, `summary`, or `general`). Using `.strip().lower()` cleans up extra spaces or newlines so downstream matching does not fail.

```python
def tool_agent(state):
    user_input = state["input"]

    prompt = f"""
Decide which tool to use:

Task: {user_input}

Options:
email
linkedin
summary
general

Return only one word.
"""

    response = llm.invoke([HumanMessage(content=prompt)])

    return {"tool": response.content.strip().lower()}
```

---

## 7. Executor Agent and Collaboration (Lecture 228)
The executor agent brings everything together. It reads:
- `state["input"]` (original request)
- `state["plan"]` (steps created by the planner)
- `state["tool"]` (choice made by the tool agent)

Instead of repeating the base prompt across multiple `if/elif/else` blocks, we can map each tool to its specific formatting rules in a dictionary (`TOOL_INSTRUCTIONS`) and fall back to `DEFAULT_INSTRUCTION` when `"general"` is selected.

```python
TOOL_INSTRUCTIONS = {
    "email": """
Write a professional email.
Requirements:
- Formal tone and clear structure
- Do not assume fake details; use placeholders where needed
- No extra explanation outside the email
- Use a realistic human signature
""",
    "linkedin": """
Write a clear, engaging LinkedIn post.
Requirements:
- Strong opening hook and clean structure
- Do not assume fake details
- Include relevant hashtags at the end
- No extra commentary outside the post
""",
    "summary": """
Write a clear and concise summary.
Requirements:
- Capture key points accurately
- Do not add outside facts
- Keep formatting clean and scannable
"""
}

DEFAULT_INSTRUCTION = """
Execute the plan accurately and clearly.
Requirements:
- Follow the steps in order
- Do not assume fake details
- Keep the response direct
"""

def executor_agent(state):
    user_input = state.get("input", "")
    plan = state.get("plan", "")
    tool = (state.get("tool") or "general").strip().lower()

    instruction = TOOL_INSTRUCTIONS.get(tool, DEFAULT_INSTRUCTION)

    prompt = f"""
You are an executor agent.
Follow the plan and generate the best possible output.

Task:
{user_input}

Plan:
{plan}

Selected Tool:
{tool}

{instruction.strip()}
""".strip()

    response = llm.invoke([HumanMessage(content=prompt)])

    return {"result": response.content}
```

---

## Quick Summary Flow
`User Input` -> `planner_agent` (creates `plan`) -> `tool_agent` (picks `tool`) -> `executor_agent` (combines `input` + `plan` + `tool` rules -> outputs final `result`)

## Key Implementation Highlights

### 1. Connecting the Graph (`Graph.py`)
- Defined a `TypedDict` state schema so every agent knows which keys exist in the shared state.
- Registered `planner`, `tool_selector`, and `executor` as nodes in `StateGraph`.
- Connected them linearly (`START -> planner -> tool_selector -> executor -> END`) and compiled the workflow into `app`.

### 2. Terminal Testing & Debugging (`app.py`)
- Invoked the compiled graph using `app.invoke({"input": user_input})`.
- **Bug Caught & Fixed:** Initially, printing `result` directly dumped the entire state dictionary like raw JSON, and a key mismatch (`"result"` in the executor node vs. `"output"` in the runner) caused a `KeyError`. I standardized the state key to `"output"` and accessed each field explicitly (`result.get("plan")`, `result.get("tool")`, `result.get("output")`) for clean terminal output.

### 3. Building the Streamlit Web Interface (`ui.py`)
- Replaced CLI-only execution with a browser-based interface using Streamlit (`streamlit run ui.py`).
- Added input validation (`user_input.strip() == ""`) to warn when no task is entered and a `st.spinner` indicator while the agents execute.
- Rendered each agent's contribution under separate subheaders (**Planner Agent**, **Tool Agent**, **Executor Agent**) so the reasoning steps are transparent to the user.

---

## Core Code Snapshot (`ui.py`)

```python
import streamlit as st
from Graph import app

st.set_page_config(page_title="Multi-Agent AI", layout="centered")
st.title("Multi-Agent Task Automation System")

user_input = st.text_input("Enter your task:")

if st.button("Run Agents"):
    if user_input.strip() == "":
        st.warning("Enter a task")
    else:
        with st.spinner("Agents working..."):
            result = app.invoke({"input": user_input})

        st.subheader("Planner Agent")
        st.write(result["plan"])

        st.subheader("Tool Agent")
        st.write(result["tool"])

        st.subheader("Executor Agent")
        st.write(result["output"])