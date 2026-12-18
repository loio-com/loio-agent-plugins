# Connecting Loio

Read this when no Loio tool is available, or when Loio tools answer with a sign-in error.

Loio is connected when a Loio tool such as `get_account` is in your tool list (possibly deferred and found by tool search) and answers with the user's account.

## What to tell the user

Loio is added as a connector (an MCP server) in the client, and the user signs in to their Loio account once.

| Client | Where the user connects Loio |
|---|---|
| Claude (web, desktop, mobile, Cowork) | Settings, then Connectors: find Loio and connect. |
| ChatGPT and Codex | Loio in the client's plugin or app directory. |
| Claude Code, Cursor, VS Code with Copilot, Copilot CLI, Antigravity, OpenCode, and Codex with this plugin installed from its repository | The Loio server this plugin adds to the client's MCP list: open the list (`/mcps` in OpenCode) and sign in. |
| Any other MCP client | Add the server URL `https://api.loio.com/mcp` to the client's MCP settings and sign in. |

Where Loio is listed in the client's directory, point the user to that listing: it has full access. A plugin's own server entry, or a server URL added by hand, registers the client itself and may get fewer features. If a Loio tool you expect is missing, or a call is refused for this app, say so and name the listed connector as the way to full access. Do not look for a way around it.

You cannot sign in for the user. Never ask for their Loio password, a token or a code, and do not change the client's MCP or permission settings yourself. A tool that later answers 401 means the session expired or access was revoked: ask the user to reconnect Loio in the client's connector settings.
