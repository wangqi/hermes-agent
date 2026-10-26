# What's New — Upstream Merge (October 2026, v0.14.0 → v0.22.5)

Changes merged from [NousResearch/Hermes-Agent](https://github.com/NousResearch/Hermes-Agent)
into this fork (merge commit `f681907c8b`; pre-merge fork tip preserved on branch
`backup/pre-sync-2026-10-26`).

Upstream releases covered: v0.15.0 (2026-05-28), v0.16.0 (06-05), v0.17.0 (06-19),
v0.18.x (07-01 → 07-07), v0.19.x (07-20 → 07-30), v0.20.x (08-03 → 08-27),
v0.21.x (08-31 → 09-24), v0.22.0 (10-13) → v0.22.5 (10-22). Roughly 48k non-merge
commits. More than half are Desktop app, plugin catalog, kanban and Bot-mode work, which this
Telegram-only launchd setup doesn't use. This summary focuses on the gateway, Telegram, voice,
Z.ai/GLM, memory, skills and security.

---

## Upgrade notes for this fork

- **Config schema migrated 0 → 52** (`hermes config migrate`). Backup:
  `~/.hermes/config.yaml.pre-v0.22.5.bak`. The only change to your file: top-level `max_turns`
  moved under `agent:` (`agent.max_turns: 100`). Upstream now defaults `agent.max_turns` to
  unlimited (`c32119b12c`). Delete your `100` if you want the new default.
- **Retired fork customizations (upstream superseded them):**
  - Custom `execute_code` / `delegate_task` tool-progress previews. Upstream has its own
    `_PREVIEW_BUILDERS`.
  - The "reply using `text_to_speech`" prompt injection for inbound voice messages. Use the native
    **`/voice on`** (voice_only mode) instead. **Send `/voice on` once in Telegram** to get voice
    replies to voice messages again. A bare `/voice` now explains the modes (`06268f11cc`).
  - Atlas Memory core wiring (the Atlas service was not running). The adapter is kept at
    `tools/atlas_memory_adapter.py`. If you want it back, it should be a standalone
    `MemoryProvider` plugin under `~/.hermes/plugins/` (in-tree memory providers are closed).
- **Kept:** `python-telegram-bot[webhooks]==22.8` in core deps (matches upstream's `[messaging]`
  extra pin).
- **Edge TTS is now an optional extra.** Install with
  `uv sync --inexact --extra messaging --extra edge-tts`. The extra pins `edge-tts==7.3.1`, which
  fixes the Edge TTS 403 errors (`67acaae656`).
- **Z.ai:** the upstream `zai` provider plugin already lists `glm-5.2` and adds native
  `reasoning_effort` for GLM-5.2/5.3 (`a6079dd350`, `01d8562fce`).
- **Known local issue (not caused by the upgrade):** Homebrew ffmpeg is broken (missing
  `libx265.215.dylib`), which breaks OGG/Opus voice bubbles and audio conversion. Fix with
  `brew reinstall ffmpeg` (or `brew upgrade ffmpeg`).
- **Default behavior changes that reach this setup** (your config doesn't override these keys):
  - Approvals default to **`smart`** mode with a **300 s** timeout (was `manual` / 60 s)
    (`62a76bd3d5`). An auxiliary-LLM guardian auto-approves low-risk commands and escalates the
    rest to you. To keep the old behavior, set `approvals.mode: manual`.
  - **Gateway sessions no longer auto-reset** (`9c272a306e`). The old default was daily at 4am
    plus 24h idle; the new default is `mode: none`. Context now carries over until compression or
    `/new`. To restore the old behavior, add a `session_reset:` section.
  - Voice messages are echoed back as a 🎙️ transcript before the reply. To silence this, set
    `stt.echo_transcripts: false` (`bfc5262725`).
  - `stt.language` defaults to `en` (`bc997a36a8`). Set it to `""` for auto-detect if you send
    Chinese voice notes.
  - `/new`, `/reset`, `/clear` and `/undo` ask for confirmation using Telegram buttons
    (`approvals.destructive_slash_confirm`). Pick "Always Approve" once to disable the prompt.
  - Background-process notifications default to a one-line ✅/❌ summary (`1c971769ec`).
- The legacy `cli.py --gateway` entry used by `scripts/hermes-start` still works. It now arms a
  startup watchdog. The gateway loop watchdog exits with code 75 when the event loop wedges, and
  your plist's `KeepAlive/SuccessfulExit=false` relaunches it, so no plist change is needed.

---

## New Features

### Native gateway voice mode (`06268f11cc`, `3a4aa2f8e6`, `592effcb2a`)
`/voice on|off|tts|status` is the supported way to get spoken replies on Telegram. It replaces this
fork's prompt-injection hack. A new provider-agnostic streaming TTS core with a shared sentence
chunker drives all speech output. TTS now normalizes units, symbols and markdown before synthesis
(`a9a9005f31`) and keeps file links and code blocks out of speech (`25f7bac318`).

### Edge TTS improvements (`67acaae656`, `20bcc9bd14`)
edge-tts is bumped to 7.3.1 to clear the Microsoft 403 errors. Edge speak-stream now streams sentence
by sentence instead of falling back to the whole text. Your `tts.edge.voice: en-US-AvaMultilingualNeural`
is unchanged. The `text_to_speech` tool also gained optional `speed` and `provider` parameters
(`8171e8ebb3`, `462b3cf994`).

### Groq / cloud STT upgrades (`a355db1ef5`, `a683ef95d2`, `d62533c27f`, `a10bd49ddd`)
A language hint is now passed to Groq, and language resolution is unified across providers. Silence
is trimmed with ffmpeg before upload (`stt.cloud_trim_silence`, default on), and long recordings are
split to fit each provider's upload cap instead of failing. Silence trimming needs a working ffmpeg,
so fix Homebrew first.

### Telegram UX upgrades
- **Status messages edit in place** instead of appending new bubbles (`9acf949e34`).
- **Your incoming message is pinned while the agent works** and unpinned when it finishes
  (`a724c3b9cf`).
- **Inline command picker** that searches every command and skill, with no 100-command menu cap
  (`5bdaea64ed`), plus inline choice pickers for `/reasoning` and `/fast` (`bd37ff9138`).
- **Streaming is on by default for Telegram**, using structured stream events and draft formatting
  (`195c4d2a98`, `787936d133`).
- Bot API 10.1 rich messages (tables, task lists, math) are available but opt-in
  (`telegram.extra.rich_messages`) (`12682d96b9`).
- Opt-in "Online/Offline" bot status line (`extra.status_indicator`) (`26e76a75e5`). The
  `drop_pending_on_cold_boot` knob keeps messages that arrived while the Mac was off
  (`a4a0447b04`).

### Durable reply delivery & stall detection (`5854aad8b5`, `c2088efe9e`, `a1838ea87a`)
Final responses are recorded in `state.db` before the platform send. If the gateway dies between
generating and delivering a reply, the reply is redelivered on the next boot (`gateway.delivery_ledger`,
default on). A session activity watchdog notifies you when a turn stalls. Telegram update receipts
survive adapter rebuilds and restarts, so restarts no longer lose or replay messages.

### Gateway commands
`/context` gives a detailed view of the context window (`4fe2fecf54`). `/sessions search <query>`
searches past sessions (`19d4174454`). Per-session `/model` overrides now persist across gateway
restarts (`30e947e0a0`). `/deny <reason>` relays your reason to the agent (`cb6c47af08`).

### New session commands: `/loop`, `/heartbeat`, `/refine`, `/btw`, `/undo`
- `/loop [interval] <prompt>` re-runs a prompt on a cadence inside the live session (`f79440e0f4`).
- `/heartbeat` fires a re-entry prompt when the session is idle (`6518aa184e`).
- `/refine [focus]` runs the memory/skill self-improvement review on demand (`8f2712725a`).
- `/btw` answers side questions with full context (`74a95a3ddf`).
- `/undo [N]` backs up N turns (`3f7d1c801d`).

### Memory tool: batches and `patch` (`38c8a9c10f`, `b5ba0abacb`, `cf2ffb3cbf`)
The built-in MEMORY.md/USER.md tool now accepts an `operations[]` batch, so the agent can consolidate
and add in one call instead of thrashing across turns near the char limit. A `patch` action edits one
span of an entry, and the old `replace` action is removed. Optional `memory.write_approval: true`
makes memory writes ask you first (default off). Secrets are scrubbed on every memory-provider
hand-off (`88704223d2`).

### Z.ai / GLM support (`a6079dd350`, `01d8562fce`, `8eeb6ec4c6`, `832c5f9bc9`, `1c702aa73e`)
GLM-5.2 has native `reasoning_effort` controls. GLM-5.3 is supported with a 1M context window and
reasoning effort (thinking-off is clamped correctly), and GLM-5.3-Flash is in the z.ai picker
(`a9611f3c6f`). Z.ai endpoint auto-detection is cached to disk to speed up startup, overload errors
use adaptive backoff, and GLM token-limit errors are classified as context overflow, which triggers
compression (`174fc958ab`). Custom providers now forward `reasoning_effort` (`f69a33794b`).
Upstream's no-model silent default became GLM-5.3 (`5239b1323e`). This doesn't affect you because
your config pins `glm-5.2`.

### Compression rework (`2107b86024`, `186cad02f9`, `72056faf8f`, `9de7dfe1cc`)
In-place compaction is now the default: one durable session id, and old messages are soft-archived
rather than rotated. Opt-in options:
- per-turn micro-compaction (`compression.micro_compact`)
- idle-triggered compaction (`compression.idle_compact_after_seconds`)
- an absolute token threshold
- prepared-ahead compaction (`32a636bc8d`)

Summary calls stream, with progress-aware timeouts.

### Smart approvals and deny rules (`62a76bd3d5`, `e2fe529efb`, `bd1db5460a`, `a0112ef26e`)
The smart guardian is now the default. You can add your own rules with `approvals.smart_policy`, and
the `approvals.deny` glob list blocks commands even under `--yolo`. After 3 consecutive guardian
denials (`denial_breaker_threshold`), the agent is forced to stop and ask you.

### Secrets sources (`2d16ec7fb7`, `5c4c0e9d9b`, `3d5dd8efa5`, `8d811f5c45`)
There is now a pluggable SecretSource layer: 1Password `op://` references, a `command` source, and
`${env:VAR}` references inside `config.yaml`. With these, the Telegram token and the Z.ai and Groq
keys don't have to live in plaintext `.env`.

### Skills: auto-load, create dir, stacked invocations (`1976869c01`, `42c2838674`, `9767e19b60`)
`skills.auto_load: [name, ...]` pins skills into every new session's prompt. This could pin
`customer-care` or `asc` for Aria. `skills.create_dir` routes agent-created skills to a chosen
directory. You can stack skill invocations, as in `/skill-a /skill-b do XYZ`. `/learn` distills a
reusable skill from a description (`e32ebc6aa2`).

### Cron changes (`ef04d846e9`, `0469740ab3`, `c9491e6a7d`)
Cron agents now run with memory enabled (MEMORY.md/USER.md load). Unpinned jobs follow the
current main model at fire time, so a `/model` switch also moves cron. `pinned=true` locks a model.
Per-job `failure_deliver` routes or suppresses failure notices.

### Gateway multiplexer (`a10bbf95bb`, `e2fc493427`)
One gateway process can now serve every profile (`gateway.multiplex_profiles`, default on).
There's no effect while you run only the default profile. `hermes update` may auto-migrate
per-profile fleets (`gateway.auto_multiplex_migration`). Since you sync with git, not
`hermes update`, this won't trigger.

### Webapp served from the gateway (`fff24cff13`, `463af9d5c7`)
The gateway can serve a web chat UI on its own listener (`webapp.enabled`, default off,
`127.0.0.1:9120`). `hermes webapp` opens it.

---

## Security Fixes

| Commit | Fix |
|--------|-----|
| `f6234d00c5` | GitSpawn RCE class closed: a malicious repo's `.git/config` no longer executes during context gathering (GHSA-7x36-8jrh-v4p…) |
| `fe66596df3` | Writes to SOUL.md, AGENTS.md, CLAUDE.md and `.hermes` config always need human approval, even under `--yolo` |
| `a658f3b28b` | Dynamic Hermes secrets stripped from all subprocess environments |
| `24a6fb6448` / `3ae25e0fbd` | Secrets scrubbed from voice command and playback subprocess environments |
| `0997a23e57` | Secrets redacted from config file reads |
| `6c7cfd6621` | Secrets redacted in background-process notifications |
| `3933fdf63b` | URL fetches supplied by a remote party go through the SSRF guard |
| `500c2b1e46` / `42626da1ce` | SSRF redirect-guard bypass closed; DNS resolutions pinned |
| `7534b5be2c`, `a81b519d41`, `17f07aebdc`, `0c0b4b6989` | Hardline `rm -rf` and approval bypasses closed (quoting, `${HOME}`, line continuation, `$IFS`) |
| `54f32af4a7` | Debug-log upload requires explicit consent |
| `999b19b6ed` | Telegram model-picker callbacks re-check authorization |
| `9345c67854` | Webhook per-route toolsets bound to the authenticated route (GHSA-2fmg-cjqm-hhrj) |
| `7b57cda6d9` | Dotted and Zhipu (Z.ai) API keys are redacted in logs |
| `0346b3ba6a`, `33836d5054`, `5aa2f1b56c`, `27c6146381` | Dependency CVEs: PyJWT, aiohttp 3.14.5, certifi, Pillow 13 |

---

## Bug Fixes — Daily Use

| Commit | Fix |
|--------|-----|
| `67acaae656` | Edge TTS 403 errors fixed (edge-tts 7.3.1) |
| `7085fbf775` | A failed TTS synthesis no longer deletes an existing audio file |
| `59b2aeef6c` | A structured STT error response is never pasted into the transcript |
| `4d1f6deffb` | A voice note or photo sent while the agent is busy stays one turn |
| `5907983b96`, `a6d7e08fd1` | Telegram processes updates concurrently while keeping same-chat order |
| `fb2f3e213a` | Telegram sends and edits are paced per chat, avoiding flood-limit errors |
| `e26d4cb3e3` | Telegram approval prompts arrive as push notifications instead of silently |
| `5f7b1e2d65`, `ecffe12eae` | Telegram code fences render correctly, including inline triple backticks and progress fences |
| `97051e4194` | Large Telegram video uploads keep their real aspect ratio and get a thumbnail |
| `2c8e2e02af`, `3e920deab6` | A bare or renamed `custom` provider resolves correctly on gateway cold start |
| `2d9f116351` | Z.ai/Kimi base_url host matching is anchored, so no substring false positives |
| `1e1fa5afd3` | Wakes admitted before a restart drain still run |
| `b5ba0abacb` | Memory "replace" no longer eats sibling facts (new `patch` action) |

---

## Config Changes to Review

Run `hermes config get <key>` to see the effective value. New sections relevant here:

| Key | Default | Notes |
|-----|---------|-------|
| `approvals.mode` / `approvals.timeout` | `smart` / `300` | Was `manual` / `60` |
| `approvals.deny` / `approvals.smart_policy` | `[]` / `""` | Hard blocks / guardian instructions |
| `approvals.destructive_slash_confirm` | `true` | Confirm `/new`, `/reset`, `/undo` |
| `session_reset` (gateway) | `mode: none` | Was daily + idle reset |
| `stt.echo_transcripts` | `true` | 🎙️ transcript echo on voice notes |
| `stt.language` | `en` | `""` = auto-detect (for Chinese voice) |
| `stt.cloud_trim_silence` | `true` | Needs ffmpeg |
| `tts.keep_warm_seconds`, `tts.streaming.min_len` | `60`, `20` | Local engines / streaming chunker |
| `telegram.extra.rich_messages` | `false` | Bot API 10.1 rich formatting |
| `telegram.extra.dm_topic_auto_transfer` | `false` | `/topic` mode for DMs |
| `memory.write_approval` | `false` | Ask before memory writes |
| `memory.provider` | `""` | Built-in only (your setup) |
| `skills.auto_load` / `skills.create_dir` | `[]` / unset | Pin skills / route created skills |
| `compression.in_place` | `true` | Single durable session id |
| `compression.micro_compact` / `idle_compact_after_seconds` | `false` / `0` | Opt-in |
| `gateway.delivery_ledger` | `true` | Redeliver replies lost to a crash |
| `gateway.loop_watchdog` | `true` | Exit 75 on wedged loop; launchd relaunches it |
| `gateway.multiplex_profiles` | `true` | No-op with a single profile |
| `sessions.auto_prune` | `false` | Asks once when disk runs low |
| `telemetry.shared_metrics.enabled` / `send` | `false` / `false` | Opt-in; you may see a one-time consent offer |
| `webapp.enabled` | `false` | Gateway-served web UI |
| `secrets.*`, `vault.*` | — | 1Password/command secret sources, browser vault |
| `curator.prune_builtins` | `false` | Bundled skills are no longer auto-archived (`1b8e4c513d`) |

Removed or moved: top-level `max_turns` → `agent.max_turns` (migrated); `browser.backend` dropped in
v52 (`a9f890f4a6`); fork-only `atlas_memory` section is gone.

---

## New Skills

Bundled skills were slimmed in `c49fa88b80`: 15 moved to `optional-skills/`, the six `github-*`
skills merged into `skills/software-development/github`, and `pdf` absorbed OCR. Your fork skills
(`skills/app-store/asc`, `skills/social/x-manage`, `skills/email/customer-care`,
`skills/github/upstream-sync`) are still in the tree.

New bundled skills relevant to this setup:
- `productivity/docx`, `xlsx`, `pdf` — Office documents (`afb7bf6a5a`)
- `email/email-inbox-triage` — sits next to `customer-care` / `himalaya` (`ebb242d813`)
- `research/competitor-news-monitor` (`309c9bbbe9`), `research/grounded-citations` (`43c79cd84a`)
- `productivity/meeting-action-items` (`8dcebded58`), `weekly-review-planning` (`6eaea9c701`),
  `product-price-monitor` (`56d9e75db8`)
- `productivity/box` (`e450b09dd1`)

Notable optional skills (`hermes skills install official/<category>/<skill>`):
`creative/social-media-content-calendar` (`5cc4c2d30d`), `social-media/reddit-reading` and
`research/rss-feeds` (`4dc9988f78`, made optional in `abd83ab560`), `web-development/publish-site`
(`5c57e77541`), `security/unbroker` (`c2828f2b9b`).

Removed for security: `blender-mcp` (upstream compromise, `bdbdfead04`).
