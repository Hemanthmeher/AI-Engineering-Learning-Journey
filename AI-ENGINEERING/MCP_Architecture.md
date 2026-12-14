# MCP Server Explained — How AI Applications Access External Capabilities

Today I went through Lecture 237 in my AI Engineering Bootcamp, focusing on what an **MCP Server** actually is and how it connects an AI application to external systems and capabilities.

## What Is an MCP Server?

Up until now, I had the mental picture of the **MCP Host** (the main AI app) and the **MCP Client** (the component inside the host that speaks MCP). The **MCP Server** sits on the other side and acts as the bridge to external tools, data, and workflows.

Instead of the AI app writing custom glue code for every single API, database, file system, or service, an MCP Server wraps those external capabilities and exposes them in a standardized way over the Model Context Protocol.

## Key Takeaways from This Lecture

- **Exposes real capabilities:** An MCP Server makes external actions and data accessible to the AI application cleanly, rather than locking logic inside one specific app or prompt.
- **Connects to underlying systems:** Behind the scenes, the server can talk to APIs, local files, databases, or third-party services while keeping the protocol interface consistent.
- **Separates responsibilities:** The host orchestrates the user experience and model reasoning, the client handles the protocol communication, and the server provides the actual capabilities.
- **Scales cleanly across integrations:** Because the interface is standardized, adding support for external systems becomes much more modular and reusable instead of a one-off hack.

## My Takeaway

Thinking about MCP Servers makes the whole architecture click a lot better. If the host is the brain/app coordinating everything and the client is the messenger inside it, the server is what actually reaches out into the outside world and hands back usable capabilities.

Next, I want to keep connecting this with how capabilities (Tools, Resources, and Prompts) are exposed and how the communication transport works in practice.


# MCP Capabilities Explained — Tools, Resources & Prompts

I went through Lecture 238 in my AI Engineering Bootcamp, which breaks down the three core capabilities an **MCP Server** can expose: **Tools**, **Resources**, and **Prompts**.

## What MCP Capabilities Actually Are

Once an MCP Server connects to external systems, it doesn't just dump random access onto the AI app. Instead, it structures what it offers into three clear categories depending on how the capability is used and who triggers it.

## The Three Core Capabilities

- **Tools (Actions & Execution):** Functions that let the AI model perform actions or run operations, such as calling an API, querying or updating something, or triggering a workflow. When the model decides an action is needed, it uses the tool capability.
- **Resources (Data & Context):** Read-only information or data that the application can pull in as context—like files, documents, configs, or reference data—so the model has the right background knowledge without inventing things.
- **Prompts (Reusable Templates):** Pre-defined prompt templates exposed by the server to standardize common tasks and workflows so users or apps don't have to rewrite complex instructions from scratch every time.

## My Takeaway

Seeing **Tools**, **Resources**, and **Prompts** side by side makes it way easier to design clean integrations. A **Tool** is for doing something, a **Resource** is for reading/providing context, and a **Prompt** is a ready-made template for repeating a workflow reliably.

Next, I'm connecting this with the full architecture flow across the Host, Client, and Server and moving into how MCP handles protocols and transports.


# MCP Architecture Explained — Host, Client, Server & Capabilities

Today I went through Lecture 239 in my AI Engineering Bootcamp, which puts the whole Model Context Protocol architecture together—covering the **MCP Host**, **MCP Client**, **MCP Server**, and **Capabilities** (`Tools`, `Resources`, and `Prompts`).

## How the Architecture Fits Together

When a user interacts with an AI application, the request doesn't hit external APIs or data sources directly. Everything flows through a clear set of roles:

- **MCP Host:** The overall AI application (like a chat app, assistant, or IDE/agent app) that orchestrates the flow, handles the user interaction, works with the **LLM** to reason about what is needed, and coordinates communication.
- **LLM:** Reasons over the user's request and figures out whether it needs a **Tool**, a **Resource**, or a **Prompt** (or can answer directly), and later uses the returned results to form the final response.
- **MCP Client:** Lives *inside* the MCP Host—it is the communication component inside the host application (not a separate app or the server) that talks to an MCP Server using the MCP protocol.
- **MCP Server:** Connects to underlying systems (such as external APIs, databases, or local files) and exposes capabilities back to the application.
- **Capabilities:** What the server actually provides—**Tools** (actions/execution), **Resources** (data/context), and **Prompts** (reusable templates).

## Scaling Across Multiple Servers & Quick Mental Check

One AI application (**Host**) can work with **multiple MCP Servers**, each offering different capabilities—with corresponding **MCP Clients** inside the host communicating over MCP (such as **STDIO** for local setups or **Streamable HTTP** for remote setups).

Whenever I look at an MCP architecture diagram, the lecture gave a super clean 4-question sanity check:
1. **What is the Host and what does it do?** (The AI app orchestrating everything, containing the LLM and MCP Client.)
2. **Where does the Client live?** (Inside the Host, handling MCP protocol communication.)
3. **What does the Server do?** (Connects to external systems and exposes capabilities.)
4. **What capabilities are exposed?** (Tools, Resources, and Prompts.)

## My Takeaway

This lecture ties together everything from the MCP fundamentals section cleanly. Instead of treating MCP like a black box, breaking it down into Host, Client, Server, and Capabilities makes any architecture diagram easy to read at a glance.

Next up in the bootcamp is MCP Protocol & Transport (JSON-RPC, STDIO vs. Streamable HTTP), so I'm excited to see how the wire-level messages actually move.