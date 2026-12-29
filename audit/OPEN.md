<!-- 由 scripts/doctor.py --open 生成, 不要手改. -->
<!-- 要接受某条发现, 编辑同目录的 ACCEPTED.md. -->

```
未结审计发现  (按问题归并, 不按实例)
==============================================================

## 需要改代码 (2)

  ▸ manifest_present  [invariant]
      13 次 / 12 天   2026-02-02 … 2026-11-11   最长连续 3
      改这里: scripts/run_daily.py (write the manifest before preflight)
        · 2026-10-06 afternoon 该时段没有 manifest
        · 2026-10-09 noon      该时段没有 manifest
        · 2026-11-04 afternoon 该时段没有 manifest
        · 2026-11-11 noon      该时段没有 manifest
        · … 另有 9 次更早的

  ▸ source_unhealthy  [env]
      21 次 / 16 天   2026-04-09 … 2026-12-14   最长连续 10
        · 2026-09-02 noon      数据源 cheesefortune 状态 down
        · 2026-09-08 noon      数据源 sina 状态 down
        · 2026-09-08 noon      数据源 cheesefortune 状态 down
        · 2026-12-14 noon      数据源 sina 状态 down
        · … 另有 17 次更早的


## 需要人工操作 (7)

  ▸ db_health_warnings  [env]
      8 次 / 7 天   2026-08-12 … 2026-09-08   最长连续 2
      改这里: scripts/pricedb.py db_health
      执行:   python3 scripts/pricedb.py factors verify
        · 2026-08-25 noon      数据健康告警: adj factors lag prices (2026-08-21 < 2026-08-24) — run 'pricedb.py fac
        · 2026-08-27 afternoon 数据健康告警: adj factors lag prices (2026-08-26 < 2026-08-27) — run 'pricedb.py fac
        · 2026-08-28 afternoon 数据健康告警: adj factors lag prices (2026-08-27 < 2026-08-28) — run 'pricedb.py fac
        · 2026-09-08 noon      数据健康告警: screening data is 1 session(s) stale (latest 2026-09-07, expected 2026
        · … 另有 4 次更早的

  ▸ snapshot_wrote_rows  [env]
      2 次 / 2 天   2026-08-26 … 2026-09-25
      执行:   python3 scripts/pricedb.py snapshot --date 2026-08-26 --dry-run
        · 2026-08-26 afternoon 快照写入 0 行
        · 2026-09-25 afternoon 快照写入 0 行

  ▸ event_inbox_triage  [env]
      1 次 / 1 天   2026-10-15
      改这里: scripts/event_triage.py call_model / agents/EVENT_TRIAGE.md
      执行:   检查 .env 的 LLM_PROVIDER / OPENAI_*，然后 python3 scripts/event_inbox.py triage
        · 2026-10-15 noon      AI 事件分拣失败（1 条新候选仍待定）— 调用失败: _TimeoutError: event-triage exceeded 480s timeout

  ▸ db_health_spot_check  [env]
      40 次 / 40 天   2026-08-12 … 2026-11-03   最长连续 2
      执行:   python3 scripts/pricedb.py status
        · 2026-10-29 afternoon 抽查 20 只、实际核对 0 只
        · 2026-10-30 afternoon 抽查 20 只、实际核对 0 只
        · 2026-11-02 afternoon 抽查 20 只、实际核对 0 只
        · 2026-11-03 afternoon 抽查 20 只、实际核对 0 只
        · … 另有 36 次更早的

  ▸ gate_hard_fail  [env]
      39 次 / 15 天   2026-05-28 … 2026-12-08
      执行:   python3 scripts/pricedb.py repair
        · 2026-09-08 noon      phase1_to_phase2 硬闸门拦截
        · 2026-10-13 afternoon phase2_to_phase3 硬闸门拦截
        · 2026-12-08 afternoon phase2_to_phase3 硬闸门拦截
        · 2026-12-08 afternoon phase2_to_phase3 硬闸门拦截
        · … 另有 35 次更早的

  ▸ phase_failed  [env]
      16 次 / 16 天   2026-05-28 … 2026-12-22
      执行:   python3 scripts/run_daily.py --slot afternoon --run
        · 2026-09-08 noon      阶段 collect 失败
        · 2026-10-13 afternoon 阶段 llm_analysis 失败
        · 2026-12-08 afternoon 阶段 llm_analysis 失败
        · 2026-12-22 noon      阶段 unfinished 失败
        · … 另有 12 次更早的

  ▸ stock_list_fresh  [env]
      5 次 / 4 天   2026-11-10 … 2026-12-29   最长连续 2
      改这里: scripts/pricedb refresh_stock_list
      执行:   python3 scripts/pricedb.py stocks && python3 scripts/pricedb.py update
        · 2026-12-08 noon      股票列表未在当日刷新（最后 2026-12-07）
        · 2026-12-14 noon      股票列表未在当日刷新（最后 2026-12-11）
        · 2026-12-14 afternoon 股票列表未在当日刷新（最后 2026-12-11）
        · 2026-12-29 noon      股票列表未在当日刷新（最后 2026-12-28）
        · … 另有 1 次更早的


## 已知并接受 (1)

  ▸ new_positions_absent_from_snapshot  [invariant]
      11 次 / 8 天   2026-03-11 … 2026-08-20
      改这里: scripts/run_daily.py (newPositions written from intent, not from applied outcome)
      已接受: 历史证据, 代码已于 2026-08-22 修复(run_daily.opened_new_positions); 2026-08-20 noon 的产物保持原样不改写
        · 2026-07-31 afternoon daily_summary 声称新开 688536，持仓快照里没有
        · 2026-08-04 noon      daily_summary 声称新开 000739，持仓快照里没有
        · 2026-08-17 noon      daily_summary 声称新开 688019，持仓快照里没有
        · 2026-08-20 noon      daily_summary 声称新开 688222，持仓快照里没有
        · … 另有 7 次更早的


```
