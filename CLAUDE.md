# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

An automated daily A-share (Chinese stock) momentum-analysis pipeline. Pure-Python data collection feeds an LLM that makes buy/hold/sell decisions, which are then applied to a simulated portfolio and committed to git. It runs **twice per trading day** (~11:35 "noon" intraday and ~15:05 "afternoon" post-close).

The trading philosophy lives in `agents/ANALYST.md` (momentum-first: buy strength via RPS, follow hot sectors, cut losers fast). Read it before touching screening thresholds or decision logic — the magic numbers in the code (RPS 75-95%, `dist_ma5>6%`, breadth 1.5:1, `f10>=30` panic gate) are all specified there and must stay in sync.

**`FUTURE.md`** (repo root) holds deferred checks with due dates — reviewed by the weekly audit's Step 0. When the user says "check this later", the entry goes there WITH a due date, not into memory.

## Evaluation epoch: 2026-07-23

**Judge the system only on picks and trades from 2026-07-23 onward** (owner
decision 2026-10-01; constant `EVALUATION_EPOCH` in `scripts/evaluation_epoch.py`
— import it, never retype the date). Before that, picks came from an earlier,
retired system; the complete self-evolving agent starts here. The git record
agrees: RPS gate + Rule 2b rewritten 2026-07-22, adjustment factors first
existed 2026-07-24 (RPS before ran on unadjusted prices).

- **In scope** (filter `entryDate`/run date `>= EVALUATION_EPOCH`): win rates,
  P&L stats, drift/edge research (`research/entry_drift.py` defaults to it),
  base rates, weekly-audit totals, any claim of "the strategy works / doesn't".
  Pre-epoch trades may be cited as history, never pooled into a statistic.
- **Out of scope — keep full history:** price DB and RPS/MA250 windows (they
  need 250 sessions back), the portfolio book in `tracking/book/` (never delete or
  rewrite pre-epoch trades — equity continuity), the site's equity curve, the
  doctor's audit trail and `ARTIFACT_EPOCHS`.
- `LEARNINGS.md` still carries pre-epoch lessons; weigh them as lessons from
  the old system, not evidence about this one.

## Environment & setup

- Python venv at `.venv` — **activate it first**, then use `python3` (never bare `python`): `source .venv/bin/activate`
- Deps: `pip install -r requirements.txt` (akshare, anthropic, openai, pycryptodome, httpx, requests — baostock/tushare removed 2026-09-01, imported by nothing; install by hand for forensics)
- Secrets in `.env` (git-ignored): `LIXINGER_TOKEN` (trial — see `docs/LIXINGER_EVAL/FINDINGS.md`; nothing in the pipeline uses it yet), `TUSHARE_TOKEN`, `TAVILY_API_KEY` (web search; free plan, 1000/month, resets on the 1st), `EXA_API_KEY` (web_search fallback when Tavily fails; free $10/month), `BZ_CLAUDE_API_KEY` (direct Anthropic API `https://api.anthropic.com` for all `anthropic` callers; overrides `~/.claude/settings.json` relay), `ANTHROPIC_MODEL`, and OpenAI-compatible `OPENAI_*` / `LLM_PROVIDER`. `llm_client.py` loads `.env` before `~/.claude/settings.json`. `ANTHROPIC_PROXY` (MonoProxy, `127.0.0.1:8118`) carries **only** Anthropic traffic; the client checks the proxy reaches the endpoint, else goes direct with a warning. The `IFIND_*` lines are **commented out** since 2026-09-29 — the seat lapsed and will not be renewed (see Data sources).
- **External dependency:** IV sentiment (`fetch_iv_sentiment.py`) requires the separate *options-learn* backend on `http://localhost:8000`. If it's down, `iv_sentiment.json` comes back empty (`signal: "无数据"`) and the report says "IV data unavailable" — this is a missing dependency, not a pipeline bug. It degrades gracefully (sizing falls back to "unknown").

## Common commands

**Human-operator version of this section**: `docs/RUNBOOK.md` — manual
triggering, slot semantics, verification order, failure patterns. When
commands change here, update the runbook in the same commit; a runbook that
drifts from reality is worse than none.

```bash
# Full daily pipeline: collect → LLM → apply decisions → validate → git commit
python3 scripts/run_daily.py --run
python3 scripts/run_daily.py --run --llm-provider anthropic   # or openai / hybrid
python3 scripts/run_daily.py --run --no-commit                # skip the git commit
python3 scripts/run_daily.py --slot noon --run                # force slot (default: auto from clock)
python3 scripts/run_daily.py --run --reuse-phase1             # re-run a failed slot from its saved phase1.json
                                                               # (no fetch; refuses if date/slot/book differ)
python3 scripts/run_daily.py --run --allow-non-trading-day     # --run exits 0 with no run dir on
                                                               # holidays/weekends (akshare calendar;
                                                               # weekday fallback if it is down)

# Partial phases (useful for debugging)
python3 scripts/run_daily.py --phase1          # data collection only
python3 scripts/run_daily.py --apply FILE      # apply an LLM response file (Phase 3+4)
python3 scripts/run_daily.py --validate [DATE] # validation only
python3 scripts/run_daily.py --list-runs       # list all runs with status
python3 scripts/run_daily.py --reset-to DATE   # roll portfolio state back to end of DATE

# Local price database (SQLite at data/pricedb/ashare_prices.db, git-ignored)
python3 scripts/pricedb.py init      # first-time: fetch stock list + all history
python3 scripts/pricedb.py update    # incremental daily update (run before analysis)
python3 scripts/pricedb.py stocks    # refresh the stock list (new listings) via
                                     # akshare. Its own preflight step, every slot,
                                     # ahead of `snapshot`; `update` backfills any
                                     # listed code with no rows. Until 2026-09-29 it
                                     # ran only inside update's akshare fallback, so
                                     # the list froze at 08-24 — doctor
                                     # check_stock_list_fresh now catches that.
python3 scripts/pricedb.py rps [DATE]# recompute MA-based RPS for all stocks
python3 scripts/pricedb.py status    # DB stats
python3 scripts/pricedb.py snapshot [--date ISO --dry-run --force]
                                     # today's settled bar from a REAL-TIME feed:
                                     # sina hq.sinajs.cn (~30s, batched ~100
                                     # codes/req; BJ as bj920xxx). iFinD
                                     # real_time first when configured. The
                                     # daily-kline archive is batch-built and can
                                     # lag 6h, so this is the close-slot fast path.
                                     # Refuses while the session is open; rejects
                                     # lines stamped before 15:00 (pre-auction).
                                     # Wired into run_daily preflight ahead of
                                     # `update`. NOT a replacement for klines:
                                     # history/backfill/factors still need them.
python3 scripts/pricedb.py repair [--beg ISO --end ISO --dry-run]
                                     # fill partial days via sina per-code klines
                                     # (INSERT OR IGNORE; ends with factor heal)
python3 scripts/pricedb.py factors verify   # factor coverage/lag audit (exit 1 = broken)
python3 scripts/pricedb.py factors heal     # repair a multi-session factor gap
                                     # (ex-div calendar + per-code re-derivation)
python3 scripts/pricedb.py factors rebuild [--code CSV] [--dry-run]
                                     # rebuild whole series from iFinD
                                     # ths_af_stock — DORMANT (needs the lapsed
                                     # iFinD seat). DESTRUCTIVE: DELETEs each
                                     # rebuilt code's rows first. Rebuilds a
                                     # code entirely or not at all — iFinD
                                     # anchors its factor base at listing while
                                     # ours anchors at each code's first stored
                                     # date, so a partial splice would fabricate
                                     # a return on the splice date.
python3 scripts/pricedb.py backfill-amount [--beg ISO --end ISO --dry-run]
                                     # fill NULL `amount` from iFinD — DORMANT
                                     # (needs the lapsed iFinD seat). Writes
                                     # ONLY that column (OHLCV untouched, so
                                     # first-writer-wins holds) and refuses any
                                     # row whose stored close disagrees with
                                     # iFinD's. Needed because the sina kline
                                     # fallback doesn't publish turnover, and
                                     # INSERT OR IGNORE means re-running
                                     # `update` can never repair those rows.

# Rules engine (mechanical sell/risk checks over current positions)
python3 scripts/run_rules.py --human

# Post-run audit — detection only, NEVER writes tracking/
python3 scripts/doctor.py --open        # what is broken right now, folded by
                                        # problem; also writes audit/OPEN.md.
                                        # exit 1 = something needs a code change
python3 scripts/doctor.py               # audit the most recent run, print + write
python3 scripts/doctor.py --date 2026-08-20 --slot noon
python3 scripts/doctor.py --since 2026-08-01   # sweep/recompute a range

# Event inbox — 华尔街见闻 calendar candidates for tracking/calendar/events.json
python3 scripts/event_inbox.py refresh   # fetch 45 days (imp>=4), append NEW items to
                                         # tracking/calendar/event_inbox.md; owner marks are kept
python3 scripts/event_inbox.py promote   # [x] → events.json (+inbox_id); [x]/[-] →
                                         # calendar/event_inbox_ledger.json (never return).
                                         # An owner edit of a 🤖 (AI) item overrides it
python3 scripts/event_inbox.py triage    # ONE LLM call (LLM_PROVIDER's model, no tools,
                                         # spec agents/EVENT_TRIAGE.md) judges NEW [ ]
                                         # items: keep → events.json at once (decided_by
                                         # ai). 🤖 items stay until their impact date
python3 scripts/event_inbox.py status    # pending / due within 7 days / invalid [x] /
                                         # AI kept/skipped/high + owner override rate
                                         # run_daily phase 1 runs promote→refresh→triage
                                         # every slot ([event-inbox] line); rules in
                                         # docs/EVENT_INBOX/DECISIONS.md (AI: D12–D17)

# IV sentiment (needs options-learn backend on :8000)
python3 scripts/fetch_iv_sentiment.py --human

# Static portfolio site (open site/index.html via file://)
python3 scripts/build_site.py
```

**`site/index.html` is a derived artifact and is git-ignored.** It is a pure
function of `tracking/book/`, `runs/`, and `data/index_cache/`, rebuilt (~0.5s) after
every manifest write — including on failed runs, so the page always matches what
actually landed on disk and carries a red banner naming the failure. Never commit
it; regenerate instead. Sort runs by `run_started_at`, never by slot name.

### Tests

`pytest` with a custom `integration` marker. Integration tests hit real external APIs and are **skipped by default**:

```bash
pytest                          # unit tests only (integration skipped)
pytest --run-integration        # include tests that hit real APIs
pytest tests/test_contracts.py  # a single file
pytest scripts/test_pipeline.py::test_name   # a single test
```

Note test files live in **two** places: `tests/` and `scripts/test_*.py` (both are collected). The integration gate lives in the **root** `conftest.py` (pytest only honours `pytest_addoption` there — the previous two-conftest split silently disabled `--run-integration` from 2026-05 to 2026-09); the sub-conftests own `sys.path` setup only. The suite is expected **fully green** — any failure is new.

## How `scripts/` is laid out

```
scripts/            the pipeline and everything it imports
  pricedb/          the price-DB package: __init__ (CLI+core), providers (all
                    network fetchers), bars, storage, factors, health
  research/         offline analysis tools — nothing in the pipeline imports these
  oneoff/           migrations and dev utilities, kept for the record
  rules/            the mechanical risk engine (one check_*.py per rule)
```

`scripts/pricedb.py` is a 25-line shim kept only so `python3 scripts/pricedb.py`
keeps working when *executed by path*; `import pricedb` always resolves to the
package (packages beat same-named modules). Tests that fake fetch internals
patch `pricedb.providers`, not `pricedb` — the module that owns a name is the
one to patch.

**The import namespace is flat.** Modules import each other by bare name
(`import pricedb`) regardless of subdirectory; `scripts/`, `scripts/research/`
and `scripts/oneoff/` are all on `sys.path` (added once in both `conftest.py`
files, and via `sys.path.insert(...parent.parent)` in each moved module). The
directories are for navigation, not namespacing — so a file can move between
them without touching a single import statement.

`research/` is defined by a property worth preserving: **nothing in the pipeline
imports it.** That is what makes those files free to move, refactor, or delete
without risking the daily run. If a pipeline module ever needs something from
`research/`, move the shared piece up to `scripts/` rather than importing
downward.

Only **four** files are executed by path — `run_daily.py` and `doctor.py`
(launchd), `pricedb.py` and `run_rules.py` (subprocess from `run_daily`). Those
four must keep stable paths; everything else is imported or run by hand.

## Pipeline architecture (the big picture)

`scripts/run_daily.py` is the orchestrator. Four phases, gated by data contracts:

1. **Phase 1 — DATA COLLECTION** (pure Python, no LLM). `data_collector.py` assembles the candidate universe and writes each artifact as a separate JSON into the run's `input/` dir:
   - Strategy pool from **CheeseForTune** (芝士财富) via `cheesefortune_client.py` (reverse-engineered API, JWT + AES-signed requests) — `intersect.json`, `crawl.json`.
   - RPS screening from the local price DB via `rps_calculator.py`. **The live gate** is `_build_strategy_intersection` in `run_daily.py`: the crawl is intersected with the local RPS universe and a stock survives only if `rps60`, `rps120` and `rps250` are **all `> INTERSECT_MIN_RPS` (85.0, strict)**. There is **no MA-alignment check and no RPS ceiling** on this path — so most of what survives sits above the RPS 75–95 band `ANALYST.md` Rule 2 permits (26 of 45 on 2026-08-27). The pool table in the prompt flags those `OVER-EXTENDED`; skipping them is left to the model.
     - `data_collector.fetch_strategy_pool_local()` screens differently — `rps>=80` **plus** MA alignment `MA20 > MA120 > MA250` — and is the **outage fallback only**, used when the crawl returns an empty pool (`fetch_strategy_pool_with_fallback`). Do not treat it as a second opinion: it admits a different set, and `input/strategy_pool_debug.json` records which path produced the pool.
     - MA *distance* (`dist_ma5/10/20`) filters nothing in Python. It is enforced by the LLM via `ANALYST.md` Rule 2b, and rendered in `candidates.md` as `❌` (extended far **above** — chasing, Rule 2b), `🔻 BELOW` (far below — broken trend, split out of `❌` on 2026-08-28), `⏳ >95`, or `✅ PASS`. Those labels are **display only**; see `docs/audits/CANDIDATE_ALPHA.md`.
   - Sector ranking (`sector_rank.json`, `scripts/sector_rank.py`): every 申万二级 sector by equal-weighted 5-day return from the local price DB, with each held/candidate code's `rank5`, `band` (hot/cold = top/bottom 30%) and `cold_days` — what ANALYST.md Rule 1 and the cold-sector exit read. Membership cached in `data/sw_l2_members.json` (sector list from legulegu, members via akshare; refreshed monthly, ~6 min inside phase 1; doctor `check_sector_rank` reports a failed refresh). `market.json`'s top5/bottom5 is a different feed, 1-day only.
   - Broad-ETF share counts (`etf_shares.json`, `scripts/etf_shares.py`): end-of-day shares of the 14 broad ETFs 中央汇金 held 40%+ of at 2025-12-31, with 1- and 5-session change, direct from SSE/SZSE (~2s). A 国家队 proxy — **`report.md` only, not in the prompt**; no rule reads it. Shows the previous session (counts publish after the close). The holder percentages are a constant: the 2026 中期报告 stopped listing 前十名持有人.
   - Market breadth/sectors (`market.json`), position prices (`prices.json` — **empty `{}` when the portfolio holds nothing**, which is normal), IV sentiment (`iv_sentiment.json`).
2. **Phase 2 — ANALYSIS** (LLM). `llm_client.py` sends the assembled prompt (system prompt = `agents/ANALYST.md` + `LEARNINGS.md`) to the model with a tool-use loop (`web_search` via Tavily → Exa on any Tavily failure, marked in the result and logged as `fallback` in `llm_meta.json`; `finance_news` = free keyword search of 东方财富's news archive via akshare `stock_news_em` — search by stock NAME; `web_fetch`). Failed searches are logged per call and the doctor's `check_web_search_failed` flags a run where half or more failed. `web_fetch` tries `requests` first and **escalates thin/failed results (<600 chars) to a crawl4ai headless browser** (separate venv at `CRAWL4AI_PYTHON`, budget 3/run, loud provenance prefix; browser missing/broken degrades to the thin text with a note — it can never fail the run). Anthropic loops only (deep_report writer, hybrid research pass) additionally get **`web_screenshot`** — render a JS page and return a PNG for chart-dense pages; it is deliberately absent from the openai loop's tool list because DeepSeek is text-only. Provider modes: `anthropic` (Claude only), `openai` (GPT only), `hybrid` (Claude research pass → GPT final decision). Returns structured buy/hold/sell decisions.
3. **Phase 3 — EXECUTION** (pure Python). `position_manager.py` applies decisions to the simulated portfolio in `tracking/book/`.
4. **Phase 4 — VALIDATION + COMMIT**. `validator.py` checks all output artifacts exist and are consistent; `contracts.py` defines the per-phase input/output contracts and fails loudly on violations. On success, results are git-committed (unless `--no-commit`).

### Run directory layout (read `scripts/run_paths.py` before touching run I/O)

```
runs/<YYYY-MM-DD>/<slot>/input/     # phase-1 JSON artifacts (source data)
runs/<YYYY-MM-DD>/<slot>/output/    # report.md, candidates.md, decisions
```

- `slot` is `noon` (clock hour < 13) or `afternoon` (>= 13), auto-derived at start; override with `--slot`. The two daily runs write to separate slots so neither clobbers the other.
- **Legacy runs** (pre-slot) live at `runs/<date>/input|output` with no slot subdir and are treated as an implicit `afternoon`.
- **Gotcha:** `"afternoon" < "noon"` alphabetically — never sort runs by slot name. Sort by `run_started_at` from each run's `manifest.json`.
- Large regenerable per-run files (`phase1.json`, `prompt.md`, `response.json`) are git-ignored; `input/`, `output/`, and `log.json` are tracked.

## The audit layer (`scripts/doctor.py`, `audit/`)

Runs 20 min after each pipeline slot as **`com.bz.stock-doctor`** — a separate
launchd job on purpose: a pipeline that dies hard must not take down the report
saying so. Writes `runs/<date>/<slot>/audit-result.{md,json}` beside the
manifest it judges, plus the standing view at `audit/OPEN.md`.

Findings are one of two kinds, and the split is the whole design:

- **invariant** — internally contradictory in a way no market condition can
  produce (a `newPositions` entry the snapshot doesn't hold; a gate reporting
  failure under a `status: success`). First occurrence is already a defect.
- **env** — the outside world misbehaved. Weather until `PROMOTE_AFTER = 3`
  consecutive occurrences, then treated as a design gap. Recurrence is *derived*
  by re-reading prior `audit-result.json`, never stored in a ledger.

Two rules to keep intact when editing:

1. **It never writes `tracking/`.** Detection only (D12). A system that repairs
   its own trade records produces numbers nobody can audit.
2. **Checks stay independent of the writers they audit.** `newPositions` is
   written from the execution outcome (`_not_opened`) rather than from
   `positions.json` precisely so the doctor's snapshot comparison isn't a
   tautology. Don't "simplify" either side to share a source.

A check that can't run is reported as **skipped with its reason** — silently
passing on a missing artifact is the exact lie this layer exists to catch.
`audit/ACCEPTED.md` is the only human-authored input (doctor reads, never
writes); entries are per *instance id*, so accepting history doesn't mute a
fresh recurrence. Historical runs are judged against `ARTIFACT_EPOCHS`, not
today's contract.

## State & the self-improvement loop

- **`tracking/`** is the live state, split by kind since 2026-10-12 (`docs/TRACKING_LAYOUT/`). **`scripts/tracking_paths.py` is the one place that names these paths** — import from it, never build `PROJECT_ROOT / "tracking" / ...` by hand. Schema in `TRACKER_SCHEMA.md`.
  - `book/` — the portfolio: `active/{code}.json` (open positions, nothing else), `closed/` (exited), `positions.json` (regenerated aggregate), `config.json` (hard limits; was `portfolio_config.json`). `position_manager.py` is its only writer, `--reset-to` included.
  - `ledgers/` — `hypotheses.json`, `predictions.jsonl`, `rotation_ledger.json`.
  - `calendar/` — `events.json`, `event_inbox.md`, `event_inbox_ledger.json`.
  - Nothing reads `tracking/` at old git revisions; the doctor reads `runs/` only. The pre-move paths survive only in `scripts/oneoff/migrate_tracking_layout.py`. The root conftest guard hashes every file under `tracking/`.
- **`scripts/rules/`** — the mechanical risk engine. Each `check_*.py` is a standalone script that reads `positions.json` on **stdin** and emits violations on **stdout**; `run_rules.py` runs them all. Rules encode hard-won sell discipline (time-decay, overextended-entry, stop-proximity, breakout-failure, volume, IV filter). Each rule file's docstring carries its own track record and evolution notes tied to `LEARNINGS.md` entries — preserve that history when editing.
- **`LEARNINGS.md`** (large, ~250KB and growing) is the accumulated trading post-mortem, read into the LLM prompt every run and updated after. `agents/*.md` (ANALYST, EVOLVER, WEEKLY_AUDIT, DEEP_REPORT, DEEP_VERIFY) are the prompt specs for each role — ORCHESTRATOR/RESEARCHER/TRACKER/DAILY_AUDIT were deleted 2026-09-01 (owner decision: orphaned since the Python pipeline replaced the agent roles, and their instructions had drifted to actively wrong). Changes to strategy belong in these markdown specs, not hardcoded in Python.

## Data sources & fallbacks

Price history (`pricedb.py`) fetches through **AkShare → Sina** (doctrine reset 2026-09-29: the paid iFinD seat lapsed 2026-09-25 and the owner chose not to renew). iFinD is still first in `iter_providers`, but with the `IFIND_*` lines commented out in `.env`, `ifind_client.configured` is False and every iFinD path returns immediately — the code is **dormant, not deleted**, so re-enabling is uncommenting four lines. What was lost: exact adj factors (daily sync fell back to eastmoney clist f18 — 0.5% noise floor, misses small dividends, throttle-prone), iwencai screens, `factors rebuild`, `backfill-amount`. Lixinger (`docs/LIXINGER_EVAL/FINDINGS.md`) is the evaluated replacement for factors + BJ-complete bulk closes; not purchased. eastmoney direct/clist, baostock and tushare remain RETIRED for price bars — do not re-add them, their fetchers survive only as internal helpers for factor derivation and forensics.

Sina carries BJ 920x codes as `bj920xxx` (quotes and daily klines) — fixed 2026-09-29; before that every sina-sourced day silently lacked ~340 BJ bars. `_partial_price_dates` judges each exchange separately so a missing exchange is a partial day that `repair` targets.

When adding data fetching, follow the "try sources in order, degrade gracefully, never hard-fail the run" pattern, and make every degradation LOUD: `db_health` (staleness/partial/spot-audit) rides into the prompt, the report banner, and the phase-1 contract.

**iFinD specifics — dormant since 2026-09-29, kept for if the seat returns** (`scripts/ifind_client.py`; full API reference in `docs/IFIND_EVAL/IFIND_API_GUIDE.md`, evaluation in `FINDINGS.md`). Auth is `IFIND_REFRESH_TOKEN` → a ~7-day access token cached at `data/ifind_token.json` (git-ignored, 0600). The client imports nothing from this project on purpose, so `pricedb` and `data_collector` can both depend on it without a cycle. Three traps are load-bearing and all fail *silently*:

- `date_sequence` takes `indipara` (list of dicts), **not** `indicators`.
- `ths_the_sw_industry_stock` params are `[level, date]` — **level first**. Reversed, it returns `""` with `errorcode: 0`, not an error.
- **Volume units differ per endpoint**: `cmd_history_quotation` and `high_frequency` return 股 (÷100 to store 手); `real_time_quotation` returns 手 already. Getting this wrong is a silent 100× error.

Real-time position prices, market breadth, sector ranking and index quotes come from the Sina paths (`data_collector.py`; iFinD first only when configured). Sina index quotes use the full `hq_str_sh000001` format, whose field 30 is the quote's own date — the short `s_` format has none and stamped holidays with the prior close (fixed 2026-09-29). `input/ifind_candidates.json` (iwencai screens, display-only) now records `available: false` every run.
