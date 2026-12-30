# FUTURE.md — deferred checks with due dates

Things we decided to revisit *later, on purpose*. One line each:
`date decided | what happened | future event (with a DUE date)`.

Rules for this file:
- Every entry carries a **due date** — "later" without a date is how the
  regime experiment below went unreviewed for a month.
- Reviewed weekly: `agents/WEEKLY_AUDIT.md` has a standing step that reads
  this file and flags anything due.
- Resolved entries move to the **Resolved** section with the outcome — never
  deleted, so the record of what we deferred and why survives.

## Open

| date | event | future event |
|---|---|---|
| 2026-12-30 | 周审发现板块热度自 07-23 起反向：申万二级按 5 日涨幅排名，热−冷 未来 10 日 −1.81pp（IC −0.16，t≈−2.0）；2025-03→2026-07 历史约为 0。5 个月、单一下跌段，不改 Rule 1 入场门（docs/audits/WEEKLY_2026-12-30.md） | **due 2027-01-31（周审）**: 用同一方法重测——`data/sw_l2_members.json` 成分等权、复权收盘，每日 5 日排名对未来 5/10 日板块收益的秩相关与 热30%−冷30% 价差，t 值取不重叠窗口。12-30 之后的样本仍为负 → 向 owner 提出取消 Rule 1 热板块门；转正或约为 0 → 保留，关闭 |

## Resolved

| date | event | outcome |
|---|---|---|
| 2026-12-02 | 候选池错过 11-27 转折：11-26→12-01 全市场等权中位 +9.0%，池中位 +0.3%，仅 5/75 跑赢（due 12-13） | **2026-12-30 已测（迟 17 天），关闭**: 11-27→12-11 池均值 +2.66% vs 市场 +2.85%（32/77 跑赢中位），字面上仍略落后；11-27→12-29 池 +4.96% vs −1.70%（72/77）——一次性滞后。epoch 以来 5 日超额 −0.46pp（43/97 日）。rps250 一条已顺带检验：仅因 rps250 被剔除者 5 日 +0.69pp（94 日，t=0.85），不显著，门不改 |
| 2026-11-03 | deep_report 评分方程 Stage 4 验证 (due 11-17) | **2026-11-21 已跑（迟 4 天）**: 同日重复通过（002293 W 6.8/6.5，605098 6.9/6.9，均 3 档）；写手对比 002293 同档，605098 DeepSeek 7.3（4 档）vs Claude 6.9（3 档）——差 0.4 在限内，但跨 7.0 边界，待 owner 定；手评 08-25/08-31 两份均 3 档，不改边界。注意：Tavily 超额（1001/1000），6 份中 5 份 bear 检索为空。详见 docs/deep_report_scoring/PLAN.md |
| 2026-11-10 | 日常决策模型 DeepSeek V4 Pro → Claude 试用一周（owner） | **2026-11-10 当日结束，回到 DeepSeek（owner）**: Fable 5.2 两次死在工具循环第 2 轮（relay 立即拒绝且丢弃错误文本；已排除 temperature、工具结果内容、请求大小；原因未明，下次先保存失败请求原样重发读错误）。Opus 5.5 跑通 noon 一次（--reuse-phase1，4 轮、9 次工具、111s、327k/8k，新开 300747 锐科激光 6%）。留下的修复：9f143c5c（relay 吞掉 temperature 400）、0ba165f7（空流重试 3 次）。`.env` 已原样恢复 |
| 2026-09-01 | deep_report TEMPERATURE 0.5→1.0（同日双跑 4/5+4/5，判定边界陡而非骰子问题） | **2026-11-03 落地**: owner 批准 PROPOSAL 并实现（8239546a、293d337c、8ff1785d）——代码按锚定 scorecard 计算评级，模型不再写评级；TEMPERATURE 定为 1.0。11-03 周审写下的 11-10 due 早于批准，属过期条目（11-10 移入）。Stage 4 验证另列 Open，due 2026-11-17 |
| 2026-09-01 | web_fetch 稀薄结果升级 crawl4ai（预算 3/run）+ web_screenshot 上线 | **2026-11-03 KEEP**: 09-01→11-03 共 72 次运行、153 次 web_fetch，升级触发 8 次、成功 5、失败 3（均 wallstreetcn 60s 超时）、预算耗尽 0。web_screenshot 0 次调用（openai 循环无此工具）——去留列入周审 owner 项。llm_meta.json 不记升级结果，只能从 pipeline.log 反推 |
| 2026-08-28 | CANDIDATE_ALPHA 审计发现 Rule 2b 距离门（❌/🔻，FUTURE 原文误称"MA 对齐门"）在 20 日口径反向（+8.75pt gap） | **2026-11-03 不成立**: 样本外 08-27→ 20 日 gap −1.90pt（聚类 −3.90，t=−1.41，fail>ok 仅 2/11 日）——门的方向正确；❌ 上方 −9.55%（n=46/17 码）。条件未满足，不提 Rule 2b 提案。OOS 仅 11 个日期、单一下跌段，偏弱证据 |
| 2026-10-08 | 账本开始记入分红/送转（000739 与 603259 两笔待回补，干跑合计到账 326.74） | **2026-11-03 通过（实质）**: 10-09 noon 两笔均带 corporateActions（净 189.04 + 137.7 = 326.74），realizedPnl 变动 +870.74 精确对账，Gate 3 两条 dividend，此后无新 invariant（10-09 noon manifest-absent 为 doctor 早于流水线完成的竞态）。字面条件 `dividendCash == 326.74` 设计上不可能成立：该字段只算持仓中的票，000739 同 slot 卖出。至今共 4 笔分红净 1221.94 |
| 2026-09-01 | pit_archive 复活（审计 B7，owner: "revive and come back later"） | **2026-11-03 删除（owner 决定）**: 复活两个月无任何代码读取 archive/；4 源上游可随时重抓（10-15 全量回填仅 20 分钟）。删除 scripts/pit_archive.py、测试、launchd 任务 com.bz.stock-pit 与 archive/（31M，git 历史可找回） |
| 2026-08-04 | 市场机制读数 regime detector v1.1 上线（只读实验：ic20 + stop10，不接规则、不进提示词） | **2026-11-03 下线（owner 决定）**: 08-05→11-03 共 112 次读数。与实际一致率 32%，而恒报"逆风"为 73%；转折点平均晚约 11 个交易日，4 次转折中 3 次反向翻转；顺风 0/112。`--retro` 有前视，阈值是事后拟合的。删除 scripts/regime_detector.py、测试、报告区段与网站徽章；gex_audition Q4 自带止损率函数副本。旧 runs/*/input/regime.json 保留为历史 |
