# AI Guardrails and HITL Notes (Lectures 191 to 194)

Notes from Section 39 (AI Guardrails and LLM Security) covering deterministic guardrails, model-based guardrails, PII protection middleware, and Human-in-the-Loop (HITL) workflows.

---

## 1. Deterministic Guardrails (Lecture 191)

Rule-based checks that run with fixed logic before or around the model call. No LLM judgment is involved—either a rule/pattern matches or it does not.

* **What it catches:** Keyword triggers, regex patterns, blocked phrases, input length or format constraints.
* **Why use it:** Fast, predictable, zero extra LLM cost, and clear pass/fail behavior for known bad patterns.
* **Limitation:** Easy to bypass through rephrasing or synonyms if used alone.

---

## 2. Model-Based Guardrails (Lecture 192)

Uses an LLM (often a fast classifier model or a dedicated guard prompt) to judge whether an input or context is safe before letting the main agent act.

* **What it catches:** Intent, subtle unsafe requests, prompt injection, or jailbreak framing that static regex rules miss.
* **Trade-offs:** Handles nuance much better than rigid rules, but adds latency, token/API cost, and occasional false positives or false negatives.

---

## 3. PII Protection Middleware (Lecture 193)

Middleware that inspects text for Personally Identifiable Information (emails, phone numbers, card numbers, IPs, custom patterns like API keys) and applies a configured strategy.

* **Where it runs:**
  * `apply_to_input=True`: Checks user input before it reaches the model/agent.
  * `apply_to_output=True`: Checks model output before it goes back to the user.
* **Strategies:**
  * `redact`: Replaces sensitive text with a redaction marker.
  * `mask`: Hides part of the value (for example, keeping only the last four digits of a card).
  * `hash`: Converts the value into a deterministic hash so repeated values can be tracked without exposing raw data.
  * `block`: Stops the request and raises/returns a block response.

```python
from langchain.agents import create_agent
from langchain.agents.middleware import PIIMiddleware
from langchain_core.tools import tool
from langchain_groq import ChatGroq
from dotenv import load_dotenv

load_dotenv()


@tool
def order_lookup(order_id: str) -> str:
    """Look up basic status for an order."""
    return f"Order {order_id} is currently in transit."


model = ChatGroq(model="llama-3.3-70b-versatile")

agent = create_agent(
    model=model,
    tools=[order_lookup],
    middleware=[
        PIIMiddleware("email", strategy="redact", apply_to_input=True),
        PIIMiddleware("credit_card", strategy="mask", apply_to_input=True),
        PIIMiddleware(
            "api_key",
            detector=r"sk-[a-zA-Z0-9]{32}",
            strategy="block",
            apply_to_input=True,
        ),
    ],
)
```

---

## 4. Human-in-the-Loop (HITL) Guardrails (Lecture 194)

Pauses execution right before a sensitive tool runs so a human can review and decide whether to proceed or reject.

* **Why it matters:** Some actions have real consequences—refunds, deleting records, sending external communications, or modifying critical state. The model proposes the tool call, while the human keeps the final say.
* **Key components:**
  * `HumanInTheLoopMiddleware` with `interrupt_on` mapping specific tool names to allowed decisions (`approve`, `reject`).
  * A checkpointer (such as `InMemorySaver`) paired with a `thread_id` so paused state is preserved.
  * `Command(resume=...)` to resume the paused run with the human decision.

```python
from langchain.agents import create_agent
from langchain.agents.middleware import HumanInTheLoopMiddleware
from langchain_core.tools import tool
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command
from langchain_groq import ChatGroq
from dotenv import load_dotenv

load_dotenv()


@tool
def process_refund(order_id: str, amount: float) -> str:
    """Process a refund for a customer order."""
    return f"Refund of {amount} processed for order {order_id}."


model = ChatGroq(model="llama-3.3-70b-versatile")
checkpointer = InMemorySaver()

agent = create_agent(
    model=model,
    tools=[process_refund],
    middleware=[
        HumanInTheLoopMiddleware(
            interrupt_on={
                "process_refund": {
                    "allowed_decisions": ["approve", "reject"],
                    "description": "Refund requires human approval.",
                }
            }
        )
    ],
    checkpointer=checkpointer,
)

config = {"configurable": {"thread_id": "refund-thread-001"}}

# Pause before executing process_refund
paused = agent.invoke(
    {
        "messages": [
            {
                "role": "user",
                "content": "Process a 900 refund for order ID 7788.",
            }
        ]
    },
    config=config,
)

# Resume after human approval
approved = agent.invoke(
    Command(resume={"decisions": [{"type": "approve"}]}),
    config=config,
)
print(approved["messages"][-1].content)
```

---

## Quick Summary

* Use **deterministic** rules for fast, exact checks.
* Use **model-based** guardrails when intent and phrasing matter.
* Use **PII middleware** to prevent sensitive strings from leaking on input or output.
* Use **HITL** whenever an agent attempts a high-impact action that requires human approval.

# Custom Agent Guardrails: Before-Agent vs. After-Agent

When building production AI agents, relying solely on the base LLM's built-in safety filters is risky. Custom guardrails act as middleware hooks around the agent execution lifecycle to enforce domain-specific rules, prevent misuse, and ensure reliable outputs before anything reaches the end user.

---

## 1. Before-Agent Custom Guardrails (Input Validation)

A **Before-Agent guardrail** runs immediately after receiving a user's request and *before* the agent invokes any LLM, retriever, or external tool.

* **Core Purpose:** Filter, validate, or sanitize incoming requests at the entry point.
* **Why It Matters:**
  * Blocks prompt injections, jailbreak attempts, and out-of-scope queries early.
  * Saves latency and API token costs by stopping bad requests before expensive LLM or RAG pipelines execute.
  * Prevents unauthorized tool calls from ever being triggered.
* **How It Works:**
  1. The user submits an input prompt.
  2. The before-agent hook inspects the input (using deterministic keyword/regex checks, PII detectors, or a lightweight classifier).
  3. **If unsafe or invalid:** Execution halts immediately, and a safe fallback response is returned.
  4. **If safe:** The request proceeds to the agent for normal processing.

---

## 2. After-Agent Custom Guardrails (Output Validation)

An **After-Agent guardrail** runs *after* the agent finishes its reasoning and tool execution, right before the final response is delivered to the user.

* **Core Purpose:** Inspect, verify, and sanitize the generated output.
* **Why It Matters:**
  * Catches subtle policy violations, hallucinations, or toxic phrasing that only emerge during generation.
  * Ensures the agent does not accidentally leak sensitive system data, internal prompts, or unmasked PII retrieved from tools/databases.
  * Enforces formatting or domain compliance on the final answer.
* **How It Works:**
  1. The agent completes its workflow and produces a draft response.
  2. The after-agent hook evaluates the output against safety or quality rules.
  3. **If safe:** The response is passed directly to the user.
  4. **If unsafe:** The response is blocked, redacted, or replaced with a safe fallback message.

---

## Key Differences at a Glance

| Aspect | Before-Agent Guardrail | After-Agent Guardrail |
| :--- | :--- | :--- |
| **Execution Timing** | Prior to agent/LLM invocation | Prior to returning output to the user |
| **Target Data** | User input / query | Agent-generated response |
| **Primary Goal** | Stop bad requests early & save compute | Prevent unsafe, inaccurate, or leaky responses |
| **Common Checks** | Prompt injection, blocked topics, input PII | Hallucinations, output toxicity, data leakage |

---

## Layered Defense Strategy

In real-world systems, neither guardrail replaces the other. Combining **Before-Agent** checks (to filter malicious inputs early) with **After-Agent** checks (to catch edge-case generation issues) creates a defense-in-depth architecture that keeps agentic workflows predictable and secure.