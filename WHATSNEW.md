# What's New — Upstream Merge (May 2026, v0.14.0 — second batch)

Changes merged from [NousResearch/Hermes-Agent](https://github.com/NousResearch/Hermes-Agent).

---

## New Features

### OAuth PKCE Security Fix (`fcd9011f8`)
OAuth PKCE state and code_verifier are now separated, fixing a security vulnerability.

### Web Search Plugin Architecture (`007a630b1` series)
Web search providers migrated to a plugin registry (matching image_gen pattern). Brave, DDGS, SearXNG, Exa, Tavily, Parallel, Firecrawl now all use the plugin system. Adds `ctx.register_web_search_provider()` facade.

### xAI Grok OAuth / SuperGrok (`b62c99797`)
Full OAuth support for xAI Grok via SuperGrok subscription. Includes entitlement-403 detection, recovery from prelude SSE errors, and grok-4.3 context bump to 1M.

### DeepSeek Thinking Mode (`068c24f8a`, `031b2ccb1`)
DeepSeek API now supports `thinking.type` and `reasoning_effort` mapping via `DeepSeekProfile`.

### OSINT Investigation Skill (`5f91b1a48`)
New optional `osint-investigation` skill for open-source intelligence gathering.

### Pinggy Tunnel Skill (`559c6ad94`)
New optional `pinggy-tunnel` skill for exposing local services.

### Darwinian Evolver Skill (`c9b32a654`)
New optional `darwinian-evolver` skill.

### LSP Semantic Diagnostics (`83b93898c`)
Real language server diagnostics in `write_file`/`patch` — TypeScript, Python, and more.

### Supports Parallel Tool Calls for MCP Servers (`395e9dd9e`)
MCP servers can now declare `supports_parallel_tool_calls`.

### Tool Override Flag (`016c772e7`)
Plugins can now replace built-in tools using the new tool override flag.

### X (Twitter) Search Tool (`74d0b392e`)
Gated X search tool with OAuth-or-API-key auth.

### SimpleX Chat Platform Plugin (`09d9724a0`)
Hermes can now connect to SimpleX Chat as a gateway platform.

### Cron Name-Based Job Lookup (`6682f91b8`)
Cron jobs can now be looked up and operated by name.

### Notion Skill Overhaul (`42070ecef`)
Notion skill updated for the May 2026 Notion Developer Platform changes.

### Gateway Rapid Follow-up Merge (`585d6b643`)
Rapid TEXT follow-ups during active sessions are now merged to reduce duplicate processing.

### Supply-Chain Advisory Checker (`c1eb2dcda`)
Hermes now has a built-in advisory checker that scans installed packages against known vulnerabilities and supply-chain alerts. Lazy-install framework with tiered fallback. Runs automatically on startup.

### Cross-Session 1h Prefix Cache for Claude (`7b7636655`)
Prompt caching now spans sessions with a 1-hour TTL for Claude models on Anthropic, OpenRouter, and Nous Portal. Significant cost/latency reduction for repeated context.

### Telegram Native Draft Streaming (`4ed293b38`)
Telegram gateway now uses Bot API 9.5+ `sendMessageDraft` for native draft streaming — smoother real-time output with less polling overhead.

### `HERMES_SESSION_ID` Exposed to Agent Tools (`271883447`)
The session ID is now available to agent tools via a `ContextVar` and env var. Useful for skills that need to correlate actions across a session.

### Telegram Notification Mode & Guest Mention Mode (`236f3b052`, `9aefa74a9`)
Two new Telegram modes: **notification mode** suppresses intermediate push notifications (quieter for long tasks); **guest mention mode** lets non-admin users trigger the agent via @-mention.

### Per-Platform Admin/User Split for Slash Commands (`a28243430`)
Gateway now supports separate admin and user slash command sets per platform. Allows finer-grained control over what each user type can invoke.

### `/handoff` Command — Cross-Platform Session Transfer (`878611a79`)
New `/handoff` command transfers a live session to another platform (e.g., from Telegram to CLI). Picks up conversation state without losing context.

### `hermes update` Refreshes CUA Driver + `install --upgrade` Flag (`ced1990c1`)
`hermes update` now also refreshes the computer-use agent driver. `hermes install --upgrade` added for explicit upgrade workflows.

### Stocks & Finance Skill (`896a7ce26`)
New optional skill: stock quotes, financials, and basic financial data via Yahoo Finance — no API key required.

### API Testing Skill (`4c57a5b31`)
New optional skill for API testing workflows.

### i18n — 16 Locales for Gateway Commands & Dashboard (`c39168453`)
All gateway slash commands and the web dashboard are now localized. 8 new locales added (16 total).

### LINE Messaging API Platform Plugin (`50f9fee98`)
Hermes can now connect to LINE Messaging API as a gateway platform.

### Kanban Dashboard Upgrades (`0ea234e09`, `3b122cc1a`, etc.)
Multiple Kanban improvements: batch QOL operations, stranded-task diagnostics, collapse/details view, i18n, optimistic UI for bulk actions.

---

## Security Fixes

### Environment Sanitization in Quick Commands (`f6736ced8`)
Env vars are now sanitized and output redacted in quick commands to prevent credential leakage. Removes write-only `_pending_messages` side channel.

### Supply-Chain Hardening — PyJWT Pinned to 2.12.1 (`pyproject.toml`)
PyJWT dependency pinned to exact version for reproducible supply-chain verification.

### psutil Added for Cross-Platform PID Management (`pyproject.toml`)
`psutil==7.2.2` replaces POSIX-only `os.kill(pid, 0)` idioms — safer on all platforms.

---

## Bug Fixes — Daily Use

| Commit | Fix |
|---|---|
| `bf1f40996` | Telegram: split-and-deliver oversized edits instead of silent truncation |
| `ea1d0462c` | CLI: vertical fallback for markdown tables wider than terminal |
| `1d0071675` | CLI/TUI: align CJK/wide-char markdown tables |
| `7026af4e2` | Agent: strip Codex data-URL images that cause ChatGPT account rejection |
| `976d8e27a` | Approval: catch `sudo` with `stdin`/`askpass`/`shell` privilege flags |
| `9520a1ccd` | Terminal: block `sudo -S` password guessing when `SUDO_PASSWORD` not set |
| `228a4d11a` | Config: warn loudly on YAML parse failure instead of silent default fallback |
| `111b859e4` | Auxiliary: evict async wrappers on poisoned client |
| `ace1c4ea8` | Discord: clean up typing indicator task after API error |
| `3c23b15f8` | TUI clipboard: skip native safety net on OSC52-capable terminals |

---

## Config Changes to Review

- **`tzdata==2025.3`** added (Windows only, no-op on macOS/Linux) — already in `pyproject.toml`
- **`psutil==7.2.2`** added — already in `pyproject.toml`
- No new env vars required for this merge
- `HERMES_SESSION_ID` is now set automatically in the agent environment

---

## New Skills (upstream bundled)

- `stocks-finance` — Yahoo Finance quotes and financials (no API key)
- `api-testing` — API testing workflows (optional)
