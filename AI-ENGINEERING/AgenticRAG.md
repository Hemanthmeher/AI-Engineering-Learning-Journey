# Agentic RAG Foundations and Retrieval Pipeline

In this section, I moved from standard linear RAG pipelines to Agentic RAG architectures using LangGraph. Instead of blindly fetching documents and generating an answer in one pass, Agentic RAG introduces decision-making, document grading, query rewriting, and self-correction loops.

## 1. Why Traditional RAG Falls Short

Traditional RAG follows a fixed path: retrieve chunks -> stuff into prompt -> generate output. In practice, this breaks down in a few ways:

* It runs retrieval even when the user asks a simple greeting or general question that does not need external context.
* If the top-k retrieved chunks are noisy or irrelevant, the LLM still forces an answer or hallucinates.
* Poorly phrased user queries lead to weak vector matches with no fallback mechanism to rephrase and try again.

## 2. Agentic RAG Architecture

To fix this, I structured the retrieval workflow as a stateful graph where the LLM controls the flow:

1. **Agent Decision Node:** Evaluates the user query and decides whether to answer directly from parametric knowledge or invoke the retriever tool.
2. **Retriever Node (`ToolNode`):** Executes the vector search when requested by the agent.
3. **Document Grader:** Checks whether the retrieved chunks are actually relevant to the question.
4. **Query Rewriter:** If the documents fail the relevance check, the graph loops back, rewrites the user query for better semantic matching, and triggers retrieval again.
5. **Generator:** Produces the final grounded response once relevant context is confirmed.

## 3. Building the Retrieval Pipeline (Mini Project 9)

For the practical implementation, I built the core knowledge engine using external engineering articles (Anthropic's guide on building effective agents and AWS Bedrock AgentCore best practices).

### Document Loading and Flattening

I loaded the web pages using `WebBaseLoader`. Because loading multiple URLs returns a nested list of `Document` lists, I flattened the structure into a single list (`docs_list`) before splitting:

```python
from langchain_community.document_loaders import WebBaseLoader

urls = [
    "https://www.anthropic.com/engineering/building-effective-agents",
    "https://aws.amazon.com/blogs/machine-learning/ai-agents-in-enterprises-best-practices-with-amazon-bedrock-agentcore/",
]

docs = [WebBaseLoader(url).load() for url in urls]
docs_list = [item for sublist in docs for item in sublist]
```

### Token-Based Chunking

Instead of splitting strictly by character count, I used `RecursiveCharacterTextSplitter.from_tiktoken_encoder` with `chunk_size=100` and `chunk_overlap=25`. Counting by tokens ensures each chunk stays strictly within model token budgets while preserving boundary context across overlaps.

```python
from langchain_text_splitters import RecursiveCharacterTextSplitter

text_splitter = RecursiveCharacterTextSplitter.from_tiktoken_encoder(
    chunk_size=100, chunk_overlap=25
)
doc_splits = text_splitter.split_documents(docs_list)
```

### Vector Store, MMR Retrieval, and Tool Wrapping

I indexed the chunks into Chroma under a dedicated `collection_name` (`rag-chroma`) to isolate this dataset, then configured the retriever with Maximal Marginal Relevance (`mmr`) using `k=3` and `lambda_mult=0.6` so the results balance query relevance with diversity and avoid redundant chunks.

Finally, I wrapped the retriever with `create_retriever_tool`, writing a clear tool description so the LLM knows exactly when to trigger it, and converted the tool list into an executable `ToolNode` (`retriever_node`) ready to be wired into the LangGraph workflow.

```python
from langchain_community.vectorstores import Chroma
from langchain.tools.retriever import create_retriever_tool
from langgraph.prebuilt import ToolNode

vectorstore = Chroma.from_documents(
    documents=doc_splits,
    collection_name="rag-chroma",
    embedding=embeddings
)

retriever = vectorstore.as_retriever(
    search_type="mmr",
    search_kwargs={"k": 3, "lambda_mult": 0.6}
)

retriever_tool = create_retriever_tool(
    retriever,
    "retriever_web_page",
    "Search and return information from the indexed engineering blog posts."
)

tools = [retriever_tool]
retriever_node = ToolNode(tools)
```

from typing import Annotated, Literal, Sequence, TypedDict
from langchain.tools.retriever import create_retriever_tool
from langchain_community.document_loaders import WebBaseLoader
from langchain_community.vectorstores import Chroma
from langchain_core.messages import BaseMessage, HumanMessage, ToolMessage
from langchain_core.prompts import ChatPromptTemplate, PromptTemplate
from langchain_groq import ChatGroq
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode, tools_condition
from pydantic import BaseModel, Field


# 1. State Definition
class AgentState(TypedDict):
  messages: Annotated[Sequence[BaseMessage], add_messages]


# 2. Load, Split & Index Documents (Anthropic & AWS Bedrock AgentCore blogs)
urls = [
    "https://www.anthropic.com/engineering/building-effective-agents",
    (
        "https://aws.amazon.com/blogs/machine-learning/ai-agents-in-enterprises-best-practices-with-amazon-bedrock-agentcore/"
    ),
]

raw_docs = [WebBaseLoader(url).load() for url in urls]
docs_list = [doc for sublist in raw_docs for doc in sublist]

text_splitter = RecursiveCharacterTextSplitter.from_tiktoken_encoder(
    chunk_size=100,
    chunk_overlap=25,
)
doc_splits = text_splitter.split_documents(docs_list)

embeddings = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")
vectorstore = Chroma.from_documents(
    documents=doc_splits,
    collection_name="rag-chrome",
    embedding=embeddings,
)
retriever = vectorstore.as_retriever(
    search_type="mmr",
    search_kwargs={"k": 3, "lambda_mult": 0.6},
)


# 3. Retriever Tool & Groq LLM Setup
retriever_tool = create_retriever_tool(
    retriever,
    "retriever_web_page",
    (
        "Search and return information from the Anthropic building effective"
        " agents blog and AWS Amazon Bedrock AgentCore best practices blog."
    ),
)
tools = [retriever_tool]

llm = ChatGroq(model="openai/gpt-oss-120b")
llm_with_tool = llm.bind_tools(tools)
raw_retriever_node = ToolNode(tools)


# 4. Structured Grading Schema
class Grade(BaseModel):
  binary_score: str = Field(
      description="Relevance score 'yes' if relevant to the question, else 'no'"
  )


# 5. Helper to get the latest user question safely
def get_latest_question(messages: Sequence[BaseMessage]) -> str:
  for msg in reversed(messages):
    if isinstance(msg, HumanMessage):
      return msg.content
  return messages[0].content


# 6. Graph Nodes & Conditional Router
def llm_decision_maker(state: AgentState):
  print("----CALL LLM_DECISION_MAKE----")
  messages = state["messages"]
  response = llm_with_tool.invoke(messages)
  return {"messages": [response]}


def safe_vector_retriever(state: AgentState):
  last_message = state["messages"][-1]
  tool_calls = getattr(last_message, "tool_calls", None) or []
  if not tool_calls:
    return {
        "messages": [
            ToolMessage(
                content=(
                    "No tool call was generated for this turn; proceed with"
                    " available context."
                ),
                tool_call_id="fallback_no_tool_call",
            )
        ]
    }
  return raw_retriever_node.invoke(state)


def grade_documents(state: AgentState) -> Literal["generator", "rewriter"]:
  print("----CALLING GRADE FOR CHECKING RELEVANCY----")
  llm_with_structure_op = llm.with_structured_output(Grade)

  prompt = PromptTemplate(
      template=(
          "You are a grader deciding if a document is relevant to a user's"
          " question.\nHere is the document: {context}\nHere is the user's"
          " question: {question}\nIf the document talks about or contains"
          " information related to the user's question, mark it as"
          " relevant.\nGive a 'yes' or 'no' answer to show if the document is"
          " relevant to the question."
      ),
      input_variables=["context", "question"],
  )

  chain = prompt | llm_with_structure_op

  messages = state["messages"]
  question = get_latest_question(messages)
  docs = messages[-1].content

  scored_result = chain.invoke({"question": question, "context": docs})
  score = scored_result.binary_score.strip().lower()

  if score == "yes":
    print("----DECISION: DOCS ARE RELEVANT----")
    return "generator"

  print("----DECISION: DOCS ARE NOT RELEVANT----")
  return "rewriter"


def rewrite(state: AgentState):
  print("----TRANSFORM QUERY----")
  messages = state["messages"]
  question = get_latest_question(messages)

  msg = [
      HumanMessage(
          content=(
              "Look at the input and try to reason about the underlying"
              " semantic intent or meaning.\nHere is the initial"
              f" question:\n-------\n{question}\n-------\nFormulate an"
              " improved question:"
          )
      )
  ]

  response = llm.invoke(msg)
  return {"messages": [response]}


rag_prompt = ChatPromptTemplate.from_template(
    """You are an assistant for question-answering tasks. Use the following pieces of retrieved context to answer the question. If you don't know the answer, just say that you don't know.
Question: {question}
Context: {context}
Answer:"""
)


def generate(state: AgentState):
  print("----RAG OUTPUT GENERATE----")
  messages = state["messages"]
  question = get_latest_question(messages)
  docs = messages[-1].content

  rag_chain = rag_prompt | llm
  response = rag_chain.invoke({"context": docs, "question": question})
  return {"messages": [response]}


# 7. Build & Compile StateGraph
workflow = StateGraph(AgentState)

workflow.add_node("LLM Decision Maker", llm_decision_maker)
workflow.add_node("Vector Retriever", safe_vector_retriever)
workflow.add_node("Output Generator", generate)
workflow.add_node("Query Rewriter", rewrite)

workflow.add_edge(START, "LLM Decision Maker")
workflow.add_conditional_edges(
    "LLM Decision Maker",
    tools_condition,
    {"tools": "Vector Retriever", END: END},
)
workflow.add_conditional_edges(
    "Vector Retriever",
    grade_documents,
    {"generator": "Output Generator", "rewriter": "Query Rewriter"},
)
workflow.add_edge("Output Generator", END)
workflow.add_edge("Query Rewriter", "LLM Decision Maker")

app = workflow.compile()


# 8. Interactive Agent Loop (type 'quit' or 'exit' to stop)
while True:
  user_input = input("\nYou: ").strip()

  if user_input.lower() in ("quit", "exit"):
    print("Exiting Agentic RAG loop. Goodbye!")
    break

  if not user_input:
    continue

  result = app.invoke({"messages": [HumanMessage(content=user_input)]})
  final_message = result["messages"][-1]
  print("\nAgent:", final_message.content)


  