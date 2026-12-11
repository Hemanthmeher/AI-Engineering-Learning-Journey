# Model Context Protocol (MCP) — Fundamentals & Architecture Notes

## Why MCP Exists (The Core Problem)

Before MCP, connecting an LLM to external tools, databases, or APIs required writing custom integration code for every single pair of AI application and data source.

- **The M x N Problem:** If there are $M$ AI applications (Claude Desktop, Cursor, custom LangGraph agents) and $N$ external tools (GitHub, Slack, PostgreSQL, local files), developers have to build and maintain $M \times N$ separate integrations.
- **Traditional APIs vs. MCP:**
  - REST/GraphQL APIs are designed for deterministic software-to-software communication where endpoints and parameters are hardcoded in advance.
  - MCP is a standardized protocol built specifically for AI-to-software interaction, acting like a **USB-C port for AI applications**. Once a tool or data source is wrapped in an MCP server, any MCP-compatible host can connect to it without custom glue code.

---

## High-Level MCP Architecture

MCP follows a **Host–Client–Server** architecture where responsibilities are strictly separated:

```
[ User ]
   |
   v
+---------------------------------------------------+
|  MCP Host (Overall AI Application)                |
|                                                   |
|   +-------------------+    +------------------+   |
|   |        LLM        |    |    MCP Client    |   |
|   | (Reasoning & Tool |    | (MCP Protocol    |   |
|   |  Decision)        |    |  Handler)        |   |
|   +-------------------+    +------------------+   |
+-----------------------------------|---------------+
                                    |  MCP Protocol (JSON-RPC)
                                    v
+---------------------------------------------------+
|  MCP Server (Capability Provider)                 |
|   - Tools (Executable actions)                    |
|   - Resources (Read-only data/context)            |
|   - Prompts (Pre-defined prompt templates)        |
+---------------------------------------------------+
                                    |
                                    v
                       [ External APIs / DB / Files ]
```

### 1. MCP Host
- The overall AI application that the user directly interacts with (e.g., Claude Desktop, Cursor, or a custom LangGraph/Streamlit application).
- Contains both the **LLM** and one or more **MCP Clients**.
- Acts as the central orchestrator: manages conversation history, user permissions, security policies, and lifecycle connections to MCP servers.
- **Key rule:** The LLM never talks directly to the MCP client or server. The Host mediates every interaction between the LLM and the MCP client.

### 2. LLM (Inside the Host)
- Responsible purely for natural language understanding, reasoning, deciding *when* a tool is needed, and generating the final human-readable response.
- Does not understand the MCP wire protocol itself; it simply receives tool definitions from the Host and outputs structured tool-call requests.

### 3. MCP Client
- A dedicated protocol component living inside the MCP Host.
- Speaks the standardized MCP protocol (JSON-RPC) to communicate with an MCP Server.
- Maintains a 1:1 stateful session with a connected MCP Server.
- Handles **tool discovery** (fetching available capabilities when the app starts) and **tool execution** (forwarding structured requests to the server and returning results back to the Host).

### 4. MCP Server
- A lightweight service that wraps external systems (REST APIs, databases, local file systems, Git repositories) and exposes their capabilities over MCP.
- Exposes three core primitives:
  1. **Tools:** Executable functions/actions the LLM can invoke (e.g., `get_weather`, `query_db`, `create_issue`).
  2. **Resources:** Structured data or context that can be read by the host/client (e.g., files, logs, database schemas).
  3. **Prompts:** Pre-defined, reusable prompt templates exposed by the server for specific workflows.

---

## End-to-End Request & Execution Flow

### Phase 1: Tool Discovery (At Application Startup)
Before the user even asks a question:
1. The MCP Host initializes and instructs the MCP Client to connect to configured MCP Servers.
2. The MCP Client sends a `tools/list` request to the MCP Server.
3. The MCP Server responds with metadata for every available tool:
   - **`name`**: Unique identifier of the tool (e.g., `get_weather`).
   - **`description`**: Clear explanation of what the tool does so the LLM knows when to pick it.
   - **`inputSchema`**: A JSON Schema defining expected arguments, data types (`string`, `number`, `enum`), and `required` fields.
4. The MCP Client passes these definitions to the Host, which injects them into the LLM's context.

### Phase 2: Runtime Query & Tool Execution
Example query: *"What's the weather in Pune?"*

1. **User to Host:** The user submits the prompt to the MCP Host.
2. **Host to LLM:** The Host sends the prompt along with the discovered tool definitions (`get_weather`, `get_forecast`, `get_alert`) to the LLM.
3. **LLM Reasoning:** The LLM determines it needs live weather data, selects `get_weather`, and generates a structured tool call matching the `inputSchema`:
   ```json
   {
     "name": "get_weather",
     "arguments": {
       "city": "Pune"
     }
   }
   ```
4. **LLM -> Host -> MCP Client:** The LLM returns this tool call to the **Host** (not directly to the client). The Host validates permissions and forwards the tool call details to the **MCP Client**.
5. **MCP Client to MCP Server:** The MCP Client sends a standardized `tools/call` MCP request over the transport layer to the **MCP Server**.
6. **Server Execution:** The MCP Server executes `get_weather(city="Pune")`, calls the underlying external weather API, and receives the raw result (`28°C, partly cloudy`).
7. **Result Return Path:**
   - MCP Server -> MCP Client -> MCP Host -> LLM.
8. **Final Response:** Using the returned tool output, the LLM formulates a natural language answer (*"The current weather in Pune is 28°C with partly cloudy skies."*) and the Host displays it to the user.

---

## Key Takeaways to Remember

- **Separation of Concerns:** LLM handles reasoning; Host handles orchestration and permissions; MCP Client handles protocol communication; MCP Server handles external system integration.
- **No Direct LLM-to-Server Link:** All communication flows through the Host -> Client -> Server pipeline.
- **Dynamic Runtime Discovery:** Adding a new tool to an MCP Server automatically makes it discoverable via `tools/list` without modifying the Host application's core logic.
