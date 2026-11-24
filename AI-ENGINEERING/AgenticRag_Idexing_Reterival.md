# Building a Reasoning-Based Agentic RAG System: State, Prompts, Metadata Indexing, and Retrieval Agent

Today I focused on building the core foundations of a reasoning-based Agentic RAG system using LangGraph and Python. Instead of relying on traditional vector embeddings and cosine similarity right away, this architecture uses LLM-generated document metadata and structured reasoning to decide which enterprise documents actually answer a user's question.

Here is a breakdown of what I built and understood across the different modules of the project.

---

## 1. Designing the Shared Application State (`state.py`)

Before writing any agent logic, I needed a single shared state structure so every node in the LangGraph workflow can read inputs and pass outputs cleanly without messy function arguments.

Using `TypedDict`, I mapped out the fields that track the entire lifecycle of a query:
- **Inputs & Knowledge Base:** `query` (the user's original question) and `documents` (the loaded enterprise documents along with their metadata).
- **Retrieval Tracking:** `retrieved_docs` (the subset of documents picked as relevant) and `retrieval_reasoning` (the LLM's explanation for why those documents were chosen).
- **Self-Evaluation & Query Rewriting:** `retrieval_grade` (to judge whether the retrieved context is actually useful), `rewritten_query` (a refined search query if the first pass failed), and `retry_count` (to prevent infinite rewrite loops).
- **Final Output:** `answer` (the final grounded response returned to the user).

Having this state schema clear from the start makes it much easier to see how data flows from retrieval to grading, optional query rewriting, and final answer generation.

---

## 2. Writing Focused Prompts for Each Stage (`prompts.py`)

Instead of stuffing everything into one giant prompt, I separated the instructions into distinct prompts for each responsibility in the pipeline:

- **`RETRIEVAL_PROMPT`:** Instructs the model to inspect document names and metadata rather than raw full-text pages, then reason about which files are relevant to the user's query.
- **`GRADE_PROMPT`:** Acts as a quality check after retrieval. It forces the model to evaluate whether the retrieved documents genuinely contain enough information to answer the question, preventing bad context from reaching the final step.
- **`REWRITE_PROMPT`:** When retrieval fails the grade check, this prompt takes the original query and rewrites it to be clearer and more specific so a second retrieval pass has a better shot.
- **`ANSWER_PROMPT`:** Enforces strict grounding. The model is told to answer **only** using the provided context, keep responses concise and accurate, and explicitly state when information is missing from the documents rather than guessing or hallucinating.

---

## 3. Generating Intelligent Document Metadata (`indexing.py`)

In a reasoning-based retrieval setup, passing entire multi-page PDFs to an LLM on every query is slow and expensive. To solve that, I built an indexing step (`generate_document_metadata`) that creates a lightweight summary card for each document ahead of time.

- **Deterministic Output (`temperature=0`):** I configured the LLM (`openai/gpt-oss-120b` via Groq) with `temperature=0` so metadata extraction stays consistent and factual without unnecessary creative variation.
- **What Gets Extracted:** For each document, the function asks the LLM for two concise fields: a **Short Summary** and **Main Topics**.
- **Handling Document Length (`[:4000]`):** The baseline implementation passes the first 4,000 characters (`document['content'][:4000]`) to keep token usage low. One trade-off I noted here is that if a document has 4,500+ characters, important details near the end can get cut off. For longer files, combining a head-and-tail slice (for example, the first 2,500 and last 1,500 characters) or summarizing in chunks before merging is a practical fix so conclusions aren't lost.

---

## 4. Loading Enterprise PDFs and Caching the Knowledge Base (`utils.py`)

Next, I built the ingestion and persistence helpers in `utils.py` so raw PDFs can be converted into a reusable knowledge base:

- **Extracting PDF Text (`load_pdf`):** Uses `PdfReader` from `pypdf` to loop through every page, extract text (`page.extract_text()`), and append each non-empty page with a newline separator (`text += page_text + "\n"`) so page boundaries don't merge words together.
- **Batch Folder Processing (`load_documents`):** Checks if the target `data` directory exists, filters for `.pdf` files using `os.listdir` and `os.path.join`, extracts text with `load_pdf`, generates metadata via `generate_document_metadata`, and stores the file name, full content, and metadata together in a list of dictionaries.
- **Saving & Reloading (`save_json` / `load_json`):** Running PDF extraction and LLM metadata generation every time the app starts would waste time and API calls. Using `json.dump(..., indent=4, ensure_ascii=False)` with `utf-8` encoding saves the processed knowledge base cleanly to disk, and `load_json` reloads it instantly when the retrieval agent runs.

---

## 5. Building the Document Retrieval Agent Node (`nodes.py`)

Finally, I put the indexed metadata to work inside the `retrieve_documents(state)` node:

1. **Assembling the Catalog:** It loops over `state["documents"]` and formats only each document's `document_name` and `metadata` into a clean text block—leaving out the heavy full-text content during selection.
2. **Reasoning Over Metadata:** It injects the user's `query` and the formatted metadata list into `RETRIEVAL_PROMPT` and invokes the LLM to get `reasoning = response.content`.
3. **Filtering Selected Documents:** It checks which `document_name` strings appear in the LLM's reasoning output, collects those matching full document objects into `selected_docs`, and returns `retrieved_docs` and `retrieval_reasoning` back to the shared LangGraph state.

---

## Key Takeaways

- **Metadata-first retrieval** reduces prompt size during document selection while still letting an LLM reason over what each file covers.
- **Separation of concerns** (`state.py`, `prompts.py`, `indexing.py`, `utils.py`, `nodes.py`) keeps the codebase modular and easy to debug as conditional edges and evaluation nodes get added next.
- **Caching processed documents as JSON** separates one-time indexing cost from runtime query latency.
