# What's New — Upstream Merge (March 2026)

Changes merged from [NousResearch/Hermes-Agent](https://github.com/NousResearch/Hermes-Agent).

---

## New Features

### Tavily Web Search Backend (`d2b10545`)
Tavily added as a web search/extract/crawl backend alongside DuckDuckGo and Parallel. Set `TAVILY_API_KEY` to enable it.

### Parallel Web Search Backend (`4433b833`)
Parallel.ai added as an alternative web search and extraction backend. Set `PARALLEL_API_KEY` to enable.

### `.hermes.md` Per-Repository Project Config (`695eb042`)
Hermes now auto-discovers a `.hermes.md` file in the current working directory and injects it into the system prompt. Drop a `.hermes.md` in any project repo to give the agent project-specific context without editing `SOUL.md`.

### Auto Session Titles (`e5fc9168`)
Sessions are automatically titled after the first exchange — no more unnamed sessions in history.

### Pre-call Sanitization + Post-call Tool Guardrails (`85993fbb`)
Tool calls are sanitized before dispatch and validated after. Reduces errors from malformed arguments passed by the LLM.

### Eager Rate-limit Fallback to Backup Model (`9f81c11b`)
When the primary model returns a rate-limit error, Hermes immediately retries with the configured backup model instead of failing.

### `session:end` Lifecycle Hook (`1314b4b5`)
A new `session:end` event is emitted when a session ends. Hook scripts can now react to session teardown (e.g., for logging or cleanup).

### Subagent Delegation Config (`config.py`)
New `delegation` config block: override the provider/model/base_url used by `delegate_task` so child agents can run on a cheaper or faster model than the parent.

### Telegram HTML Auto-detect (`b16186a3`)
The Telegram gateway now auto-detects HTML tags in agent responses and switches to `parse_mode=HTML` automatically. Reduces formatting errors for responses that mix Markdown and HTML.

### DingTalk Platform Adapter (`a6dcc231`)
Full DingTalk gateway adapter added. Supports incoming messages and outbound replies via the DingTalk API.

### Mattermost + Matrix Adapters (`cd67f60e`)
Two new gateway platforms: Mattermost (self-hosted Slack alternative) and Matrix (federated chat protocol).

### SMS via Twilio (`07549c96`)
SMS platform adapter added using Twilio. Set `TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN`, and `TWILIO_PHONE_NUMBER` to enable.

### Website Blocklist for Web/Browser Tools (`30c417fe`)
An optional blocklist prevents web and browser tools from accessing configured domains. Default is off; enable in config.

### Interactive MCP Tool Configuration (`ce7418e2`)
`hermes tools` now has an interactive MCP tool configuration menu for enabling/disabling MCP servers without editing YAML manually.

### Route-aware Pricing Estimates (`d417ba2a`)
Cost estimates for API calls now account for routing (e.g., OpenRouter) so the displayed token cost is more accurate.

### Summary Base URL for Compression (`d1d17f4f`)
New `summary_base_url` config for compression — allows routing compression/summarization calls to a different (cheaper) endpoint. Compression config moved to YAML-only (no longer read from env vars).

---

## Security Fixes

### `.env` File Permissions Restricted to Owner (`32dbd31b`)
`.env` files are now created with `0600` permissions (owner read/write only).

### PII Redaction in Gateway YAML Logging (`7c9beb58`)
Gateway YAML log output now redacts sensitive keys using the `RedactingFormatter`.

### Website Blocklist (`30c417fe`)
Blocks web and browser tools from accessing a configurable list of domains — prevents accidental data exfiltration via tool calls.

---

## Bug Fixes — Daily Use

| Commit | Fix |
|---|---|
| `548cedb8` | Context compressor no longer produces consecutive same-role messages after compression |
| `70219104` | Corrupt transcript lines are skipped on load instead of crashing the session |
| `5301c017` | Cron naive ISO timestamps made timezone-aware to prevent scheduling bugs |
| `d81de2f3` | Memory tool uses file-locking on read-modify-write to prevent concurrent data loss |
| `1264275c` | `compression_attempts` counter now resets each loop iteration |
| `24282dce` | `length_continue_retries` resets after successful continuation |
| `1f0bb874` | Cron `get_due_jobs` race window fixed (was reading jobs.json twice) |
| `0de75505` | Anthropic adapter: `tool_choice=none` no longer allows tool calls |
| `8b411b23` | Anthropic adapter: consecutive assistant messages with mixed content types are now merged |
| `8b851e2e` | Missing `messaging` toolset definition added |
| `efa778a0` | 4 `SessionDB` methods now have proper thread locks |
| `8cd4a966` | Browser session creation race condition that could orphan cloud sessions is fixed |
| `cd6dc4ef` | Message role violations in JSON recovery and error handler fixed |
| `718d4b01` | Gateway skill slash-command handler uses correct `task_id` variable |
| `f613da42` | Missing `subprocess` import in `_install_neutts_deps` added |
| `6832d60b` | SMS gateway uses persistent HTTP session; Matrix MIME types corrected |

---

## Config Changes to Review

- **`summary_base_url`** — new optional key under `compression` in `config.yaml`. Set to route compression calls to a separate endpoint.
- **`delegation`** — new block in `config.yaml` (defaults empty = inherit parent). Set `model`, `provider`, `base_url`, `api_key` to route subagent calls differently.
- **Tavily**: set `TAVILY_API_KEY` env var to enable Tavily web search.
- **Parallel**: set `PARALLEL_API_KEY` env var to enable Parallel web search.
- **DingTalk**: set `DINGTALK_APP_KEY`, `DINGTALK_APP_SECRET`, `DINGTALK_ROBOT_CODE` to enable.
- **Mattermost**: set `MATTERMOST_URL`, `MATTERMOST_TOKEN` to enable.
- **Matrix**: set `MATRIX_HOMESERVER`, `MATRIX_USER`, `MATRIX_PASSWORD` to enable.
- **Twilio SMS**: set `TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN`, `TWILIO_PHONE_NUMBER` to enable.

---

## New Skills

- **`inference.sh`** — terminal-based skill for running inference via inference.sh (no custom tools needed)
- **`AgentMail`** — agent-owned email inboxes via the AgentMail service
- **`Solana`** — Solana blockchain interactions (converted from a tool to a skill)
- **`OpenClaw migration`** — migration skill for agents moving from OpenClaw to Hermes
