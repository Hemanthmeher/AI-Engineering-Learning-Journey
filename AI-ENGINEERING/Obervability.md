# AI Observability & LangSmith Notes (Section 38)

## Why AI Systems Need Observability (Lecture 181)
When building simple LLM demos, passing a prompt and checking the final output is enough. In real-world Agentic RAG workflows—where multiple steps like document retrieval, relevance grading, query rewriting, and answer generation happen—a wrong output makes it hard to tell which step failed.

- **Black-box problem:** Without visibility into intermediate steps, we only see the final answer, not the reasoning or retrieved chunks behind it.
- **Car dashboard analogy:** Running an AI app without observability is like driving a car with a covered dashboard. Observability provides the speedometer, fuel gauge, and warning lights to track system health in real time.
- **Logging vs. Observability:** Basic logging just prints text statuses (e.g., *Retrieval started*, *Answer generated*). Observability captures the full execution path, exact prompts sent to the LLM, retrieved documents, token usage, and latency per step.

---

## LangSmith Explained (Lecture 182)
LangSmith is the observability platform from the LangChain ecosystem used to inspect, debug, and monitor AI workflows without rewriting application logic.

### Three Core Capabilities
1. **Tracing:** Tracks the complete execution flow from the initial user question to the final generated response.
2. **Debugging:** Pinpoints why an agent failed, hallucinated, or took an unexpected decision path (such as rewriting a query unnecessarily).
3. **Monitoring:** Tracks how the system behaves over time in production, including total trace counts, error rates, latency bottlenecks, and token costs.

### Hierarchy in LangSmith
- **Project:** The top-level workspace that organizes all logs for a specific application (e.g., Agentic RAG).
- **Trace:** One complete end-to-end execution of a user query through the workflow.
- **Run:** Each individual operation or node inside a trace (e.g., `retrieve_documents`, `grade_documents`, `rewrite_query`, `generate_answer`).

---

## Setting Up LangSmith (Lecture 183)
To connect an existing LangChain or LangGraph project to LangSmith:
1. Sign up and log in at [smith.langchain.com](https://smith.langchain.com).
2. Select the preferred data region (US, EU, or APAC) during initial account setup.
3. Generate a LangSmith API key from the settings dashboard and configure the environment variables in the project so tracing automatically captures workflow runs.