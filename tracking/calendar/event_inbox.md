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

_更新: 2026-12-04 · 共 26 条 · 待定 0 条_

## 2026-12-04 (T-0) 美国 — 黄仁勋12月3日出席美国参议院听证会
- [-] keep 🤖   impact: low   direction: risk
  date: 2026-12-03   tz: US   kind: other
  note:
  ai: 跳过 · low/risk · 单一公司高管听证会，非系统性事件（deepseek-v4-pro，2026-11-27）
  src: wallstreetcn imp=4 北京 2026-12-03 23:00 |
  id: wscn-20261203-afb7318f

## 2026-12-04 (T-0) 美国 — 黄仁勋12月3日出席美国国会听证会
- [-] keep 🤖   impact: low   direction: two_sided
  date: 2026-12-03   tz: US   kind: other
  note:
  ai: 跳过 · low/two_sided · 单一公司高管国会听证，非系统性政策事件，对A股整体影响有限（deepseek-v4-pro，2026-11-26）
  src: wallstreetcn imp=4 北京 2026-12-03 12:02 |
  id: wscn-20261203-fc2d18e6

## 2026-12-04 (T-0) 美国 — 美国特斯拉年度股东大会
- [-] keep 🤖   impact: low   direction: two_sided
  date: 2026-12-03   tz: US   kind: other
  note:
  ai: 跳过 · low/two_sided · 单一公司股东大会，非系统性事件（deepseek-v4-pro，2026-11-27）
  src: wallstreetcn imp=4 北京 2026-12-04 05:00 |
  id: wscn-20261204-b13195fe

## 2026-12-07 (T-3) 美国 — 美国11月非农就业人口变动(万人)
- [-] keep 🤖   impact: medium   direction: two_sided
  date: 2026-12-04   tz: US   kind: macro_release
  note:
  ai: 跳过 · medium/two_sided · 美国非农已在日历中，12月7日重复（deepseek-v4-pro，2026-11-27）
  src: wallstreetcn imp=4 北京 2026-12-04 21:30 | https://wallstreetcn.com/calendar/US121058/overview
  id: wscn-20261204-US121058

## 2026-12-07 (T-3) 美国 — 美国特朗普将对多晶硅及其衍生产品加征关税
- [x] keep 🤖   impact: medium   direction: risk
  date: 2026-12-04   tz: US   kind: other
  note:
  ai: 保留 · medium/risk · 美国对多晶硅加征关税，直接冲击中国光伏产业链出口，对A股相关板块构成下行风险（deepseek-v4-pro，2026-11-17）
  src: wallstreetcn imp=4 北京 2026-12-04 00:00 |
  id: wscn-20261204-fbc64ee6

## 2026-12-07 (T-3) 美国 — 美国纳斯达克拟推出全新“23小时”交易时段，美东时间晚9点至凌晨4点
- [-] keep 🤖   impact: low   direction: two_sided
  date: 2026-12-06   tz: US   kind: other
  note:
  ai: 跳过 · low/two_sided · 交易时段延长属市场基础设施变化，非系统性宏观事件，对A股无直接冲击（deepseek-v4-pro，2026-10-21）
  src: wallstreetcn imp=4 北京 2026-12-06 00:00 |
  id: wscn-20261206-3ba46065

## 2026-12-07 (T-3) 美国 — 美国美股进入每天23小时的“通宵交易”的时代
- [-] keep 🤖   impact: low   direction: two_sided
  date: 2026-12-06   tz: US   kind: other
  note:
  ai: 跳过 · low/two_sided · 与另一候选重复，均为美股通宵交易时段启动，非A股系统性事件（deepseek-v4-pro，2026-10-21）
  src: wallstreetcn imp=4 北京 2026-12-06 00:00 |
  id: wscn-20261206-e4bdae4a

## 2026-12-07 (T-3) 中国 — 中国11月外汇储备(亿美元)
- [-] keep 🤖   impact: low   direction: two_sided
  date: 2026-12-07   tz: CN   kind: macro_release
  note:
  ai: 跳过 · low/two_sided · 外汇储备数据对A股影响有限，非系统性交易信号（deepseek-v4-pro，2026-12-04）
  src: wallstreetcn imp=4 北京 2026-12-07 12:02 | https://wallstreetcn.com/calendar/CN191467/overview
  id: wscn-20261207-CN191467

## 2026-12-08 (T-4) 美国 — 美国美股进入每天23小时的“通宵交易”的时代
- [-] keep 🤖   impact: low   direction: two_sided
  date: 2026-12-07   tz: US   kind: other
  note:
  ai: 跳过 · low/two_sided · 美股交易时间调整属市场机制变化，非宏观或政策事件，对A股影响有限（deepseek-v4-pro，2026-11-26）
  src: wallstreetcn imp=4 北京 2026-12-07 00:00 |
  id: wscn-20261207-e4bdae4a

## 2026-12-08 (T-4) 美国 — 美国12月7日起美股进入每天23小时通宵交易时代
- [-] keep 🤖   impact: low   direction: two_sided
  date: 2026-12-07   tz: US   kind: other
  note:
  ai: 跳过 · low/two_sided · 美股交易时间调整属制度性变化，对A股无直接冲击（deepseek-v4-pro，2026-12-04）
  src: wallstreetcn imp=4 北京 2026-12-07 10:00 |
  id: wscn-20261207-eead275c

## 2026-12-08 (T-4) 中国 — 中国中共中央政治局会议（预计12月上旬召开）
- [x] keep 🤖   impact: high   direction: two_sided
  date: 2026-12-08   tz: CN   kind: other
  note:
  ai: 保留 · high/two_sided · 中共中央政治局会议定调明年经济政策，对A股系统性影响重大（deepseek-v4-pro，2026-12-04）
  src: wallstreetcn imp=4 北京 2026-12-08 12:02 |
  id: wscn-20261208-95a1bce4

## 2026-12-08 (T-4) 中国 — 中国11月出口同比(按美元计)
- [x] keep 🤖   impact: medium   direction: two_sided
  date: 2026-12-08   tz: CN   kind: macro_release
  note:
  ai: 保留 · medium/two_sided · 出口数据反映外需与关税影响，对A股出口链和整体风险偏好有影响（deepseek-v4-pro，2026-12-04）
  src: wallstreetcn imp=4 北京 2026-12-08 12:02 | https://wallstreetcn.com/calendar/CN131320/overview
  id: wscn-20261208-CN131320

## 2026-12-08 (T-4) 中国 — 中国11月进口同比(按美元计)
- [x] keep 🤖   impact: medium   direction: two_sided
  date: 2026-12-08   tz: CN   kind: macro_release
  note:
  ai: 保留 · medium/two_sided · 进口数据反映内需强度，与出口数据共同影响市场对经济判断（deepseek-v4-pro，2026-12-04）
  src: wallstreetcn imp=4 北京 2026-12-08 12:02 | https://wallstreetcn.com/calendar/CN131321/overview
  id: wscn-20261208-CN131321

## 2026-12-09 (T-5) 中国 — 中国11月CPI同比
- [x] keep 🤖   impact: medium   direction: two_sided
  date: 2026-12-09   tz: CN   kind: macro_release
  note:
  ai: 保留 · medium/two_sided · CPI是核心通胀指标，影响政策预期与消费板块（deepseek-v4-pro，2026-12-04）
  src: wallstreetcn imp=4 北京 2026-12-09 09:30 | https://wallstreetcn.com/calendar/CN111275/overview
  id: wscn-20261209-CN111275

## 2026-12-09 (T-5) 中国 — 中国11月PPI同比
- [x] keep 🤖   impact: medium   direction: two_sided
  date: 2026-12-09   tz: CN   kind: macro_release
  note:
  ai: 保留 · medium/two_sided · PPI反映工业品价格与企业盈利，对周期股有直接影响（deepseek-v4-pro，2026-12-04）
  src: wallstreetcn imp=4 北京 2026-12-09 09:30 | https://wallstreetcn.com/calendar/CN111291/overview
  id: wscn-20261209-CN111291

## 2026-12-10 (T-6) 美国 — 美国美众院情报委员会拟12月9日举行涉密听证，致函要求黄仁勋出席
- [-] keep 🤖   impact: low   direction: risk
  date: 2026-12-09   tz: US   kind: other
  note:
  ai: 跳过 · low/risk · 单一公司涉密听证，非系统性事件，对A股整体影响有限（deepseek-v4-pro，2026-12-04）
  src: wallstreetcn imp=4 北京 2026-12-09 23:00 |
  id: wscn-20261209-6cb3b9d0

## 2026-12-10 (T-6) 美国 — 美国美联储主席沃什召开货币政策新闻发布会
- [-] keep 🤖   impact: medium   direction: two_sided
  date: 2026-12-09   tz: US   kind: other
  note:
  ai: 跳过 · medium/two_sided · FOMC决议已列入日历，新闻发布会为决议组成部分，不重复记录（deepseek-v4-pro，2026-12-04）
  src: wallstreetcn imp=4 北京 2026-12-10 03:30 |
  id: wscn-20261210-d84ebcc1

## 2026-12-10 (T-6) 美国 — 美国博通公布第四财季财报
- [-] keep 🤖   impact: low   direction: two_sided
  date: 2026-12-09   tz: US   kind: other
  note:
  ai: 跳过 · low/two_sided · 单一公司财报，非系统性事件，不纳入市场级日历（deepseek-v4-pro，2026-12-04）
  src: wallstreetcn imp=4 北京 2026-12-10 05:00 |
  id: wscn-20261210-ffe8ba8e

## 2026-12-11 (T-7) 美国 — 美国11月CPI同比
- [x] keep 🤖   impact: medium   direction: two_sided
  date: 2026-12-10   tz: US   kind: macro_release
  note:
  ai: 保留 · medium/two_sided · 美国CPI影响美联储路径与全球风险偏好，对A股有传导效应（deepseek-v4-pro，2026-12-04）
  src: wallstreetcn imp=4 北京 2026-12-10 21:30 | https://wallstreetcn.com/calendar/US111017/overview
  id: wscn-20261210-US111017

## 2026-12-14 (T-10) 美国 — 12月11日：美国政府拨款到期日
- [x] keep 🤖   impact: medium   direction: risk
  date: 2026-12-11   tz: US   kind: other
  note:
  ai: 保留 · medium/risk · 美国政府拨款到期，若停摆将扰动全球风险偏好，对A股有外溢压力（deepseek-v4-pro，2026-11-25）
  src: wallstreetcn imp=4 北京 2026-12-11 00:00 |
  id: wscn-20261211-ad2c14ce

## 2026-12-15 (T-11) 美国 — 美国G20峰会（迈阿密）
- [-] keep 🤖   impact: medium   direction: two_sided
  date: 2026-12-14   tz: US   kind: other
  note:
  ai: 跳过 · medium/two_sided · G20峰会为多边论坛，非系统性政策事件，且与已有关税休战到期等事件重叠，影响有限（deepseek-v4-pro，2026-10-30）
  src: wallstreetcn imp=4 北京 2026-12-14 12:02 |
  id: wscn-20261214-514277a6

## 2026-12-15 (T-11) 美国 — 美国2026年迈阿密G20领导人峰会（12月14日–15日）
- [x] keep 🤖   impact: medium   direction: two_sided
  date: 2026-12-14   tz: US   kind: other
  note:
  ai: 保留 · medium/two_sided · G20峰会涉及中美关系与贸易政策，可能释放系统性信号（deepseek-v4-pro，2026-11-25）
  src: wallstreetcn imp=4 北京 2026-12-14 00:00 |
  id: wscn-20261214-ea87ba7f

## 2026-12-15 (T-11) 中国 — 中国中央经济工作会议（预计12月中旬召开）
- [-] keep 🤖   impact: high   direction: two_sided
  date: 2026-12-15   tz: CN   kind: other
  note:
  ai: 跳过 · high/two_sided · 与已收录的中央经济工作会议重复，日期为预计值（deepseek-v4-pro，2026-12-04）
  src: wallstreetcn imp=4 北京 2026-12-15 12:02 |
  id: wscn-20261215-f95f4e5f

## 2026-12-22 (T-18) 美国 — 美国Anthropic将于12月21日纳入纳斯达克100指数
- [-] keep 🤖   impact: low   direction: two_sided
  date: 2026-12-21   tz: US   kind: other
  note:
  ai: 跳过 · low/two_sided · 单一公司纳入指数属个股事件，非系统性事件（deepseek-v4-pro，2026-12-04）
  src: wallstreetcn imp=4 北京 2026-12-21 00:00 |
  id: wscn-20261221-d7f4f0be

## 2027-01-04 (T-31) 美国 — 1月3日：美国第120届国会宣誓就职
- [-] keep 🤖   impact: low   direction: two_sided
  date: 2027-01-03   tz: US   kind: other
  note:
  ai: 跳过 · low/two_sided · 美国国会换届属常规政治日程，对A股无直接系统性影响（deepseek-v4-pro，2026-11-25）
  src: wallstreetcn imp=4 北京 2027-01-03 12:02 |
  id: wscn-20270103-03b7842e

## 2027-01-18 (T-45) 瑞典 — 瑞典世界经济论坛达沃斯年会（18日–22日）
- [-] keep 🤖   impact: low   direction: two_sided
  date: 2027-01-18   tz: CN   kind: other
  note:
  ai: 跳过 · low/two_sided · 达沃斯论坛属会议论坛，非系统性政策事件，对A股整体影响有限（deepseek-v4-pro，2026-12-03）
  src: wallstreetcn imp=4 北京 2027-01-18 00:00 |
  id: wscn-20270118-7236a547
