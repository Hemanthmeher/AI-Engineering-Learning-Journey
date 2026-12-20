import asyncio
from mcp import Client


async def main():
    async with Client("http://127.0.0.1:6969/mcp") as mcp_client:
        print("Connected to the MCP server.")
        tools = await mcp_client.list_tools()
        print("Available tools:")
        for tool in tools.tools:
            print(f"- {tool.name}")
            print(f"  Description: {tool.description}")
        res=await mcp_client.call_tool(tools.tools[0].name, {"topic": "rag"})
        print(f"Result: {res}")


if __name__ == "__main__":
    asyncio.run(main())



from mcp.server import MCPServer

mcp = MCPServer("Meher_MCP_Server")


@mcp.tool()
def get_course_topic(topic: str):
    """
    Get the topic of a course.
    """
    topics = {
        "rag": "The topic of the course is RAG (Retrieval-Augmented Generation).",
        "llm": "The topic of the course is LLM (Large Language Models).",
        "agents": "The topic of the course is Agents.",
    }
    return topics.get(topic.lower(), "Topic not found.")


if __name__ == "__main__":
    mcp.run(transport="streamable-http", host="127.0.0.1", port=6969)