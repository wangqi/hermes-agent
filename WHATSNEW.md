# What's New — Upstream Merge (March 2026, batch 2)

Changes merged from [NousResearch/Hermes-Agent](https://github.com/NousResearch/Hermes-Agent) — 161 commits since the previous sync.

---

## Bug Fixes — Daily Use

| Commit | Fix |
|---|---|
| `e9ab711` / `3220bb8` | **Context overrun crash fixed** — HTTP 400 context errors (local LLMs, Z.ai/GLM) now trigger compression instead of aborting. Adds "context size" and "context window" phrases; moves context check above the generic 4xx abort handler. Fixes the "exceeds the model's maximum context length" crash. |
| `8311e89` | Preflight context compression + error handler ordering for model switches |
| `c886333` | Smart context length probing: agent descends tier list (2M→1M→512K→…→32K), caches result per model in `~/.hermes/context_length_cache.yaml`, and parses error messages for exact limits. No more 128K blind fallback. |
| `55c70f3` | Strip MarkdownV2 escape sequences from Telegram plaintext fallback |
| `014a5b7` | Prevent duplicate gateway instances from running simultaneously |
| `8ae4a6f` | Improve handling of empty responses after tool calls |
| `f75b1d2` | `execute_code` and `delegate_task` now respect disabled toolsets |
| `bc091eb` | Nous credential refresh on 401 error — retries after key remint |
| `3221818` | Respect `OPENAI_BASE_URL` when resolving API key priority (fixes custom endpoint setups) |
| `211b558` | Prevent data loss in skills sync when copy/update fails |
| `4f56e31` | Track origin hashes in skills manifest to preserve user-modified skills across syncs |
| `ab0f412` | Restore bundled skills accidentally removed in previous release |
| `6f49416` | Include `history_offset` in error return path (gateway) |

---

## Security Fixes

### Custom endpoint API key leak fixed (`94053d7`)
When using a custom `OPENAI_BASE_URL`, `OPENROUTER_API_KEY` was being leaked into requests even when not relevant. Now only the correct key for the active provider is sent.

### Config routing: API keys go to `.env` (`6055adb`)
`hermes setup` now routes API keys and tokens to `.env` instead of `config.yaml`, keeping secrets out of config files.

---

## New Features

### Z.ai / GLM, Kimi/Moonshot, MiniMax as first-class providers (`388dd47`, `e2821ef`)
Z.ai (and GLM, the alias) is now a named provider in the inference registry. If you set `ZAI_API_KEY` in `.env`, you can use `provider: zai` directly instead of the manual `OPENAI_BASE_URL` workaround. Aliases: `glm`, `z-ai`, `zhipu`. Same for `kimi-coding` and `minimax`.

**Action:** You can optionally switch from the current manual `OPENAI_BASE_URL` config to the native provider. Current setup still works — no change required.

### `/insights` command — usage analytics and cost estimation (`b52b37a`)
New `/insights` command shows per-model token usage and cost estimates across sessions. GLM/Kimi/MiniMax are listed as zero-cost in the pricing table.

### Local browser backend — zero-cost headless Chromium (`d29249b`)
New `local-browser` terminal backend uses `agent-browser` (headless Chromium) for web automation without a cloud sandbox. Zero cost. Requires `agent-browser` installed.

### Platform-conditional skill loading + Apple/macOS skills (`f668e9f`)
Skills can now declare platform requirements. New macOS-specific skills (using `osascript`, `shortcuts`, `pbcopy`, etc.) activate automatically on macOS.

### Clipboard image paste in CLI (`399562a`, `e93b4d1`)
Paste images from clipboard into the chat with Cmd+V (macOS) or Alt+V. Images are sent as multimodal context to the model.

### `hermes skills browse` — paginated skill hub browser (`ec0fe32`)
New subcommand to browse all available hub skills with pagination, without installing them.

### Optional skills (`f2e24fa`)
Skills can be marked as optional — bundled with Hermes but not activated by default. Reduces clutter for new installs.

### Modular setup wizard (`ab9cadf`, `82b18e8`)
`hermes setup` now has section subcommands (`hermes setup llm`, `hermes setup telegram`, etc.) and a tool-first UX flow.

### `/update` command for gateway platforms (`d400fb8`)
New `/update` slash command available in Telegram/Discord/Slack to trigger a self-update without SSH access.

### `execute_code` sandbox helpers (`efec4fc`)
New built-in helpers available in sandbox: `json_parse`, `shell_quote`, `retry`.

---

## New Skills

- **ascii-art** (`1008504`) — text banners via pyfiglet, cowsay, boxes; searches asciiart.eu and emojicombos.com
- **DuckDuckGo search** (`c2d8d17`) — Firecrawl fallback for web search without API keys
- **YC-Bench** (`b4fbb6f`) — long-horizon agent benchmark environment

---

## Config Changes to Review

1. **Z.ai native provider**: Can now use `ZAI_API_KEY` + `provider: zai` instead of manual `OPENAI_BASE_URL`. Current config still works fine.
2. **Context length cache**: `~/.hermes/context_length_cache.yaml` is created automatically per model. No action needed.
3. **API keys in `.env`**: `hermes setup` now writes API keys to `.env` (correct). If you manually set keys in `config.yaml` in the past, they still work but new wizard writes to `.env`.
4. **Optional skills**: Some bundled skills are now `optional: true` and not auto-activated. Run `hermes skills browse` to see what's available.

---

## Action Items for You

1. **Context fix active**: The context overflow crash that triggered the error `"Request N input tokens exceeds the model's maximum context length"` is now fixed. The agent will compress and retry instead of aborting.
2. **Z.ai provider**: Optionally add `ZAI_API_KEY=<your key>` to `.env` to use the native provider. Low priority — current setup works.
3. **`/insights`**: Run `/insights` in CLI or gateway to see session usage stats.
4. **Clipboard paste**: Cmd+V now pastes images in CLI. Alt+V also works.
5. **Restart gateway**: Run `launchctl stop ai.hermes.start && launchctl start ai.hermes.start` to pick up all changes.
