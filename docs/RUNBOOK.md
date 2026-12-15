# RUNBOOK — operating the pipeline by hand

For the human at the keyboard. What runs when, how to trigger it yourself, how
to know it worked, and what to do when it didn't. (`CLAUDE.md` is the agent's
reference; this is yours. If they disagree, one of them is a bug — say so.)

Everything below assumes:

```bash
cd ~/Work/Personal/stock-analysis
source .venv/bin/activate        # always — bare `python` is never right here
```

## What runs on its own

| when (CST, weekdays) | job | what |
|---|---|---|
| 11:35 | `com.bz.stock-pipeline` | noon run (intraday, unsettled data) |
| 15:05 | `com.bz.stock-pipeline` | afternoon run (post-close, settled) |
| 11:55 / 15:25 | `com.bz.stock-doctor` | audits the run 20 min after each slot |

On exchange holidays (e.g. National Day week) the pipeline job still fires but
exits immediately — `⏸ … is not a trading day` in `pipeline.log`, no run dir.
The doctor then re-audits the last real run, which is harmless. Force a run
anyway with `--run --allow-non-trading-day`.

Both are launchd jobs (`ops/launchd/*.plist`), logging to
`data/launchd/pipeline.log` and `doctor.log`. **The laptop must be awake and
preferably on power** — lid closed on battery means the job is deferred until
wake, and a deferred pipeline + doctor fire *simultaneously*, which produces a
run with no audit (observed 2026-08-26).

```bash
launchctl list | grep com.bz.stock     # are the jobs loaded?
tail -f data/launchd/pipeline.log      # watch a scheduled run live
```

## Triggering a run yourself

```bash
python3 scripts/run_daily.py --run                    # the full pipeline, ~5 min
python3 scripts/run_daily.py --run --no-commit        # ... without the git commit
python3 scripts/run_daily.py --run --slot noon        # force a slot
python3 scripts/run_daily.py --run --reuse-phase1     # re-run a failed slot from its saved
                                                      # phase1.json: no fetch, LLM onward (~10 min less)
python3 scripts/run_daily.py --phase1                 # data collection only, no LLM
python3 scripts/run_daily.py --list-runs              # history with status
```

A manual `--run` is *identical* to the scheduled one — same phases, same gates,
same commit. Re-running a slot is safe by design: decisions recompute on
current data, HOLDs are idempotent, and the gates fail closed, so a broken run
leaves the portfolio untouched.

When the run failed **after** collection (Gate 2: the LLM answer was invalid),
add `--reuse-phase1`. It skips the health check, the price-DB preflight and
phase 1, loads `runs/<date>/<slot>/phase1.json`, and runs Gate 1 → LLM →
apply → commit. It refuses (exit 1, nothing written) when the file is for
another date/slot, or when the book changed since `input/positions_snapshot.json`.
Prices are as of the original collection — it prints their age. For the
afternoon slot that is the settled close; for noon, a reuse hours later
analyses stale intraday prices, so collect again instead.

### The three things to know first

1. **The slot comes from the clock.** Before 13:00 → `noon`; after → `afternoon`
   (`run_paths.resolve_slot`). A manual run at 13:30 writes
   `runs/<date>/afternoon/` — and the 15:05 scheduled job will then **overwrite
   that slot**. If you just want to watch it work, run after ~15:10, or let the
   schedule do it.

2. **There is no sandbox.** `--run` and even `--phase1` refresh
   `tracking/book/positions.json` with live marks — that's the real book. `tracking/`
   is git-committed on every successful run, so any state is recoverable, but
   don't run "just to see" while a scheduled run is minutes away.

3. **Market hours matter.** During the session (9:30–11:30, 13:00–15:00) prices
   are intraday marks and the settled-bar snapshot refuses to write — this is
   correct behaviour, not an error. Post-close runs are the authoritative ones.

## How to know it worked

In order of authority:

```bash
python3 scripts/run_daily.py --list-runs               # status column
cat runs/<date>/<slot>/manifest.json                   # phases, gates, timing
cat runs/<date>/<slot>/audit-result.md                 # the doctor's verdict
python3 scripts/doctor.py                              # re-audit latest now
open site/index.html                                   # equity curve + banner
```

A good run: manifest `status: success, exit_code: 0`, all three gates
`passed: true`, audit `✅ 无发现`. The human-readable output is
`runs/<date>/<slot>/output/report.md`; decisions land in
`output/daily_summary.json`; the book is `tracking/book/positions.json`.

**Trust the audit over the exit code.** A run can exit 0 while an artifact is
quietly wrong — that's the whole reason the doctor exists. Standing problems
accumulate in `audit/OPEN.md`.

Known cosmetic lie (open bug): the noon audit may say a skipped check is
because "run predates the writer" — actually the snapshot just declines while
the session is open.

## Deep research report on one stock

Long-form 看多/看空/中性 article for a single name — CheeseForTune
financials + local RPS/MA/klines + margin flow, written by the LLM with web
search, then every number claim adversarially verified by a second model.

```bash
python3 scripts/research/deep_report.py 002293                # ~10–15 min
python3 scripts/research/deep_report.py 002293 --human        # progress to stderr
python3 scripts/research/deep_report.py 002293 --focus "中报后还能追吗"
python3 scripts/research/deep_report.py 002293 --no-verify    # faster, numbers UNVERIFIED
python3 scripts/research/deep_report.py 002293 --no-bear      # skip the bear-research pass
```

Output lands in `reports/<code>-<name>/` as `<code>-<date>-deep.md` plus a
`-deep-verify.json` audit trail and a `-deep-bear.md` bear brief; falsifiable
predictions from the article are appended to the prediction log automatically. Writer defaults to Opus 5.5 (`ANTHROPIC_MODEL` + `BZ_CLAUDE_API_KEY` in `.env`, hitting `https://api.anthropic.com` through `ANTHROPIC_PROXY` — if Claude calls fail to connect, check MonoProxy with `curl -x http://127.0.0.1:8118 -o /dev/null -w '%{http_code}' https://api.anthropic.com`, which should print 404),
verifier to DeepSeek (`--provider` / `--verify-provider` to override; env
`DEEP_REPORT_PROVIDER` / `DEEP_REPORT_VERIFY_PROVIDER` set defaults).

Before drafting, an independent bear-research pass (`agents/DEEP_BEAR.md`,
web tools only) runs one more tool loop on the writer model and hands its
brief to the writer as a separate prompt block — never as DATA. The brief is
saved as `-deep-bear.md`, so a missed risk can be told apart: not found by the
bear pass, or found and ignored by the writer. A failed or thin pass is loud
(`bear pass FAILED` / `drafted WITHOUT bear research`) but never kills the
report. Added 2026-10-03 after 600150's report missed a dated port-fee expiry.

Every pass that re-emits the whole report (the draft, each verify revision,
the cleanup) is checked for completeness. A reply cut off at the model's
output limit, shrunk below 40%, or missing a `##`/`###` section the draft had
is rejected: the draft is re-asked (then refused — the old report stays), a
revision is retried once, then the prior text is kept. If the published text
still lacks a draft section it opens with **⚠️ 报告不完整** and
`-deep-verify.json` lists it under `final.lost_sections`; rejected rewrites
are under `rejected_rewrites`. Added 2026-10-13 after a 688018 revision was
cut off mid-sentence, lost §3/§4, and was published with a clean footer.

Read it knowing two things. The 〖内部数据〗 markers mean *verified against our
own DB* — the verifier confirms we reported what we stored, not that what we
stored is right (a unit-corrupted MA10 sailed through verification on
2026-08-25). And it costs real tokens: two models, web search, up to two
verify rounds — a tool for one name you're seriously weighing, not a batch
screener.

## When something is broken

```bash
python3 scripts/doctor.py --open               # what is broken right now, folded
python3 scripts/doctor.py --date D --slot S    # audit one run
python3 scripts/doctor.py --since 2026-08-01   # sweep a range
```

Price data problems (the usual suspect — check `db_health` warnings in the
report banner first):

```bash
python3 scripts/pricedb.py status              # DB stats at a glance
python3 scripts/pricedb.py update              # incremental catch-up (also
                                               #   reconciles adjustment factors)
python3 scripts/pricedb.py stocks              # refresh the stock list (new
                                               #   listings); `update` then
                                               #   backfills their history
python3 scripts/pricedb.py factors verify      # exit 1 = factor table broken
python3 scripts/pricedb.py factors heal        # repair a factor gap, then:
python3 scripts/pricedb.py rps                 #   recompute RPS (heal invalidates it)
python3 scripts/pricedb.py repair --beg D --end D   # refill a partial day
```

Portfolio state:

```bash
python3 scripts/run_rules.py --human           # mechanical risk checks, read-only
python3 scripts/run_daily.py --reset-to DATE   # roll the book back to end of DATE
                                               #   (destructive — the audit trail
                                               #   keeps the old commits, but ask
                                               #   yourself twice)
```

What `--reset-to DATE [--slot noon]` touches (since 2026-10-12): the book
(`tracking/book/`) only. It writes the snapshot's active positions to
`book/active/`, `book/positions.json` and `book/config.json`; deletes active
files not in the snapshot; deletes closed trades that had not closed yet at
the snapshot (exit after DATE, or sold by a later slot the same day). Closed
trades from before are kept byte-for-byte. `ledgers/hypotheses.json` and
`LEARNINGS.md` come back from the run's `output/` copies when they exist.
Last, it deletes `runs/` dates after DATE — after the book writes, so a
failed write leaves those runs to retry from. The rest of `ledgers/` and
`calendar/` (events, inbox, predictions, rotation ledger) is NOT rolled
back — the "NOT rolled back" line of the plan names those files. It prints
the whole plan before it changes anything; a missing, malformed or
contradictory snapshot, or a non-position file in `book/active/`, exits 1
with "Reset aborted, nothing changed". Snapshots written before the
2026-10-12 layout move restore the same way (the format did not change).
Note: `--slot noon` does not delete that date's afternoon run dir.

Failure patterns seen in production, fastest diagnosis first:

| symptom | first check | usual cause |
|---|---|---|
| run failed at Gate 1, "all sources down" | `nslookup hq.sinajs.cn` | DNS/network outage — data, not code. Re-run when it resolves. |
| "Pricedb is stale — refusing" | `pricedb.py status` | update couldn't fetch; run `update` by hand, then re-run |
| run dir exists, no manifest, no audit | `tail data/launchd/pipeline.log` | died before writing the manifest, or still running — check `pgrep -f run_daily` |
| run failed at Gate 2 (LLM answer invalid, e.g. missing `target`) | `manifest.json` gates | model output, not data — `--run --reuse-phase1` re-asks the LLM on the same data |
| push failed | — | transient; the commit is local and the next run pushes it |
| doctor: "股票列表未在当日刷新" | `pricedb.py stocks` | akshare listing endpoint down — run `stocks` then `update` by hand; 3 in a row = look at the code |
| doctor: "AI 事件分拣失败" | `event_inbox.py triage` | the event-triage LLM call failed or gave invalid judgements; items stay `[ ]` and retry each run. Check `.env` LLM_PROVIDER / BZ_CLAUDE_API_KEY / ANTHROPIC_PROXY (or OPENAI_*); 3 in a row = fix config or `agents/EVENT_TRIAGE.md` |
| report banner warns "adj factors lag prices" | `pricedb.py factors verify` | factor sync missed — `factors heal`, then `rps` |

## Choosing upcoming events (the event inbox)

`tracking/calendar/events.json` feeds the report's 未来事件窗口 and the prompt. You no
longer have to find events, or even pick them: every run fetches the
华尔街见闻 calendar (importance >= 4, next 45 days) into
**`tracking/calendar/event_inbox.md`**, and an LLM judges each NEW item once
(keep/skip, impact, direction, one-line reason — guidance in
`agents/EVENT_TRIAGE.md`). AI keeps go straight into events.json and show in
the report as 〔AI选入〕. **You do not have to open the inbox.**

AI-decided items stay in the inbox, marked 🤖 with an `ai:` line, until their
A-share impact date passes. To overrule one, just edit it — your version wins
on the next run (or `promote`):

- 🤖 `[x]` → `[-]` — removed from events.json
- 🤖 `[-]` → `[x]` — added to events.json
- change `impact` / `direction` / `date` / … on a 🤖 `[x]` — the entry is updated
- 🤖 → `[ ]` — removed; the item becomes yours to decide (the AI will not judge it again)

Leave the 🤖 alone or delete it — it changes nothing; the ledger records what
the AI decided. Items you decide leave the inbox. For items the AI has not
judged (its call failed) the old checklist applies:

- `[x]` keep — the next run (or `promote` below) adds it to events.json
- `[-]` skip — recorded in `tracking/calendar/event_inbox_ledger.json`, never shown again
- `[ ]` undecided — stays; the doctor reminds you once its A-share impact date
  is within 7 days (with AI triage on, this only happens when the AI failed)

You may edit the name (after `—` in the heading), `impact`, `direction`
(risk / two_sided / supportive), `date`, `tz` (US = hits the next A-share
session / CN = same day), `kind` and `note`. Leave `ai:`, `src:` and `id:` alone.
A mark you set BEFORE the AI sees an item always wins.

```bash
python3 scripts/event_inbox.py status    # what is waiting, what is due soon, AI stats
python3 scripts/event_inbox.py promote   # apply your marks/overrides now
python3 scripts/event_inbox.py triage    # let the AI judge new items now (one LLM call)
python3 scripts/event_inbox.py refresh   # re-fetch by hand
```

Each run prints `[event-inbox] new N, pending N, promoted N, … fetch errors N,
ai kept K/skipped S/errors E, overrides O`. "empty days" are dates
wallstreetcn lists nothing for yet — normal 3+ weeks out. `AI TRIAGE FAILED:
…` means the LLM call failed (key, relay, timeout): the items stay `[ ]` and are
sent again next run; the doctor raises it as an env finding. If an `[x]` item
has a bad value (e.g. `direction: bearish`) it is NOT promoted, stays in the
inbox, and the line says `INVALID`.

## Where everything lives

```
runs/<date>/<slot>/input/     phase-1 JSON artifacts (what the model saw)
runs/<date>/<slot>/output/    report.md, candidates.md, daily_summary.json
runs/<date>/<slot>/manifest.json, audit-result.md
tracking/book/                the live book: active/, closed/, positions.json, config.json
tracking/ledgers/             hypotheses.json, predictions.jsonl, rotation_ledger.json
tracking/calendar/            events.json, event_inbox.md (tick here), event_inbox_ledger.json
audit/OPEN.md                 standing problems, folded by cause
data/pricedb/                 SQLite price DB (git-ignored, rebuildable)
data/launchd/*.log            scheduler logs
site/index.html               derived dashboard — regenerate, never commit
agents/*.md                   the strategy itself (ANALYST.md is the one to read)
```

One structural rule worth knowing when reading `runs/`: **never sort by slot
name** — `"afternoon" < "noon"` alphabetically. Sort by `run_started_at` from
each manifest.
