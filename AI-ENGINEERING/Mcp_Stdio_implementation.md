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


# Lecture 245: Building an MCP Client in Python with STDIO (Setup & Server Configuration)

**Course:** Complete AI Engineering Bootcamp: Agentic AI, RAG, LangGraph  
**Section:** 46 — Build Your First MCP Application with Python: STDIO Server, Client & LangChain  
**Lecture:** 245 — Build an MCP Client in Python with STDIO | Setup & Server Configuration (Part 1)  
**Author Notes:** Hemanth Meher (personal study notes for `AI-Engineering-Learning-Journey`)

---

## What This Lecture Is Actually About

In the earlier lectures of Section 46, we set up our environment and built a local MCP server (`1_mcp_server.py`). Lecture 245 is the first half of building the client side (`2_python_client.py`). Instead of jumping straight into tool calls or LLM orchestration, the lecture focuses on three foundational questions:

1. Which modules do we need to import for async execution, paths, and MCP STDIO setup?
2. How do we resolve the server script's path reliably without hardcoding a machine-specific path?
3. How do we describe *how* the client should launch the server over STDIO before opening a session?

The key takeaway is that **configuration is not execution**. Setting up the path and parameters only prepares a blueprint; the server process is not spawned until the client enters an active connection context.

---

## Core Concepts I Understood

### 1. Imports & Async Readiness
An MCP client has to coordinate process startup, handshakes, tool discovery, and tool execution over I/O boundaries. That naturally introduces waiting states, which is why Python's `asyncio` model shows up early in client code, alongside `os` and `sys` for path resolution and interpreter selection, plus the MCP SDK primitives (`StdioServerParameters` and client/session helpers).

### 2. Dynamic Server Path Resolution (`server_path`)
Rather than hardcoding something like `E:\MCP Updated\1_mcp_server.py`, the client derives the path relative to its own location:

```python
import os

server_path = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "1_mcp_server.py",
)
```

How I trace it from inside out:
- `__file__` points to the current client file (`2_python_client.py`).
- `os.path.abspath(__file__)` expands it into a full path.
- `os.path.dirname(...)` strips the filename and leaves the containing directory.
- `os.path.join(..., "1_mcp_server.py")` safely joins the server filename using the current OS separator.

**Why this matters in practice:** Moving the project folder, sharing the repo with another developer, or running the client from a different working directory won't immediately break on a stale drive letter.

### 3. Launching via STDIO (`StdioServerParameters`)
Local MCP servers over STDIO are started as child processes rather than assumed to already be listening on a network port:

```python
import sys
from mcp import StdioServerParameters

server_params = StdioServerParameters(
    command=sys.executable,
    args=[server_path],
)
```

- `command=sys.executable` ensures the server is launched with the **same Python interpreter/virtual environment** running the client, avoiding accidental global-vs-venv dependency mismatches.
- `args=[server_path]` passes the target server script to that interpreter.
- Conceptually, this is the programmatic equivalent of running `python 1_mcp_server.py`—except the client manages the lifecycle.

---
# MCP Notes: LangChain Client (247) & Streamable HTTP (248)

Course: [Complete AI Engineering Bootcamp](https://www.udemy.com/course/complete-ai-engineering-bootcamp/)

---

## 247 — LangChain MCP Client (STDIO)

Direct MCP SDK lo `client.call_tool()` vaadam. LangChain lo tools ni vaadali ante `MCPAdapter` oka bridge la pani chestundi.

- `server_path = Path(__file__).parent / "mcp_server.py"` -> same folder lo unna server file path teesukuntundi.
- `async with MCPAdapter(server_path) as adapter:` -> STDIO process open chesi, pani ayyaka clean ga close chestundi.
- `tools = await adapter.list_tools()` -> list of LangChain tools return chestundi (`.tools` attribute undadu).
- `await tools[0].ainvoke({"topic": "rag"})` -> async call, input dict lo pass cheyali.
- Second tool (`course_completion`) ki `{"complete": 8, "total": 10}` ivvali. Name tho map chesukunte index shift ayina safe.

---

## 248 — Streamable HTTP Transport

Protocol ade (MCP), transport marindi. STDIO lo local child process spawn avtundi; Streamable HTTP lo server oka HTTP endpoint (`http://localhost:8000/mcp` or `https://example.com/mcp`) meeda untundi.

- **Endhuku "Streamable"?** Client `POST` chestundi. Fast aithe normal JSON response; streaming avasaram unte SSE (Server-Sent Events) chunks vastayi.
- **SSE vs WebSockets:** Idhi HTTP + SSE meeda nadustundi, MCP standard transport lo WebSockets kadu.
- **Legacy note:** Paatha HTTP+SSE deprecated, ippudu Streamable HTTP.
- **Local vs Remote:** `localhost:8000/mcp` (same machine, HTTP) rendoo work avtayi; remote ante cloud/network URL.

---

## Quick Diff

| | STDIO | Streamable HTTP |
| --- | --- | --- |
| Run | Local child process | HTTP endpoint |
| Input | File path | URL |
| Use | Local scripts/dev | Shared/networked apps |