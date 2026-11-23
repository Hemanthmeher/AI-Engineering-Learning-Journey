# Section 37: Agentic RAG System — Notes

### 1. What I Saw in the Demo (Lecture 163)
- Saw how a complete Agentic RAG app actually behaves compared to a basic PDF chatbot.
- Instead of blindly answering from whatever chunks come back first, the system checks if the retrieved context is actually useful. If it's not enough, it rewrites the question and tries again before generating the final answer.

### 2. Traditional Agentic RAG vs Reasoning-Based Agentic RAG (Lecture 164)
- **Traditional Agentic RAG:** Relies heavily on vector embeddings, chunking, and similarity search, with an agent deciding when to call a retriever tool. Good for huge datasets, but similarity search can still miss context when wording differs.
- **Reasoning-Based Agentic RAG (Vectorless approach):** Instead of just vector math, the LLM uses document summaries, topics, and metadata to reason about *which* document actually holds the answer. Fewer moving parts (no heavy vector DB dependency) and much easier to debug why a specific file was picked.

### 3. Complete Workflow Architecture (Lecture 165)
The pipeline is built as a cyclic graph using LangGraph rather than a straight one-way chain:
1. **Retrieve:** LLM inspects document metadata/summaries and pulls relevant content based on the user query.
2. **Grade / Evaluate:** Another LLM step checks whether the retrieved text actually answers the question (`yes` or `no`).
3. **Conditional Routing:** 
   - If `yes` → move straight to generating a grounded answer.
   - If `no` → route to a **Rewrite Query** node to make the question clearer, then loop back to retrieve again.
4. **Generate:** Final response is created strictly from the validated context to avoid hallucinations.

### 4. Production Project Structure (Lecture 166)
- Instead of dumping everything into one big `app.py` or notebook, the codebase is split cleanly by responsibility:
  - **State & Schemas:** Keeping LangGraph state definitions and structured outputs separate.
  - **Prompts:** Isolating system prompts for retrieval, grading, rewriting, and generation so they are easy to tweak.
  - **Nodes & Graph:** Separating individual node logic from the main workflow routing file.
  - **Data / Knowledge Base & UI:** Keeping document loaders/metadata builders separate from the Streamlit frontend.
- Main takeaway: clean separation makes testing individual nodes (like just the grader or query rewriter) much easier.

### 5. Enterprise Documents Setup (Lecture 167)
- Looked at the real-world company documents used as the knowledge base (policies, internal docs, structured PDFs).
- Learned why raw PDFs alone aren't enough—generating clean summaries and topic metadata per document upfront is what allows the reasoning-based retriever to pick the right file accurately.