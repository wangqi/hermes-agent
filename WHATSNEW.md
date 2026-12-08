# What's New — Upstream Merge (December 2026, v0.22.5 → v1.0.0)

Changes merged from [NousResearch/Hermes-Agent](https://github.com/NousResearch/Hermes-Agent)
into this fork (merge commit `2ce2487224`; pre-merge fork tip preserved on branch
`backup/pre-sync-2026-12-08`, fork v0.22.5 at `86a9c55319`). The only conflict was `uv.lock`
(took upstream and re-locked; the result was identical).

Upstream releases covered: v0.22.6 (2026-11-02), v0.22.7 (11-03), v0.23.0 (11-05),
v0.23.1 (11-09), v0.23.2 (11-16), v0.23.3 (11-19), v0.23.4 (11-23), v0.23.5 (11-27),
v0.23.6 (12-01), v1.0.0 (12-08). Roughly 26.5k non-merge commits. Most of them are Desktop app,
Bot-mode/rooms, kanban, plugin catalog, persistence-backend and Windows work, which this
Telegram-only launchd setup doesn't use, so they are skipped here. This summary focuses on the
gateway, Telegram, voice, DeepSeek, memory, skills, cron, config and security.

---

## Upgrade notes for this fork

- **Config schema auto-migrated 52 → 57** on first load. Nothing else in `~/.hermes/config.yaml`
  changed, because none of the steps matched a key you had set:
  - 53: `agent.clarify_timeout` 3600 → 90 s
  - 54: `prompt_caching.cache_ttl` defaults to `auto` (`1a2c40eabf`)
  - 55: records the Labs platforms leaving core
  - 56: MoA Codex advisor gpt-5.5 → gpt-6.1-sol
  - 57: `delegation.max_iterations` 250 → unlimited

  These new defaults now apply to you because your file doesn't override them.
- **Model switched from Z.ai to DeepSeek.** It was `glm-5.2` on provider `custom`
  (`https://api.z.ai/api/coding/paas/v4`). It is now `deepseek-flash` on the built-in
  `deepseek` provider (`https://api.deepseek.com/v1`). Backup:
  `~/.hermes/config.yaml.pre-deepseek.bak`. `DEEPSEEK_API_KEY` comes from `~/.env.sh`, which
  `scripts/hermes-start` now sources because launchd doesn't read the shell profile. The
  provider profile treats `deepseek-flash` as thinking-capable. It always sends `thinking`
  explicitly, which avoids the `reasoning_content` echo 400 after tool calls, and it maps effort
  onto DeepSeek's `reasoning_effort`. `/reasoning off` disables thinking.
- **Kept:** `python-telegram-bot[webhooks]==22.8` in core deps. It still matches the
  `[messaging]` / `telegram` extra pin. Telegram is now a bundled platform plugin
  (`plugins/platforms/telegram/`) that upstream lazy-installs, and the core pin keeps it
  available under `uv run`.
- **`hermes chat --oneshot` / `-z` attaches to the running gateway.** The in-process runner
  was removed (`936f3465f8`). While a gateway from an older version is still running, oneshot
  fails with "Gateway connection failed". **Restart the gateway** (`scripts/hermes-start`, or
  `launchctl kickstart -k gui/$UID/ai.hermes.start`) to fix it.
- **Breaking or removed upstream items, and whether they reach this setup:**
  - **Unattended remote-repo writes are refused** (`817088ebc3`). Under
    `approvals.unattended_mode: deny` (the default), cron, `-q`, webhook and wake turns refuse
    `git push` to main/master, `gh pr merge`, `gh release create/delete` and `gh api` writes.
    Feature-branch pushes still work. If a cron job (for example `upstream-sync`) pushes to
    main, add the rule key from the refusal to `command_allowlist`.
  - Built-in `browser_*` tools deleted. Only the CDP tools (`browser_exec`, `browser_cdp`,
    `browser_dialog`, `browser_vault`) remain, and Camofox is now a catalog plugin
    (`68500d9ff9`).
  - In-tree MCP catalog deleted (`a789234d31`). Already-installed `mcp_servers` keep loading.
  - ByteRover and RetainDB memory providers removed (`8542222e56`). You use built-in memory,
    so this has no effect.
  - The old session store is gone (`be3d6affc8`). `state.db` is now served by
    `persistence/sqlite`. The CJK FTS5 tokenizer was also removed (`0a0dab0686`), so
    `sessions.cjk_fts` / `HERMES_CJK_FTS` have no effect. CJK search uses the trigram/LIKE
    routes, as it effectively did before.
  - GitHub Copilot, Google/Gemini, DingTalk, WeCom, Weixin, QQ Bot, Feishu, Yuanbao, Home
    Assistant, Spotify and others left core for Labs/catalog plugins (`1da2eb42dc`,
    `009e20cfc1`). None of these are used here.
  - `prompt_caching.cache_warming` was removed: warming is always on during long tool runs and
    idle warming is gone (`d8315dec32`).
  - `/heartbeat` retires into `/loop … --later --forever` (`7881386177`). Several slash
    commands fold into parent commands (`00c6b7bbf2`, `1111ee1acf`); the old names still work
    for now.
- **Watch out for `hermes setup`.** Its "keep Hermes running in the background" question now
  defaults to **Yes** (`34141e9f1e`). It would install upstream's own LaunchAgent next to
  `ai.hermes.start`, so answer No, or run `hermes gateway install --decline` once.

---

## New Features

### Telegram
- **`extra.dm_threads: shared`** (`dcfda4921e`). With BotFather Threaded Mode on, a DM used to
  split into one session per thread, and a re-sent question started parallel turns. `shared`
  keeps one session per DM. The default is still `per_thread`.
- **Video notes** (round videos) are accepted as input (`016bc1df65`). A comment plus the
  voice/video/file sent right after it is one turn (`f670c8b4a8`). A live-location share is one
  turn, not one per GPS refresh (`ed9d0aa7b0`).
- **Multi-select clarify cards** let you toggle options and press Send (`3958eba7ba`).
- Long replies are capped at 8 split messages, with a localized notice for what was dropped
  (`c0947beeda`, `ff8cbd6e02`). Opt-in `extra.anchor_multipart_replies` threads split parts
  (`ed3ffe8095`).
- Opt-in `extra.tls_classic_key_exchange: true` for networks that reset the TLS handshake
  (`e18e341b46`). `typing_indicator: false` now stops every chat action (`62adc7bfc2`).

### Gateway
- **`/mute [30m|2h|1d]`** silences a chat at the harness level until `/unmute`, with no turns
  and no tokens spent. Slash commands still get through (`dd154c1428`, `2c2e13befd`).
- **Idle chats compact in the background** on every route, including non-cached ones like
  DeepSeek. Your first message after a long idle no longer waits for the summary
  (`170d9637ea`, `100dd2b3ff`).
- `/loop --forever` / `--later`. Interval loops queue behind a running reply instead of waiting
  for idle (`7881386177`).
- A safety-refused turn is dropped from history so a chat can't lock into a refusal loop
  (`52eef32905`). A chat pinned to a removed provider asks for another model instead of a new
  API key (`aeb6b1e289`).
- Gateway status reports now carry version, memory and disk (`dfd4cd3c7c`). `/restart` cleans
  up its notice on failure (`fb6d160edc`).

### Voice (Groq STT, Edge TTS)
- **Global auto-TTS scope** (`a64fece4c2`, `063249e95a`). `voice.auto_tts: true` plus
  `voice.auto_tts_mode: voice_only` sets voice replies to voice messages for every chat, as an
  alternative to sending `/voice on` per chat. `hermes config check` validates the mode.
- Setup offers voice selection for Edge TTS (`baab53c9df`). TTS synthesis and warm-up run in
  the turn's own profile (`1c348cb4b7`, `e3c6b6a960`).
- STT language precedence is documented: a blank `stt.<provider>.language` inherits
  `stt.language` and does not mean auto-detect (`c10474fbb6`, `1952b3d1bb`). Set
  `stt.language: ""` for auto-detect on Chinese voice notes.

### Memory
- A cron run that ends `[SILENT]` hands nothing to memory providers (`8a8aaeac86`). Providers
  get the previous user message and a notice callback on every platform (`7d96784e6d`,
  `c0eb5082bf`).
- Compaction archives the tool results it drops and keeps uncertain claims labelled
  UNVERIFIED (`ae77ded2f9`, `73bfb9ce7e`).

### Skills
- **`hermes curator lock <skill>`** stops the background review and curator from rewriting a
  skill, while your own edits still go through (`b694c7d907`, `91c51e04f4`). This suits the fork
  skills `asc`, `customer-care`, `x-manage` and `upstream-sync`, which are all still in the tree.
- `skills.index_desc_limit` sets the length of skill descriptions in the index
  (`1bcad483e1`). One-shot runs keep `skill_manage` (`d7094033f6`).

### Cron
- `hermes cron cancel` stops a job's live run (`8c228c5b89`). Each job can choose a missed-run
  policy (`ee394bd921`) and a `grace_minutes` override (`b81e71addd`).
- Per-job `wrap_response: false` skips the header/footer (`b1ae37dae4`). Jobs see their actual
  run time in the prompt (`3166c4a4b1`). An offset-less one-shot time is read in the job's
  timezone (`480722fe98`).
- Failed deliveries stay visible and notify the failure target or another home channel
  (`f207de8634`, `c684a9730e`, `62157bffb8`).

### Config
- Round-trip writes no longer corrupt a commented `config.yaml` (`bfdd5b7a99`, `696cf79eff`).
  `/reload` keeps the credentials the process was launched with (`73e9777cbf`).
- The install template stopped overriding shipped defaults (`max_turns: 500`,
  `display.streaming`) (`0b9492cfda`).

---

## Security Fixes

| Commit | Fix |
|--------|-----|
| `817088ebc3` | Remote repo writes (push to main, `gh pr merge`, releases, `gh api` writes) refused in unattended turns |
| `2b3c55a977`, `6f901d2352` | Hardline command floor runs even when `force=True`; unreadable commands refused |
| `b2a9525fe5`, `39e1adc81e` | Hardline commands wrapped in `prlimit`, `flock`, `unbuffer`, `screen`, `tmux`, `eval` or `env -S` are blocked |
| `f183a716ad`, `61ca6e161f` | Approval scanner reads quoted words, substitutions and heredocs the way the shell does |
| `3f5612cde6`, `468f14ac9e` | Approval prompts show hidden characters; silently auto-approved dangerous commands are explained |
| `59c0e9fc97` | Label-prefixed secret field dumps redacted |
| `ec460b1e5a` | Opt-in `security.redact_phone_numbers` |
| `97dba001f5` | Telegram display names neutralized in group attribution (prompt-injection) |
| `f47f8228b5` | sudo stdin guard reads `SUDO_PASSWORD` from the bound profile |
| `1a0fdab2e1`, `7d54092e78`, `3b2610d01e` | Dependency CVEs: oauthlib 4.0.1, tornado 6.6.1, opentelemetry 1.45.2 |

---

## Bug Fixes — Daily Use

| Commit | Fix |
|--------|-----|
| `a34974768b` | Telegram settles fetched updates before an idle restart (no lost messages) |
| `ebf8d65d5d`, `4a8e116ccb` | Telegram flood-wait window survives a restart; restart notices aren't replayed |
| `333080de1f`, `61be353a40` | A capped streamed final is delivered once, not twice |
| `ffab2797d0`, `cd582ed706` | Every sent message is indexed, so quote-replies keep their text |
| `c61ac88a9b`, `c486802f10` | Bare URLs and emphasis around them render correctly |
| `aa0400f06d` | Drafts stream on the first run after the on-demand PTB install |
| `b8241e3453`, `e8f1dfdb5a` | A custom Telegram `base_url` is parsed correctly |
| `ce4de3cdc2`, `af9fd6723b` | TTS command provider and per-profile TTS leases fixed |
| `07846ca542` | A cron run started from a chat keeps that chat's approvals and directory |
| `99862c9fab` | A typed `openai` provider still owns `api.openai.com` |

---

## Config Changes to Review

Run `hermes config get <key>` to see the effective value. New or changed defaults relevant here:

| Key | Default | Notes |
|-----|---------|-------|
| `model.provider` / `model.default` | `deepseek` / `deepseek-flash` | Your change (was `custom` / `glm-5.2`) |
| `agent.clarify_timeout` | `90` | Was 3600 s |
| `prompt_caching.cache_ttl` | `auto` | 1h for human chats, 5m for cron/subagents |
| `delegation.max_iterations` | unset (unlimited) | Was 250 |
| `approvals.unattended_mode` | `deny` | Cron/`-q`/wake turns; also refuses main-branch pushes |
| `voice.auto_tts` / `voice.auto_tts_mode` | `false` / `all` | Global alternative to `/voice on` |
| `platforms.telegram.extra.dm_threads` | `per_thread` | `shared` = one session per DM |
| `platforms.telegram.extra.tls_classic_key_exchange` | `false` | For TLS handshake resets |
| `platforms.telegram.extra.anchor_multipart_replies` | `false` | Thread split replies |
| `loops.max_ticks` | `100` | `/loop --forever` ignores it |
| `skills.index_desc_limit` | — | Skill index description length |
| `security.redact_phone_numbers` | `false` | Opt-in |

Removed: `prompt_caching.cache_warming`, `sessions.cjk_fts`, `HERMES_CJK_FTS`,
`HERMES_FTS5_CJK_SO`, `RETAINDB_*` / `BRV_API_KEY`.
