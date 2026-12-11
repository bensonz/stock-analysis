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

_更新: 2026-12-11 · 共 23 条 · 待定 0 条_

## 2026-12-11 (T-0) 美国 — 美国美众院情报委员会12月10日举行涉密听证，黄仁勋出席
- [-] keep 🤖   impact: low   direction: two_sided
  date: 2026-12-10   tz: US   kind: other
  note:
  ai: 跳过 · low/two_sided · 单一公司高管出席听证会，非系统性政策事件（deepseek-v4-pro，2026-12-10）
  src: wallstreetcn imp=4 北京 2026-12-10 23:00 |
  id: wscn-20261210-2c9c297a

## 2026-12-11 (T-0) 美国 — 美国11月CPI同比
- [x] keep 🤖   impact: medium   direction: two_sided
  date: 2026-12-10   tz: US   kind: macro_release
  note:
  ai: 保留 · medium/two_sided · 美国CPI影响美联储路径与全球风险偏好，对A股有传导效应（deepseek-v4-pro，2026-12-04）
  src: wallstreetcn imp=4 北京 2026-12-10 21:30 | https://wallstreetcn.com/calendar/US111017/overview
  id: wscn-20261210-US111017

## 2026-12-14 (T-3) 美国 — 12月11日：美国政府拨款到期日
- [x] keep 🤖   impact: medium   direction: risk
  date: 2026-12-11   tz: US   kind: other
  note:
  ai: 保留 · medium/risk · 美国政府拨款到期，若停摆将扰动全球风险偏好，对A股有外溢压力（deepseek-v4-pro，2026-11-25）
  src: wallstreetcn imp=4 北京 2026-12-11 00:00 |
  id: wscn-20261211-ad2c14ce

## 2026-12-15 (T-4) 美国 — 美国G20峰会（迈阿密）
- [-] keep 🤖   impact: medium   direction: two_sided
  date: 2026-12-14   tz: US   kind: other
  note:
  ai: 跳过 · medium/two_sided · G20峰会为多边论坛，非系统性政策事件，且与已有关税休战到期等事件重叠，影响有限（deepseek-v4-pro，2026-10-30）
  src: wallstreetcn imp=4 北京 2026-12-14 12:02 |
  id: wscn-20261214-514277a6

## 2026-12-15 (T-4) 美国 — 美国2026年迈阿密G20领导人峰会（12月14日–15日）
- [x] keep 🤖   impact: medium   direction: two_sided
  date: 2026-12-14   tz: US   kind: other
  note:
  ai: 保留 · medium/two_sided · G20峰会涉及中美关系与贸易政策，可能释放系统性信号（deepseek-v4-pro，2026-11-25）
  src: wallstreetcn imp=4 北京 2026-12-14 00:00 |
  id: wscn-20261214-ea87ba7f

## 2026-12-15 (T-4) 中国 — 中国光合组织人工智能创新大会举行，海光DCU-4G同场发布
- [-] keep 🤖   impact: low   direction: two_sided
  date: 2026-12-15   tz: CN   kind: other
  note:
  ai: 跳过 · low/two_sided · 产品发布与行业大会，非系统性政策或宏观事件（deepseek-v4-pro，2026-12-10）
  src: wallstreetcn imp=4 北京 2026-12-15 09:30 |
  id: wscn-20261215-7f38066b

## 2026-12-15 (T-4) 中国 — 中国11月规模以上工业增加值同比
- [x] keep 🤖   impact: medium   direction: two_sided
  date: 2026-12-15   tz: CN   kind: macro_release
  note:
  ai: 保留 · medium/two_sided · 中国11月工业增加值反映实体经济动能，对A股周期板块有直接影响（deepseek-v4-pro，2026-12-11）
  src: wallstreetcn imp=4 北京 2026-12-15 10:00 | https://wallstreetcn.com/calendar/CN141330/overview
  id: wscn-20261215-CN141330

## 2026-12-15 (T-4) 中国 — 中国1至11月全国房地产开发投资
- [x] keep 🤖   impact: medium   direction: two_sided
  date: 2026-12-15   tz: CN   kind: macro_release
  note:
  ai: 保留 · medium/two_sided · 房地产开发投资数据影响地产链及稳增长预期，对A股有系统性影响（deepseek-v4-pro，2026-12-11）
  src: wallstreetcn imp=4 北京 2026-12-15 10:00 | https://wallstreetcn.com/calendar/CN161376/overview
  id: wscn-20261215-CN161376

## 2026-12-15 (T-4) 中国 — 中国11月社会消费品零售总额同比
- [x] keep 🤖   impact: medium   direction: two_sided
  date: 2026-12-15   tz: CN   kind: macro_release
  note:
  ai: 保留 · medium/two_sided · 社零数据反映消费复苏力度，影响消费板块及整体市场情绪（deepseek-v4-pro，2026-12-11）
  src: wallstreetcn imp=4 北京 2026-12-15 10:00 | https://wallstreetcn.com/calendar/CN171405/overview
  id: wscn-20261215-CN171405

## 2026-12-15 (T-4) 中国 — 中国光合组织AI创新大会举行，海光或发布新一代国产高端GPU深算四号（DCU-4G）
- [-] keep 🤖   impact: low   direction: two_sided
  date: 2026-12-15   tz: CN   kind: other
  note:
  ai: 跳过 · low/two_sided · 产品发布与行业大会，非系统性政策事件，仅影响单一赛道（deepseek-v4-pro，2026-12-11）
  src: wallstreetcn imp=4 北京 2026-12-15 10:00 |
  id: wscn-20261215-ce655c20

## 2026-12-15 (T-4) 美国 — 美国甲骨文发布2027财年第二财季业绩
- [-] keep 🤖   impact: low   direction: two_sided
  date: 2026-12-14   tz: US   kind: other
  note:
  ai: 跳过 · low/two_sided · 单一公司财报，非系统性重要公司，对A股整体无影响（deepseek-v4-pro，2026-12-11）
  src: wallstreetcn imp=4 北京 2026-12-15 05:00 |
  id: wscn-20261215-dc47b6ee

## 2026-12-15 (T-4) 中国 — 中国中央经济工作会议（预计12月中旬召开）
- [-] keep 🤖   impact: high   direction: two_sided
  date: 2026-12-15   tz: CN   kind: other
  note:
  ai: 跳过 · high/two_sided · 与已收录的中央经济工作会议重复，日期为预计值（deepseek-v4-pro，2026-12-04）
  src: wallstreetcn imp=4 北京 2026-12-15 12:02 |
  id: wscn-20261215-f95f4e5f

## 2026-12-16 (T-5) 中国 — 中国2026火山引擎FORCE原动力大会
- [-] keep 🤖   impact: low   direction: two_sided
  date: 2026-12-16   tz: CN   kind: other
  note:
  ai: 跳过 · low/two_sided · 行业技术大会，非系统性政策或宏观事件（deepseek-v4-pro，2026-12-11）
  src: wallstreetcn imp=4 北京 2026-12-16 10:00 |
  id: wscn-20261216-600bdaaf

## 2026-12-17 (T-6) 欧元区 — 欧元区欧洲央行存款便利利率
- [x] keep 🤖   impact: medium   direction: two_sided
  date: 2026-12-17   tz: CN   kind: macro_release
  note:
  ai: 保留 · medium/two_sided · 欧央行利率决议影响全球流动性与风险偏好，对A股有间接但系统性影响（deepseek-v4-pro，2026-12-11）
  src: wallstreetcn imp=4 北京 2026-12-17 21:15 | https://wallstreetcn.com/calendar/EA192060/overview
  id: wscn-20261217-EA192060

## 2026-12-17 (T-6) 英国 — 英国央行政策利率
- [-] keep 🤖   impact: low   direction: two_sided
  date: 2026-12-17   tz: CN   kind: macro_release
  note:
  ai: 跳过 · low/two_sided · 英国央行决议对A股传导有限，非系统性重要经济体（deepseek-v4-pro，2026-12-11）
  src: wallstreetcn imp=4 北京 2026-12-17 20:00 | https://wallstreetcn.com/calendar/UK191670/overview
  id: wscn-20261217-UK191670

## 2026-12-18 (T-7) 美国 — 美国美光发布2027财年第一财季业绩
- [-] keep 🤖   impact: low   direction: two_sided
  date: 2026-12-17   tz: US   kind: other
  note:
  ai: 跳过 · low/two_sided · 单一公司财报，非系统性重要公司，对A股整体无影响（deepseek-v4-pro，2026-12-11）
  src: wallstreetcn imp=4 北京 2026-12-18 05:00 |
  id: wscn-20261218-1396bcd8

## 2026-12-18 (T-7) 日本 — 日本央行行长植田和男召开货币政策新闻发布会
- [-] keep 🤖   impact: low   direction: two_sided
  date: 2026-12-18   tz: CN   kind: other
  note:
  ai: 跳过 · low/two_sided · 日本央行行长发布会，对A股系统性影响有限，且与利率决议同日重复（deepseek-v4-pro，2026-12-11）
  src: wallstreetcn imp=4 北京 2026-12-18 14:30 |
  id: wscn-20261218-20cf0df5

## 2026-12-18 (T-7) 日本 — 日本央行公布利率决议
- [x] keep 🤖   impact: medium   direction: two_sided
  date: 2026-12-18   tz: CN   kind: other
  note:
  ai: 保留 · medium/two_sided · 日本央行利率决议影响全球套息交易与风险偏好，对A股有外溢效应（deepseek-v4-pro，2026-12-11）
  src: wallstreetcn imp=4 北京 2026-12-18 12:02 |
  id: wscn-20261218-6f9f0b46

## 2026-12-21 (T-10) 美国 — 美国参议院12月18日休会，MATCH芯片法案表决窗口关闭
- [-] keep 🤖   impact: medium   direction: two_sided
  date: 2026-12-18   tz: US   kind: other
  note:
  ai: 跳过 · medium/two_sided · 芯片法案表决窗口关闭，影响半导体板块但非全市场系统性事件（deepseek-v4-pro，2026-12-10）
  src: wallstreetcn imp=4 北京 2026-12-18 12:02 |
  id: wscn-20261218-14dbb420

## 2026-12-22 (T-11) 美国 — 美国Anthropic将于12月21日纳入纳斯达克100指数
- [-] keep 🤖   impact: low   direction: two_sided
  date: 2026-12-21   tz: US   kind: other
  note:
  ai: 跳过 · low/two_sided · 单一公司纳入指数属个股事件，非系统性事件（deepseek-v4-pro，2026-12-04）
  src: wallstreetcn imp=4 北京 2026-12-21 00:00 |
  id: wscn-20261221-d7f4f0be

## 2026-12-29 (T-18) 中国 — 中国商务部对部分腿式机器人相关物项实施出口管制
- [x] keep 🤖   impact: medium   direction: risk
  date: 2026-12-29   tz: CN   kind: other
  note:
  ai: 保留 · medium/risk · 中国对腿式机器人相关物项实施出口管制，影响相关板块及中美科技博弈情绪（deepseek-v4-pro，2026-12-10）
  src: wallstreetcn imp=4 北京 2026-12-29 12:02 |
  id: wscn-20261229-16043344

## 2027-01-04 (T-24) 美国 — 1月3日：美国第120届国会宣誓就职
- [-] keep 🤖   impact: low   direction: two_sided
  date: 2027-01-03   tz: US   kind: other
  note:
  ai: 跳过 · low/two_sided · 美国国会换届属常规政治日程，对A股无直接系统性影响（deepseek-v4-pro，2026-11-25）
  src: wallstreetcn imp=4 北京 2027-01-03 12:02 |
  id: wscn-20270103-03b7842e

## 2027-01-18 (T-38) 瑞典 — 瑞典世界经济论坛达沃斯年会（18日–22日）
- [-] keep 🤖   impact: low   direction: two_sided
  date: 2027-01-18   tz: CN   kind: other
  note:
  ai: 跳过 · low/two_sided · 达沃斯论坛属会议论坛，非系统性政策事件，对A股整体影响有限（deepseek-v4-pro，2026-12-03）
  src: wallstreetcn imp=4 北京 2027-01-18 00:00 |
  id: wscn-20270118-7236a547
