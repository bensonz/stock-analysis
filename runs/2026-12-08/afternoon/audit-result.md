# 运行审计 2026-12-08 afternoon

**结论: 🟡 需要人工操作**

_生成于 2026-12-08T15:25:05+08:00_

## 需要人工操作 (3)

### [env] 阶段 llm_analysis 失败

- `phase-failed:llm_analysis`
- 无错误详情
- 处理: `python3 scripts/run_daily.py --slot afternoon --run`

### [env] phase2_to_phase3 硬闸门拦截

- `gate-hard-fail:phase2_to_phase3:ba2bd65b`
- new position 000651: missing required field 'target'

### [env] phase2_to_phase3 硬闸门拦截

- `gate-hard-fail:phase2_to_phase3:ba2bd65b`
- new position 603317: missing required field 'target'

## 检查覆盖

- 已执行: 13/18
- 跳过: 5
  - `check_new_positions_absent_from_snapshot` — snapshot missing or unreadable
  - `check_action_on_code_not_held` — snapshot missing or unreadable
  - `check_sold_position_still_held` — snapshot missing or unreadable
  - `check_duplicate_active_positions` — snapshot missing or unreadable
  - `check_postrun_marks_are_from_run_day` — snapshot missing or unreadable

> 本审计只发现，不修复；从不写入 tracking/。
> 它只能抓住已经写了检查的失败形状——没人想过的新 bug 不在覆盖内。
