# 运行审计 2026-12-22 noon

**结论: 🟡 需要人工操作**

_生成于 2026-12-22T11:55:07+08:00_

## 需要人工操作 (1)

### [env] 阶段 unfinished 失败

- `phase-failed:unfinished`
- CRITICAL: run started 2026-12-22T11:35:09.957957+08:00 and has not written its final manifest — still running, or killed/crashed
- 处理: `python3 scripts/run_daily.py --slot noon --run`

## 检查覆盖

- 已执行: 10/18
- 跳过: 8
  - `check_new_positions_absent_from_snapshot` — snapshot missing or unreadable
  - `check_action_on_code_not_held` — snapshot missing or unreadable
  - `check_sold_position_still_held` — snapshot missing or unreadable
  - `check_duplicate_active_positions` — snapshot missing or unreadable
  - `check_postrun_marks_are_from_run_day` — snapshot missing or unreadable
  - `check_pricedb_current` — preflight_pricedb has no latest_date/target
  - `check_snapshot_wrote_rows` — no snapshot note in preflight (run predates the writer)
  - `check_web_search_failed` — llm_meta missing or unreadable

> 本审计只发现，不修复；从不写入 tracking/。
> 它只能抓住已经写了检查的失败形状——没人想过的新 bug 不在覆盖内。
