# Hermes Customizations

This document tracks all customizations made on top of upstream Hermes Agent.

---

## 1. LLM Provider — DeepSeek (deepseek-flash)

Hermes uses DeepSeek's official API through the built-in `deepseek` provider (switched from
Z.ai `glm-5.2` in the Dec 2026 sync). `~/.hermes/config.yaml` is the single source of truth
for routing (`model` must be a dict, not a plain string):

```yaml
model:
  default: deepseek-flash
  provider: deepseek
  base_url: https://api.deepseek.com/v1
```

`DEEPSEEK_API_KEY` is exported from `~/.env.sh`, which `scripts/hermes-start` sources before
launching (launchd does not read the shell profile). The old Z.ai key is still
`OPENAI_API_KEY` in `.env`; config backup before the switch:
`~/.hermes/config.yaml.pre-deepseek.bak`.

---

## 2. Persona — Aria (`~/.hermes/SOUL.md`)

A custom persona file replaces the default Hermes identity.

- **Name:** Aria
- **Role:** Senior female director, mobile app marketing expert
- **Expertise:** App Store dynamics, ASO, user acquisition, AI/Privacy AI products
- **Tone:** Professional, witty, warm, direct — not a generic assistant
- **Knowledge base:** Points to `/Users/wangqi/disk/projects/acmeup_privacyai/knowledge/`
  for Privacy AI product docs (manual, App Store copy, features, review replies)

The agent reads knowledge files on demand via `read_file` / `search_files` tools.

---

## 3. Gateway — Improved Tool Previews in Telegram (retired)

Upstream now ships its own `execute_code` / `delegate_task` previews (`_PREVIEW_BUILDERS`
in `agent/display.py`), so the fork's custom previews were dropped in the Oct 2026 sync.

---

## 4. Voice — STT + TTS via Groq and Edge TTS

### 4a. STT — Groq (cloud)

**Commit:** `2e0aa38` — `feat(stt): add Groq provider support for voice transcription`

**File:** `tools/transcription_tools.py`

Multi-provider STT module using an OpenAI-compatible API. Supported providers: `groq`, `openai`.

**Active config (`~/.hermes/config.yaml`):**
```yaml
stt:
  enabled: true
  provider: groq
```

`stt.base_url` overrides the endpoint. `stt.model` overrides the default model.

### 4b. TTS — Edge TTS (auto-reply with voice)

**Commits:**
- `5a9ed3a` — `fix(gateway): instruct agent to reply with TTS when user sends a voice message`
- `d593b93` — `fix(gateway): only scan new-turn messages for MEDIA tags, not full history`

**File:** `gateway/run.py`, `tools/tts_tool.py`

**Active config (`~/.hermes/config.yaml`):**
```yaml
tts:
  provider: edge
  edge:
    voice: en-US-AvaMultilingualNeural
```

Edge TTS is free, requires no API key, and outputs MP3 converted to OGG Opus via ffmpeg
for Telegram voice bubbles.

**Voice replies to voice messages:** handled by upstream's native voice mode. Send
`/voice on` once in the Telegram chat (mode `voice_only`, persisted in
`~/.hermes/gateway_voice_mode.json`). `/voice tts` replies with voice to every message;
`/voice off` disables it. The fork's old prompt-injection approach (appending a
"reply using text_to_speech" instruction to the transcript) and its MEDIA-dedup fix were
both superseded upstream and removed in the Oct 2026 sync.

Edge TTS is an optional extra upstream; install it with
`uv sync --inexact --extra messaging --extra edge-tts`.

---

## 5. Skills

All custom skills live under `skills/` and are synced to `~/.hermes/skills/` on startup
via `tools/skills_sync.py`.

### 5a. App Store Connect (`skills/app-store/asc/`)

**Commit:** `157af0d` — `feat(skills): add App Store Connect (asc) skill`

Skill for managing iOS/macOS apps via the `asc` CLI tool. Covers:
- Authentication and session management
- App submission and TestFlight distribution
- Metadata and screenshots management
- Code signing and provisioning profiles
- Analytics and sales reports
- In-App Purchases

Includes generated reference files from `asc docs show reference/api-notes`.

### 5b. X / Twitter Management (`skills/social/x-manage/`)

**Commit:** `c4938d9` — `feat(skills): add x-manage skill for X (Twitter) via xurl CLI`

Skill for managing X (Twitter) via the `xurl` CLI. Covers:
- Post, reply, quote, like, repost
- Search and timeline browsing
- Mentions and DMs
- Bookmarks
- Follow/unfollow
- Multi-account management

### 5c. Customer Care Email (`skills/email/customer-care/`)

**Commits:**
- `7969cbe` — `feat(skills): add customer-care email management skill`
- `4d8171b` — `fix(skills): update customer-care skill with correct himalaya account`

Skill for managing Privacy AI support emails via the `himalaya` CLI. Covers:
- Reading and summarizing unread support emails from the `customercare` account
- Drafting replies informed by the Privacy AI knowledge base
- Handling refunds, bug reports, feature requests, and difficult customers
- Always presents draft for human approval before sending
- Tone aligned with Aria's professional/warm persona

Uses account name `customercare` with correct himalaya flag syntax (`-a` on subcommands).

---

## 6. Startup Script (`scripts/hermes-start`)

**Commits:**
- `6b0e2f2` — initial script
- `ba14420` — `feat(scripts): add launchd service management to hermes-start`

A bash script that replaces `uv run python cli.py` as the standard way to start Hermes.

**What it does (run mode):**
1. Stops any existing Hermes process (SIGTERM → 5s grace → SIGKILL) to prevent duplicates
2. Sources `~/.env.sh` if present (provider keys such as `DEEPSEEK_API_KEY`)
3. Launches Hermes via `uv run python cli.py`, forwarding all arguments

**Usage:**
```bash
./scripts/hermes-start            # interactive mode
./scripts/hermes-start --gateway  # gateway mode
```

**Service management (macOS launchd):**
```bash
./scripts/hermes-start install    # install as login service (auto-starts on login, restarts on crash)
./scripts/hermes-start uninstall  # remove the service
./scripts/hermes-start status     # show launchctl status + recent logs
```

Installed plist: `~/Library/LaunchAgents/ai.hermes.start.plist`
Logs: `~/.hermes/logs/gateway.log` and `gateway.error.log`

**Hourly health check (replaces the nightly 2 AM restart):**
```bash
./scripts/hermes-start check                # restart ai.hermes.start only if it is down
./scripts/hermes-start install-healthcheck  # install ai.hermes.healthcheck (StartInterval 3600)
```
`check` restarts the service when launchd shows no process, the `gateway_state.json` pid is
dead, `gateway_state` is not `running`, or the heartbeat is older than 30 minutes.
Log: `~/.hermes/logs/healthcheck.log`. The old `ai.hermes.restart` agent (daily
`kickstart -k` at 02:00) is unloaded and kept as
`~/Library/LaunchAgents/ai.hermes.restart.plist.disabled`.

---

## 7. Dependencies — Telegram client in core deps

**File:** `pyproject.toml`

Upstream ships `python-telegram-bot` only in the `[messaging]` extra. `hermes-start` launches
through `uv run`, which syncs base dependencies only, so the fork keeps
`python-telegram-bot[webhooks]` in core `dependencies`. Keep its pin identical to the
`[messaging]` extra on every upstream sync, then run `uv lock`.

---

## 8. Atlas Memory backend (dormant)

**Commit:** `d15efdd` — `feat(memory): add Atlas Memory backend with semantic search support`
**File:** `tools/atlas_memory_adapter.py` (kept in tree)

The core wiring (`atlas_memory` config key, `AIAgent` store selection, `memory` tool
`search` action) was removed in the Oct 2026 sync: the Atlas service at
`127.0.0.1:6420` was not running, so the adapter was already falling back to the local
`MEMORY.md` / `USER.md` files. Upstream policy now requires new memory backends to ship as
standalone `MemoryProvider` plugins in `~/.hermes/plugins/`; port the adapter there if
semantic memory search is needed again.
