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

_更新: 2026-12-29 · 共 15 条 · 待定 0 条_

## 2026-12-29 (T-0) 中国 — 中国商务部对部分腿式机器人相关物项实施出口管制
- [x] keep 🤖   impact: medium   direction: risk
  date: 2026-12-29   tz: CN   kind: other
  note:
  ai: 保留 · medium/risk · 中国对腿式机器人相关物项实施出口管制，影响相关板块及中美科技博弈情绪（deepseek-v4-pro，2026-12-10）
  src: wallstreetcn imp=4 北京 2026-12-29 12:02 |
  id: wscn-20261229-16043344

## 2026-12-29 (T-0) 中国 — 中国摩尔线程MUSA开发者大会（MDC 2026）在北京举行
- [-] keep 🤖   impact: low   direction: two_sided
  date: 2026-12-29   tz: CN   kind: other
  note:
  ai: 跳过 · low/two_sided · 单一公司开发者大会，属行业会议，非系统性政策事件（claude-opus-5-5，2026-12-25）
  src: wallstreetcn imp=4 北京 2026-12-29 09:00 |
  id: wscn-20261229-658779e7

## 2026-12-31 (T-2) 美国 — 美国美联储公布12月会议纪要
- [x] keep 🤖   impact: medium   direction: two_sided
  date: 2026-12-30   tz: US   kind: other
  note:
  ai: 保留 · medium/two_sided · 美联储12月会议纪要释放利率路径信号，影响美债与汇率，非决议本身故定中等（claude-opus-5-5，2026-12-28）
  src: wallstreetcn imp=4 北京 2026-12-31 03:00 |
  id: wscn-20261231-7bd2b964

## 2026-12-31 (T-2) 中国 — 中国官方制造业PMI
- [-] keep 🤖   impact: medium   direction: two_sided
  date: 2026-12-31   tz: CN   kind: macro_release
  note:
  ai: 跳过 · medium/two_sided · 与日历已有12-31官方制造业PMI重复（claude-opus-5-5，2026-12-25）
  src: wallstreetcn imp=4 北京 2026-12-31 09:30 | https://wallstreetcn.com/calendar/CN151359/overview
  id: wscn-20261231-CN151359

## 2027-01-04 (T-6) 美国 — 美国跨年休市：A股1月1日至3日休市、港股、美日韩1月1日休市
- [-] keep 🤖   impact: low   direction: two_sided
  date: 2027-01-01   tz: US   kind: other
  note:
  ai: 跳过 · low/two_sided · 元旦例行休市安排，属交易日历信息，非可冲击市场的事件（claude-opus-5-5，2026-12-28）
  src: wallstreetcn imp=4 北京 2027-01-01 00:00 |
  id: wscn-20270101-9f32e274

## 2027-01-04 (T-6) 美国 — 美国特朗普表示将签署《2026年出口管制现代化法案》，10天签署期限至1月2日
- [x] keep 🤖   impact: medium   direction: risk
  date: 2027-01-02   tz: US   kind: other
  note:
  ai: 保留 · medium/risk · 美国出口管制立法落地，涉及对华科技限制，冲击半导体等板块；属预期内事件，定为中等（claude-opus-5-5，2026-12-25）
  src: wallstreetcn imp=4 北京 2027-01-02 00:00 |
  id: wscn-20270102-cb08f7cc

## 2027-01-04 (T-6) 美国 — 1月3日：美国第120届国会宣誓就职
- [-] keep 🤖   impact: low   direction: two_sided
  date: 2027-01-03   tz: US   kind: other
  note:
  ai: 跳过 · low/two_sided · 美国国会换届属常规政治日程，对A股无直接系统性影响（deepseek-v4-pro，2026-11-25）
  src: wallstreetcn imp=4 北京 2027-01-03 12:02 |
  id: wscn-20270103-03b7842e

## 2027-01-04 (T-6) 美国 — 美国第120届国会宣誓就职（美东1月3日正午）
- [-] keep 🤖   impact: low   direction: two_sided
  date: 2027-01-03   tz: US   kind: other
  note:
  ai: 跳过 · low/two_sided · 新国会宣誓属程序性事件，选举结果已知，难以单独驱动A股（claude-opus-5-5，2026-12-25）
  src: wallstreetcn imp=4 北京 2027-01-04 01:00 |
  id: wscn-20270104-6f99445f

## 2027-01-06 (T-8) 美国 — 美国黄仁勋在CES 2027发表主题演讲
- [-] keep 🤖   impact: low   direction: two_sided
  date: 2027-01-05   tz: US   kind: other
  note:
  ai: 跳过 · low/two_sided · CES展会主题演讲属单一公司产品发布，非系统性政策事件（claude-opus-5-5，2026-12-21）
  src: wallstreetcn imp=4 北京 2027-01-06 04:00 |
  id: wscn-20270106-5d2629df

## 2027-01-11 (T-13) 美国 — 美国12月非农就业人口变动(万人)
- [-] keep 🤖   impact: medium   direction: two_sided
  date: 2027-01-08   tz: US   kind: other
  note:
  ai: 跳过 · medium/two_sided · 与日历已有1-11美国非农就业重复（claude-opus-5-5，2026-12-25）
  src: wallstreetcn imp=4 北京 2027-01-08 21:30 | https://wallstreetcn.com/calendar/US121058/overview
  id: wscn-20270108-US121058

## 2027-01-14 (T-16) 美国 — 美国12月CPI同比
- [x] keep 🤖   impact: medium   direction: two_sided
  date: 2027-01-13   tz: US   kind: other
  note:
  ai: 保留 · medium/two_sided · 美国CPI是1月FOMC前的关键通胀数据，影响美债利率与汇率，进而影响北向资金（claude-opus-5-5，2026-12-25）
  src: wallstreetcn imp=4 北京 2027-01-13 21:30 | https://wallstreetcn.com/calendar/US111017/overview
  id: wscn-20270113-US111017

## 2027-01-14 (T-16) 中国台北 — 中国台北台积电2026年第四季法说会，北京时间1月14日14时举行
- [x] keep 🤖   impact: medium   direction: two_sided
  date: 2027-01-14   tz: CN   kind: other
  note:
  ai: 保留 · medium/two_sided · 台积电法说会的资本开支与AI需求指引牵动A股半导体及算力板块情绪，属板块级影响（claude-opus-5-5，2026-12-29）
  src: wallstreetcn imp=4 北京 2027-01-14 14:00 |
  id: wscn-20270114-32365f31

## 2027-01-18 (T-20) 瑞典 — 瑞典世界经济论坛达沃斯年会（18日–22日）
- [-] keep 🤖   impact: low   direction: two_sided
  date: 2027-01-18   tz: CN   kind: other
  note:
  ai: 跳过 · low/two_sided · 达沃斯论坛属会议论坛，非系统性政策事件，对A股整体影响有限（deepseek-v4-pro，2026-12-03）
  src: wallstreetcn imp=4 北京 2027-01-18 00:00 |
  id: wscn-20270118-7236a547

## 2027-01-28 (T-30) 美国 — 美国美联储1月议息会议，决议北京时间1月28日3时公布
- [-] keep 🤖   impact: high   direction: two_sided
  date: 2027-01-27   tz: US   kind: other
  note:
  ai: 跳过 · high/two_sided · 与日历中1月28日FOMC利率决议重复（claude-opus-5-5，2026-12-28）
  src: wallstreetcn imp=4 北京 2027-01-28 03:00 |
  id: wscn-20270128-a5cc40dd

## 2027-02-08 (T-41) 中国 — 中国DeepSeek向上海证券交易所提交科创板上市申请（最迟2027年2月6日）
- [x] keep 🤖   impact: medium   direction: two_sided
  date: 2027-02-06   tz: CN   kind: other
  note:
  ai: 保留 · medium/two_sided · DeepSeek申报科创板牵动AI板块情绪，可能提振题材，也可能分流资金；属板块级而非全市场影响（claude-opus-5-5，2026-12-22）
  src: wallstreetcn imp=4 北京 2027-02-06 00:00 |
  id: wscn-20270206-3d1a8ac8
