import os
from typing import Literal
from typing_extensions import TypedDict
from dotenv import load_dotenv

from langchain_core.messages import HumanMessage
from langchain_core.tools import tool
from langchain_groq import ChatGroq
from langchain_tavily import TavilySearch
from langgraph.graph import StateGraph, START, END
from langgraph.types import Command

load_dotenv()

llm = ChatGroq(
    model="openai/gpt-oss-120b",
    api_key=os.getenv("GROQ_API_KEY"),
    temperature=0,
)

tavily_tool = TavilySearch(max_results=3)


@tool
def web_search(query: str) -> str:
    return str(tavily_tool.invoke({"query": query}))


NextAgent = Literal["research_agent", "computation_agent", "FINISH"]


class AgentState(TypedDict):
    user_query: str
    research_data: str
    final_answer: str
    next_agent: NextAgent


def supervisor_agent(state: AgentState) -> Command[Literal["research_agent", "computation_agent", END]]:
    if state.get("final_answer"):
        return Command(goto=END)

    if not state.get("research_data"):
        return Command(goto="research_agent")

    if state.get("research_data") and not state.get("final_answer"):
        return Command(goto="computation_agent")

    return Command(goto=END)


def research_agent(state: AgentState) -> Command[Literal["supervisor_agent"]]:
    search_result = web_search.invoke(state["user_query"])
    return Command(
        goto="supervisor_agent",
        update={
            "research_data": search_result,
            "next_agent": "supervisor_agent",
        },
    )


def computation_agent(state: AgentState) -> Command[Literal["supervisor_agent"]]:
    research_info = state.get("research_data") or ""
    user_query = state.get("user_query") or ""

    prompt = f"""You are a reasoning agent.
Analyze the research data and answer the user query clearly and accurately.

User Query:
{user_query}

Research Data:
{research_info}
"""

    response = llm.invoke([HumanMessage(content=prompt)])

    return Command(
        goto="supervisor_agent",
        update={
            "final_answer": response.content,
            "next_agent": "supervisor_agent",
        },
    )


graph = StateGraph(AgentState)
graph.add_node("supervisor_agent", supervisor_agent)
graph.add_node("research_agent", research_agent)
graph.add_node("computation_agent", computation_agent)

graph.add_edge(START, "supervisor_agent")
graph.add_edge("research_agent", "supervisor_agent")
graph.add_edge("computation_agent", "supervisor_agent")

app = graph.compile()

if __name__ == "__main__":
    result = app.invoke({
        "user_query": "Who is the Deputy CM of Andhra Pradesh?"
    })
    print(result["final_answer"])