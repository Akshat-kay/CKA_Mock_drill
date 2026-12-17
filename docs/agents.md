# Agent integration guide

No AI account is needed for core practice. The skill is a plain folder following the [Agent Skills specification](https://agentskills.io/specification). Each host has its own discovery and tool permissions. The safest universal route: open the repo in an agent and ask it to read `AGENTS.md` and `skills/kubedrill/SKILL.md`. For a chat-only/free agent, paste SKILL.md and curriculum.md as instructions; run CLI commands in your own terminal, then paste outputs if desired. Native skill installation and MCP availability are not guaranteed on free tiers.

| Agent | Integration route (not end-to-end tested) |
|---|---|
| Codex | Open repo; read AGENTS.md and skill, or install skill in host's configured skills directory. |
| Claude Code | Open repo; read skill or copy folder to project/user skill directory documented by host. |
| GitHub Copilot | Open repo; use instructions or VS Code agent skills if enabled. |
| Cursor | Open repo; read instructions or use installed skill support. |
| Gemini CLI | Open repo; read instructions or native skill discovery if enabled. |
| ChatGPT | Paste instructions; if eligible, upload skill ZIP. No CLI execution implied. |
| Ollama/local LLM | Use local model as optional mentor, or supply skill prompt to your local agent. |

Avoid hardcoding host-specific installation paths; check host docs for installed version. For local Ollama, install and download a compatible model first; configure local-only mode following https://docs.ollama.com/faq . Run `python -m kubedrill mentor --model MODEL 'Explain why endpoints can exist while HTTP fails'`. The adapter uses only 127.0.0.1:11434, bypasses proxies and refuses redirects. The server itself must be configured local-only; no claim that a cloud model tag runs offline. Core commands remain fully functional without Ollama. First model/image downloads are not offline.

## MCP (experimental)

The read-only stdio adapter speaks the legacy 2025-11-25 protocol. Configure a compatible client with an absolute repository path and the local Python interpreter. Example configuration shape (client-specific placement varies):

```json
{"mcpServers":{"kubedrill":{"command":"python","args":["-m","kubedrill","mcp"],"cwd":"/absolute/path/to/kubedrill"}}}
```

If the host does not support `cwd`, install the CLI in its Python environment and omit it. The server exposes `list_drills`, `get_brief`, and `progress`; enabling the latter shares local performance data with the connected host on request. Review permissions and avoid cloud agents for private records. No arbitrary shell or live mutations are exposed. Basic stdio requests are tested; newer MCP revisions and client interoperability are not verified. Reference: https://modelcontextprotocol.io/specification/2025-11-25/basic/lifecycle .
