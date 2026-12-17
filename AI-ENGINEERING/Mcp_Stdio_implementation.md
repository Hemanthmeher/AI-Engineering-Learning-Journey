# MCP with Python (STDIO Transport) — Personal Notes

**Section 46 | Lectures 242–244**

These are my notes from building my first local MCP server in Python using STDIO transport.

---

## Lecture 242: How STDIO Transport Works

When both the MCP client and the MCP server run on the same machine, we don't need HTTP, ports, or a web server. Instead, the client launches the server as a local subprocess and talks to it through standard OS streams:

- **`stdin` (Standard Input):** Client sends MCP requests (JSON-RPC) to the server here.
- **`stdout` (Standard Output):** Server sends MCP responses/results back to the client here.

```text
Python MCP Client
       |
       |  requests (stdin)
       v
Local MCP Server Process
       |
       |  responses (stdout)
       v
Python MCP Client
```

**Important gotcha:** Because `stdout` carries the actual MCP protocol messages, never leave normal `print()` statements inside a STDIO server. It will mess up the stream and break parsing.

---

## Lecture 243: Environment & Dependencies

In `requirements.txt`, two main packages are pinned:

```text
mcp==2.2.0
langchain[mcp]==1.4.2
```

What each one does:
- **`mcp==2.2.0`**: The official MCP Python SDK. Gives us `MCPServer` and the core protocol/transport logic (`stdio`) needed to build a server and a basic Python client.
- **`langchain[mcp]==1.4.2`**: LangChain with the optional `[mcp]` extra. Installs the bridge/adapter dependencies (like `fastmcp`) so a LangChain agent can later connect to and call tools from our MCP server.

---

## Lecture 244: Building the MCP Server (`1_mcp_server.py`)

The server file has three clear jobs:
1. Create an MCP server instance.
2. Register normal Python functions as MCP tools using `@mcp.tool()`.
3. Start the server using `transport="stdio"`.

### 1. Creating the Server Instance
```python
from mcp.server import MCPServer

mcp = MCPServer("Course Assistant")
```
This creates the server object named `"Course Assistant"` and stores it in `mcp`. It does **not** start the server yet.

### 2. Exposing Python Functions as Tools
Adding the `@mcp.tool()` decorator turns a regular Python function into a tool that an MCP client can discover and call.

```python
@mcp.tool()
def get_course_topic(topic: str) -> str:
    """Return a simple explanation for an AI Engineering topic."""
    topics = {
        "mcp": "MCP is a standard protocol that connects AI applications with external tools and data.",
        "rag": "RAG allows an AI application to retrieve relevant information before generating an answer.",
        "agents": "AI agents can use tools and make decisions to complete multi-step tasks.",
    }

    return topics.get(
        topic.lower(),
        "This topic is not available in our demo server.",
    )
```

Key details I noticed:
- **Type hints (`topic: str -> str`)** and the **docstring** matter because MCP uses them to describe the tool to clients/LLMs.
- `topic.lower()` handles uppercase/mixed-case input (e.g., `"MCP"` matches `"mcp"`).
- `dict.get(key, default)` avoids a `KeyError` and returns a clean fallback message if the topic isn't found.

Second tool with basic validation:

```python
@mcp.tool()
def calculate_completion(completed: int, total: int) -> str:
    """Calculate course completion percentage."""
    if total <= 0:
        return "Total must be greater than zero."

    percentage = (completed / total) * 100
    return f"Course completion: {percentage:.1f}%"
```
- The `if total <= 0:` check prevents division-by-zero errors or weird negative percentages.
- `{percentage:.1f}` formats the output to one decimal place.

*Core takeaway:* MCP itself doesn't do the lookup or math—our Python functions do the actual work. MCP just gives clients a standard way to discover and call them.

### 3. Starting the Server
```python
if __name__ == "__main__":
    mcp.run(transport="stdio")
```
- `if __name__ == "__main__":` makes sure the server only starts when this file is executed directly (or spawned by an MCP client), not if it gets imported into another Python file.
- `mcp.run(transport="stdio")` actually starts the listening loop over `stdin`/`stdout`. Without it, the script just defines the functions and exits.

---

## Running `1_mcp_server.py`

In VS Code terminal (with `venv` activated):

```bash
python 1_mcp_server.py
```

When run directly, the cursor just sits on a blank line and prints nothing. That's expected—it's waiting for JSON-RPC input on `stdin`. Use `Ctrl + C` to exit. In practice, an MCP client will launch this script automatically in the background (covered next in Lectures 245–246).
