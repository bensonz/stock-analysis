# 运行审计 2026-12-29 noon

**结论: 🟡 需要人工操作**

_生成于 2026-12-29T11:55:06+08:00_

## 需要人工操作 (1)

### [env] 股票列表未在当日刷新（最后 2026-12-28）

- `stock-list-stale`
- 新上市股票不会进入价格库，也不会进入 RPS 与候选池。
- 可疑位置: `scripts/pricedb refresh_stock_list`
- 处理: `python3 scripts/pricedb.py stocks && python3 scripts/pricedb.py update`

## 检查覆盖

- 已执行: 16/18
- 跳过: 2
  - `check_snapshot_wrote_rows` — no snapshot note in preflight (run predates the writer)
  - `check_web_search_failed` — the model made no web_search calls this run

> 本审计只发现，不修复；从不写入 tracking/。
> 它只能抓住已经写了检查的失败形状——没人想过的新 bug 不在覆盖内。
