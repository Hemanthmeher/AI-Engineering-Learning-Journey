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