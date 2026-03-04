# What's New — Upstream Merge (March 2026)

Summary of upstream changes from [NousResearch/Hermes-Agent](https://github.com/NousResearch/Hermes-Agent) merged into this fork.

---

## 🔌 MCP (Model Context Protocol) Client Support

Full MCP client integration — connect external MCP servers to expose additional tools to the agent.

- Config via `~/.hermes/config.yaml` → `mcp:` section (see `docs/mcp.md`)
- Supports HTTP transport, reconnection, and security hardening
- `/reload-mcp` command in CLI/gateway reloads servers at runtime
- Resources and prompts from MCP servers are surfaced to the agent
- Parallel server discovery at startup
- New tool: `tools/mcp_tool.py`

## 🏠 Home Assistant Integration

New `tools/homeassistant_tool.py` allows the agent to control Home Assistant directly.

- REST tools: get/set entity states, call services
- WebSocket gateway: real-time event streaming
- Entity ID validation and service domain blocklist for safety
- Config: `~/.hermes/config.yaml` → `homeassistant:` section
- New gateway platform: `gateway/platforms/homeassistant.py`
- Install: `uv sync --extra homeassistant`

## 🧠 Honcho AI-Native Memory

Honcho provides cross-session user modeling as a complement to `USER.md`.

- Auto-enabled when `HONCHO_API_KEY` is present in `.env`
- Enriches agent context with inferred user preferences across sessions
- New module: `honcho_integration/`
- New tools: `tools/honcho_tools.py`
- Install: `uv sync --extra honcho`

## 🔐 Security Fixes

Several important security patches applied:

- **Prompt injection**: Multi-word bypass fixed in `skills_guard` (8 patterns patched, e.g. "ignore ALL prior instructions" now caught)
- **Path traversal**: `skill_view` now uses `Path.is_relative_to()` for boundary check
- **Shell injection**: `bg_command` uses `shlex` to safely quote commands (fixes unquoted user input)
- **Document processing**: Path traversal, size bypass, and prompt injection patched
- **`re.DOTALL`**: Added to dangerous command detection to prevent multiline bypass
- **`None` content**: Handled across codebase to prevent crashes (fixes #276)

## 📡 Gateway Improvements

- **MEDIA deduplication** (replaces our `history_offset` fix): Path-based deduplication against `_history_media_paths` — safe even when context compression shrinks the message list (fixes #160)
- **`/retry`, `/undo`, `/compress`, `/reset` commands**: Now properly persist transcript changes (fixes #210)
- **`/compress` and `/usage` commands**: Available in both CLI and gateway
- **Subagent visibility**: Gateway now exposes subagent tool calls and `<think>` blocks to users (fixes #169)
- **Session search**: Current session excluded from `session_search` results
- **WhatsApp DM fix**: `_quick_key` now matches `_generate_session_key` for correct session routing
- **Discord channel topic**: Included in session context
- **User allowlist**: Access control configuration in gateway setup
- **Interactive setup wizard**: Guided setup for Telegram, Discord, Slack, WhatsApp

## 🛠️ CLI Improvements

- **`/verbose` command**: Toggle debug output at runtime
- **`/usage` command**: Display session token usage
- **`/compress` command**: Manually compress conversation context
- **Dynamic skill slash commands**: Skills can register their own `/` commands via `agent/skill_commands.py`
- **Shell noise filtering**: Cleaner command execution with login shell
- **Toolset selection**: Platform-specific toolset with API key validation
- **Tool call details**: Gateway shows detailed tool arguments based on config

## 🔧 Agent Fixes

- **Reasoning items**: Summary handling for thinking/reasoning blocks
- **Mistral 422 fix**: Strip `finish_reason` from assistant messages
- **413 handling**: Large payloads trigger context compression instead of aborting
- **Context compressor**: Handles `None` content properly
- **Context compression config**: Moved from env vars to `config.yaml`
- **`delegate_tool`**: `DEFAULT_MAX_ITERATIONS` increased 25 → 50
- **Conversation history**: Copied before passing to subagents to prevent mutation
- **`load_cli_config()`**: Now carries over non-default config keys
- **`<think>` block leakage**: Stripped from final response before sending to users
- **TTS accumulation**: Voice messages no longer accumulate across turns

## 🪝 Event Hooks System

New lifecycle hooks for extending agent behavior.

- Config: `~/.hermes/config.yaml` → `hooks:` section
- Hooks fire on events: `on_tool_call`, `on_response`, `on_session_start`, etc.
- See `docs/hooks.md` for full reference

## 🌐 OpenAI Codex Provider

New provider runtime for OpenAI Codex via OAuth.

- Set `CODEX_API_KEY` or authenticate via OAuth (`hermes_cli/auth.py`)
- `hermes_cli/codex_models.py` — Codex model enumeration
- `hermes_cli/runtime_provider.py` — unified provider resolution

## 🔁 OpenRouter Improvements

- Provider routing config: `~/.hermes/config.yaml` → `openrouter:` section
- `OPENROUTER_API_KEY` now properly prioritized over `OPENAI_API_KEY` in all code paths

## 📦 New Skills

- `skills/domain/domain-intel/` — Domain intelligence operations CLI
- `skills/mcp/native-mcp/` — MCP server connection skill
- `skills/software-development/` — 5 new Superpowers development skills:
  - `requesting-code-review`
  - `subagent-driven-development`
  - `systematic-debugging`
  - `test-driven-development`
  - `writing-plans`

## 🪟 Windows Support

Native Windows support via Git Bash added (not relevant to your macOS setup, but good to know the codebase now handles Windows paths, env vars, and venv correctly).

## Other Fixes

- **`has_any_sessions()`**: Now uses database session count instead of in-memory state
- **Disk usage glob**: Uses task-specific pattern instead of global `**`
- **Cron jobs**: Atomic write prevents data loss on save
- **`build_session_key()`**: Extracted as single source of truth (fixes WhatsApp DM routing)
- **`session_search`**: Excludes current session from results
- **Sensitive text redaction**: New `agent/redact.py` module
- **Docker volumes**: Custom volume mounts configurable via `docker_volumes` config key
- **Telegram documents**: PDF, text, and Office file processing added

---

## Action Items for You

1. **MCP**: Read `docs/mcp.md` if you want to connect external MCP servers to the agent.
2. **Hooks**: Read `docs/hooks.md` to extend agent behavior at lifecycle events.
3. **Home Assistant**: Add `homeassistant:` section to `~/.hermes/config.yaml` and run `uv sync --extra homeassistant` if you use HA.
4. **Honcho**: Add `HONCHO_API_KEY` to `.env` and run `uv sync --extra honcho` if you want cross-session user modeling.
5. **`/compress` and `/usage`**: Available in gateway now — use `/usage` to monitor token consumption.
6. **MEDIA fix**: Our local `history_offset` fix has been superseded by upstream's path-based approach. This merge preserves the upstream implementation (better for compression edge cases).
7. **Security patches**: All applied automatically via this merge — no config changes needed.
