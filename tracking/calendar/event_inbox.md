# 事件收件箱 (event inbox)

> 由 `python3 scripts/event_inbox.py refresh` 生成，每次流水线运行自动刷新
> （来源: 华尔街见闻财经日历，重要性>=4，未来45天）。新候选由 AI 先决定（🤖 + `ai:` 行），
> 保留的立即写入 `tracking/calendar/events.json`。你不必打开这里；想推翻就直接改：
>
> - 🤖 项: 改勾选或任一字段 = 推翻 AI，你的版本生效（`[-]` 从 events.json 撤下，`[x]` 写入，
>   改 impact/direction 等 = 更新条目，`[ ]` = 撤回 AI 决定、留给你定）。🤖 项在A股影响日过后自动移出
> - `[x]` 保留 → 下次运行（或 `python3 scripts/event_inbox.py promote`）写入 `tracking/calendar/events.json`
> - `[-]` 跳过 → 记入台账，不再出现
> - `[ ]` 待定 → 留在这里
>
> 可直接改: 标题里 `—` 后的名称、`impact` (high/medium/low)、`direction` (risk/two_sided/supportive)、
> `date`、`tz` (US=影响其后第一个A股交易日 / CN=当日)、`kind`、`note`。不要改 `ai:`、`src:` 和 `id:` 三行（🤖 可留可删）。
> 标题日期 = A股影响日，由 date+tz 推算，重写时刷新。规则与局限: docs/EVENT_INBOX/DECISIONS.md

_更新: 2026-12-22 · 共 9 条 · 待定 0 条_

## 2026-12-22 (T-0) 美国 — 美国Anthropic将于12月21日纳入纳斯达克100指数
- [-] keep 🤖   impact: low   direction: two_sided
  date: 2026-12-21   tz: US   kind: other
  note:
  ai: 跳过 · low/two_sided · 单一公司纳入指数属个股事件，非系统性事件（deepseek-v4-pro，2026-12-04）
  src: wallstreetcn imp=4 北京 2026-12-21 00:00 |
  id: wscn-20261221-d7f4f0be

## 2026-12-22 (T-0) 美国 — 美国众议院表决MATCH、Chip Security、AI OVERWATCH等五项出口管制法案
- [x] keep 🤖   impact: medium   direction: risk
  date: 2026-12-21   tz: US   kind: other
  note:
  ai: 保留 · medium/risk · 美众议院表决多项对华芯片出口管制法案，冲击半导体板块；仅众院表决未成法，定中级（claude-opus-5-5，2026-12-21）
  src: wallstreetcn imp=4 北京 2026-12-22 05:00 |
  id: wscn-20261222-976cfcd1

## 2026-12-24 (T-2) 美国 — 美国11月PCE物价指数同比
- [x] keep 🤖   impact: medium   direction: two_sided
  date: 2026-12-23   tz: US   kind: macro_release
  note:
  ai: 保留 · medium/two_sided · 美联储首选通胀指标，影响降息预期、美债与汇率；非决议本身，定中级（claude-opus-5-5，2026-12-21）
  src: wallstreetcn imp=4 北京 2026-12-23 21:30 | https://wallstreetcn.com/calendar/US111033/overview
  id: wscn-20261223-US111033

## 2026-12-24 (T-2) 美国 — 美国11月PCE物价指数环比
- [-] keep 🤖   impact: medium   direction: two_sided
  date: 2026-12-23   tz: US   kind: macro_release
  note:
  ai: 跳过 · medium/two_sided · 与PCE同比同一时刻发布，已由同比条目覆盖，避免重复（claude-opus-5-5，2026-12-21）
  src: wallstreetcn imp=4 北京 2026-12-23 21:30 | https://wallstreetcn.com/calendar/US111046/overview
  id: wscn-20261223-US111046

## 2026-12-29 (T-7) 中国 — 中国商务部对部分腿式机器人相关物项实施出口管制
- [x] keep 🤖   impact: medium   direction: risk
  date: 2026-12-29   tz: CN   kind: other
  note:
  ai: 保留 · medium/risk · 中国对腿式机器人相关物项实施出口管制，影响相关板块及中美科技博弈情绪（deepseek-v4-pro，2026-12-10）
  src: wallstreetcn imp=4 北京 2026-12-29 12:02 |
  id: wscn-20261229-16043344

## 2027-01-04 (T-13) 美国 — 1月3日：美国第120届国会宣誓就职
- [-] keep 🤖   impact: low   direction: two_sided
  date: 2027-01-03   tz: US   kind: other
  note:
  ai: 跳过 · low/two_sided · 美国国会换届属常规政治日程，对A股无直接系统性影响（deepseek-v4-pro，2026-11-25）
  src: wallstreetcn imp=4 北京 2027-01-03 12:02 |
  id: wscn-20270103-03b7842e

## 2027-01-06 (T-15) 美国 — 美国黄仁勋在CES 2027发表主题演讲
- [-] keep 🤖   impact: low   direction: two_sided
  date: 2027-01-05   tz: US   kind: other
  note:
  ai: 跳过 · low/two_sided · CES展会主题演讲属单一公司产品发布，非系统性政策事件（claude-opus-5-5，2026-12-21）
  src: wallstreetcn imp=4 北京 2027-01-06 04:00 |
  id: wscn-20270106-5d2629df

## 2027-01-18 (T-27) 瑞典 — 瑞典世界经济论坛达沃斯年会（18日–22日）
- [-] keep 🤖   impact: low   direction: two_sided
  date: 2027-01-18   tz: CN   kind: other
  note:
  ai: 跳过 · low/two_sided · 达沃斯论坛属会议论坛，非系统性政策事件，对A股整体影响有限（deepseek-v4-pro，2026-12-03）
  src: wallstreetcn imp=4 北京 2027-01-18 00:00 |
  id: wscn-20270118-7236a547

## 2027-02-08 (T-48) 中国 — 中国DeepSeek向上海证券交易所提交科创板上市申请（最迟2027年2月6日）
- [x] keep 🤖   impact: medium   direction: two_sided
  date: 2027-02-06   tz: CN   kind: other
  note:
  ai: 保留 · medium/two_sided · DeepSeek申报科创板牵动AI板块情绪，可能提振题材，也可能分流资金；属板块级而非全市场影响（claude-opus-5-5，2026-12-22）
  src: wallstreetcn imp=4 北京 2027-02-06 00:00 |
  id: wscn-20270206-3d1a8ac8
