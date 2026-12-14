# 每日研究报告 2026-12-14

> 模型: deepseek-v4-pro（DeepSeek V4 Pro primary） · 184086+22770 tokens

## 市场概览

| 指数 | 收盘 | 涨跌幅 |
|------|------|--------|
| 上证指数 | 3632.59 | +0.10% |
| 深证成指 | 10748.88 | +0.60% |
| 创业板指 | 2322.64 | +0.25% |
| 科创50 | 1333.12 | -1.10% |

涨跌比: 3743涨 / 1672跌 / 5581总

**热门板块**: 乘用车(+4.16%), 焦炭Ⅱ(+3.01%), 基础建设(+2.81%), 房屋建设Ⅱ(+2.73%), 饰品(+2.69%)

**冷门板块**: 黑色家电(-2.66%), 国有大型银行Ⅱ(-1.66%), 旅游及景区(-1.36%), 玻璃玻纤(-1.28%), 半导体(-1.24%)

上涨3743/下跌1672，涨跌比2.24:1，上证+0.1%/深成+0.6%/创业板+0.25%三大指数齐涨，科创50-1.1%独跌，entry_regime=strong(全仓放行)。主线轮动：电力/电网设备今日领涨涨停潮(雨雪冰冻+公用事业价格改革+火电核电盈利修复,证券时报/21财经12-14)，消费(旅游/酒店/调味品)延续扩内需行情；半导体/银行/黑色家电回调。IV整体中性(均值0.49)，50ETF IV Rank14.6%偏complacent、创业板/科创板IV仍偏高。持仓行业对齐3/6(hot)。

## 未来事件窗口

_图例: 加粗日期=**A股影响日**（海外盘后公布的事件，影响日为下一A股交易日，公布日另行标注）；图标=方向（🔴利空风险 / 🔶双向不确定 / 🟢利好支撑），[冲击:高/中/低]=预估冲击强度——两者独立：🔴[冲击:低]=偏利空但幅度小_

**风险档: elevated** — 存在持续性高冲击风险源（背景风险，非临近事件）：单笔规模取谨慎档。注意：这不是停买信号——通过全部规则的标的仍应减量执行；持续性风险不得作为长期零部署的理由

- 🔴 **2026-12-14** (T-0) [冲击:中] 📊**结果已出·影响待落地** 12月11日：美国政府拨款到期日（公布日 2026-12-11）〔AI选入〕 — 北京时间 2026-12-11 00:00（华尔街见闻财经日历） 〔来源: 华尔街见闻财经日历 imp=4〕
- 🔶 **2026-12-15** (T-1) [冲击:中] 美国2026年迈阿密G20领导人峰会（12月14日–15日）（公布日 2026-12-14）〔AI选入〕 — 北京时间 2026-12-14 00:00（华尔街见闻财经日历） 〔来源: 华尔街见闻财经日历 imp=4〕
- 🔶 **2026-12-15** (T-1) [冲击:中] 中国11月规模以上工业增加值同比〔AI选入〕 — 北京时间 2026-12-15 10:00（华尔街见闻财经日历） 〔[来源](https://wallstreetcn.com/calendar/CN141330/overview)〕
- 🔶 **2026-12-15** (T-1) [冲击:中] 中国1至11月全国房地产开发投资〔AI选入〕 — 北京时间 2026-12-15 10:00（华尔街见闻财经日历） 〔[来源](https://wallstreetcn.com/calendar/CN161376/overview)〕
- 🔶 **2026-12-15** (T-1) [冲击:中] 中国11月社会消费品零售总额同比〔AI选入〕 — 北京时间 2026-12-15 10:00（华尔街见闻财经日历） 〔[来源](https://wallstreetcn.com/calendar/CN171405/overview)〕
- 🔶 **2026-12-17** (T-3) [冲击:中] 欧元区欧洲央行存款便利利率〔AI选入〕 — 北京时间 2026-12-17 21:15（华尔街见闻财经日历） 〔[来源](https://wallstreetcn.com/calendar/EA192060/overview)〕
- 🔶 **2026-12-18** (T-4) [冲击:中] 日本央行公布利率决议〔AI选入〕 — 北京时间 2026-12-18 12:02（华尔街见闻财经日历） 〔来源: 华尔街见闻财经日历 imp=4〕
- 🔴 **2026-12-18** (T-4) [冲击:低] CFFEX股指期货/期权交割日（第3周五） — 复测(n=48): 当日中证1000均值-0.33% vs 基线+0.03%(26/48收跌, ~1.5se)——偏弱但不显著, 观察项（复测: scripts/research/index_event_study.py --expiry-study） 〔来源: 公式推算(event_calendar.py:formulaic_events)〕
- 🔴 **2026-12-21** (T-7) [冲击:低] 美股月度OpEx（期权到期，GEX集中兑现）（公布日 2026-12-18） — 复测(n=48): 次日中证1000均值-0.18% vs 基线+0.03%——无显著效应, 仅作提示（复测: scripts/research/index_event_study.py --expiry-study） 〔来源: 公式推算(event_calendar.py:formulaic_events)〕
- 🔶 **2026-12-21** (T-7) [冲击:低] LPR报价 — 通常已被MLF预告；意外调降=政策信号事件 〔来源: 公式推算(event_calendar.py:formulaic_events)〕
- 🔴 **持续中** [冲击:高] 霍尔木兹海峡危机（美伊冲突） — 2/28美以对伊开战以来海峡断航；4月停火后7/7再度交火，南航道AIS过航归零（7/10）。油价与全球风险偏好的持续压力源——7月中旬A股动量池系统性崩塌与此同窗。观察：停火/协议进展、油轮通行恢复、再升级。 【2026-11-21 状态】仍未恢复：UKMTO 称截至11-18当周通行量较战前低约65%，当周6起油轮遇袭；美军对伊朗港口封锁持续，美伊经卡塔尔斡旋未达成协议。 【2026-12-02 状态】仍未恢复且再升级：AIS可见过航约6艘/日（战前约85）；美联社12-02称约三分之二的地区原油仍经美军护航的阿曼侧航道运出，但成本高、易受冲突升级冲击；11-30至12-01伊朗袭击扩大到拖船等辅助船只，布伦特约94美元。 〔来源: 新闻跟踪(多源); 南航道AIS过航数据见公开船讯平台; https://www.iranintl.com/en/202611215184 (UKMTO, 2026-11-21); https://www.unitedagainstnucleariran.com/analysis/iran-shipping-update-november-18-2026; https://wtop.com/world/2026/12/oil-is-still-flowing-from-the-mideast-but-the-situation-is-fragile-and-vulnerable-to-escalation (AP, 2026-12-02); https://hormuz.now/traffic〕

**已落地事件（近几日）** — 结果与市场反应见市场概览段（模型每次运行检索实际值）：

- 🔶 2026-12-11 中央经济工作会议（惯例12月中旬，日期待公布）（A股影响日 2026-12-11） 〔来源: 惯例推算(近年12/6-12/12开幕)〕
- 🔶 2026-12-10 美国11月CPI同比（A股影响日 2026-12-11） 〔[来源](https://wallstreetcn.com/calendar/US111017/overview)〕
- 🔴 2026-12-09 FOMC利率决议+点阵图（A股影响日 2026-12-10） 〔[来源](https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm)〕

> 实测基准: FOMC决议次日A股 — 过去15次中11次收跌，平均EW -0.81%（样本仅15次（本地价格库范围），供参考不构成概率）〔来源: 内部复测 scripts/base_rates.py:fomc_next_session_stats，本地价格库可重算〕

## Gamma敞口 (GEX)

**全面净正gamma**（净负gamma: 0/5；现价处剖面零轴下方: 5/5）— 全部标的做市净多gamma——对冲盘压制波动，倾向收敛/钉住。注意：现价虽均处行权价剖面put-gamma主导区（零轴下方），但整体净gamma为正——剖面位置是结构参考，不改变当前压制判读。

| 标的 | 净GEX | 状态 | 现价 | 剖面零轴 | 距离 | put墙/call墙 |
|------|-------|------|------|----------|------|--------------|
| 50ETF | 3.09e+08 | 净正gamma(压制倾向) | 2.863 | 2.897 | -1.19% | 2.849/2.898 |
| 300ETF | 1.56e+08 | 净正gamma(压制倾向) | 4.067 | 4.124 | -1.38% | 4.1/4.1 |
| 500ETF | 1.15e+08 | 净正gamma(压制倾向) | 6.567 | 6.937 | -5.34% | 6.5/6.5 |
| 科创50ETF | 5.1e+07 | 净正gamma(压制倾向) | 1.411 | 1.538 | -8.27% | 1.4/1.45 |
| 创业板ETF | 1.5e+08 | 净正gamma(压制倾向) | 2.34 | 2.436 | -3.93% | 2.3/2.4 |

〔来源: 期权实验室 http://47.94.238.128:8080/api/history/gex (自建后端, 每标的可复查)〕

## 宽基ETF份额（国家队代理）

截至 **2026-12-11** 收盘的份额。份额只因申购/赎回而变, 上升=资金净流入, 但不说明买方是谁。

| ETF | 份额(亿份) | 1日 | 5日 | 汇金占比 |
|-----|-----------|-----|-----|----------|
| 510050 上证50ETF华夏 | ⚠️ SSLError: HTTPSConnectionPool(host='query.sse.com.cn', port=443): Max retries exceeded with url: /commonQuery.do?sqlId=COMMON_SSE_ZQPZ_ETFZL_XXPL_ETFGM_SEARCH_L&STAT_DATE=2026-12-14&isPagination=true&pageHelp.pageSize=10000&pageHelp.pageNo=1&pageHelp.beginPage=1&pageHelp.cacheSize=1&pageHelp.endPage=1 (Caused by SSLError(SSLEOFError(8, '[SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (_ssl.c:1032)'))) | — | — | 86% |
| 510180 上证180ETF华安 | ⚠️ SSLError: HTTPSConnectionPool(host='query.sse.com.cn', port=443): Max retries exceeded with url: /commonQuery.do?sqlId=COMMON_SSE_ZQPZ_ETFZL_XXPL_ETFGM_SEARCH_L&STAT_DATE=2026-12-14&isPagination=true&pageHelp.pageSize=10000&pageHelp.pageNo=1&pageHelp.beginPage=1&pageHelp.cacheSize=1&pageHelp.endPage=1 (Caused by SSLError(SSLEOFError(8, '[SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (_ssl.c:1032)'))) | — | — | 92% |
| 510300 沪深300ETF华泰柏瑞 | ⚠️ SSLError: HTTPSConnectionPool(host='query.sse.com.cn', port=443): Max retries exceeded with url: /commonQuery.do?sqlId=COMMON_SSE_ZQPZ_ETFZL_XXPL_ETFGM_SEARCH_L&STAT_DATE=2026-12-14&isPagination=true&pageHelp.pageSize=10000&pageHelp.pageNo=1&pageHelp.beginPage=1&pageHelp.cacheSize=1&pageHelp.endPage=1 (Caused by SSLError(SSLEOFError(8, '[SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (_ssl.c:1032)'))) | — | — | 83% |
| 510310 沪深300ETF易方达 | ⚠️ SSLError: HTTPSConnectionPool(host='query.sse.com.cn', port=443): Max retries exceeded with url: /commonQuery.do?sqlId=COMMON_SSE_ZQPZ_ETFZL_XXPL_ETFGM_SEARCH_L&STAT_DATE=2026-12-14&isPagination=true&pageHelp.pageSize=10000&pageHelp.pageNo=1&pageHelp.beginPage=1&pageHelp.cacheSize=1&pageHelp.endPage=1 (Caused by SSLError(SSLEOFError(8, '[SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (_ssl.c:1032)'))) | — | — | 85% |
| 510330 沪深300ETF华夏 | ⚠️ SSLError: HTTPSConnectionPool(host='query.sse.com.cn', port=443): Max retries exceeded with url: /commonQuery.do?sqlId=COMMON_SSE_ZQPZ_ETFZL_XXPL_ETFGM_SEARCH_L&STAT_DATE=2026-12-14&isPagination=true&pageHelp.pageSize=10000&pageHelp.pageNo=1&pageHelp.beginPage=1&pageHelp.cacheSize=1&pageHelp.endPage=1 (Caused by SSLError(SSLEOFError(8, '[SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (_ssl.c:1032)'))) | — | — | 89% |
| 159919 沪深300ETF嘉实 | 213.15 | +0.06% | +0.12% | 87% |
| 510500 中证500ETF南方 | ⚠️ SSLError: HTTPSConnectionPool(host='query.sse.com.cn', port=443): Max retries exceeded with url: /commonQuery.do?sqlId=COMMON_SSE_ZQPZ_ETFZL_XXPL_ETFGM_SEARCH_L&STAT_DATE=2026-12-14&isPagination=true&pageHelp.pageSize=10000&pageHelp.pageNo=1&pageHelp.beginPage=1&pageHelp.cacheSize=1&pageHelp.endPage=1 (Caused by SSLError(SSLEOFError(8, '[SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (_ssl.c:1032)'))) | — | — | 75% |
| 512500 中证500ETF华夏 | ⚠️ SSLError: HTTPSConnectionPool(host='query.sse.com.cn', port=443): Max retries exceeded with url: /commonQuery.do?sqlId=COMMON_SSE_ZQPZ_ETFZL_XXPL_ETFGM_SEARCH_L&STAT_DATE=2026-12-14&isPagination=true&pageHelp.pageSize=10000&pageHelp.pageNo=1&pageHelp.beginPage=1&pageHelp.cacheSize=1&pageHelp.endPage=1 (Caused by SSLError(SSLEOFError(8, '[SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (_ssl.c:1032)'))) | — | — | 47% |
| 159922 中证500ETF嘉实 | 50.52 | +0.14% | +58.28% | 44% |
| 512100 中证1000ETF南方 | ⚠️ SSLError: HTTPSConnectionPool(host='query.sse.com.cn', port=443): Max retries exceeded with url: /commonQuery.do?sqlId=COMMON_SSE_ZQPZ_ETFZL_XXPL_ETFGM_SEARCH_L&STAT_DATE=2026-12-14&isPagination=true&pageHelp.pageSize=10000&pageHelp.pageNo=1&pageHelp.beginPage=1&pageHelp.cacheSize=1&pageHelp.endPage=1 (Caused by SSLError(SSLEOFError(8, '[SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (_ssl.c:1032)'))) | — | — | 86% |
| 560010 中证1000ETF广发 | ⚠️ SSLError: HTTPSConnectionPool(host='query.sse.com.cn', port=443): Max retries exceeded with url: /commonQuery.do?sqlId=COMMON_SSE_ZQPZ_ETFZL_XXPL_ETFGM_SEARCH_L&STAT_DATE=2026-12-14&isPagination=true&pageHelp.pageSize=10000&pageHelp.pageNo=1&pageHelp.beginPage=1&pageHelp.cacheSize=1&pageHelp.endPage=1 (Caused by SSLError(SSLEOFError(8, '[SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (_ssl.c:1032)'))) | — | — | 92% |
| 159845 中证1000ETF华夏 | 27.69 | +2.10% | -2.43% | 86% |
| 159915 创业板ETF易方达 | 620.27 | +3.93% | +6.04% | 54% |
| 588080 科创50ETF易方达 | ⚠️ SSLError: HTTPSConnectionPool(host='query.sse.com.cn', port=443): Max retries exceeded with url: /commonQuery.do?sqlId=COMMON_SSE_ZQPZ_ETFZL_XXPL_ETFGM_SEARCH_L&STAT_DATE=2026-12-14&isPagination=true&pageHelp.pageSize=10000&pageHelp.pageNo=1&pageHelp.beginPage=1&pageHelp.cacheSize=1&pageHelp.endPage=1 (Caused by SSLError(SSLEOFError(8, '[SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (_ssl.c:1032)'))) | — | — | 42% |

〔来源: 上交所/深交所每日ETF份额；汇金占比为 2025-12-31 各基金年报前十名持有人, 2026年中报起不再披露〕

## 策略池扫描

扫描 **77** 只策略池股票
(来源: cheesefortune_intersection)

## 今日开仓

### 1. 宝新能源 (000690) — BUY/moderate

- **入场价**: ¥5.79
- **止损**: ¥5.5
- **目标**: ¥6.5
- **RPS120**: 91.18%
- **板块**: 电力 (35/128 hot)

电力rank35/128(hot, ret5+6.02%)top30%且5日为正；RPS120=91.18处80-92甜点区；0风险因子；dist_ma5+0.7%/ma10+1.1%/ma20+1.7%均未追高；火电盈利修复+电价回升(证券时报12-14)+陆丰甲湖湾二期(2×1000MW)陆上工程基本完工(南方财经11-18)+Q3净利+38.6%；margin deleveraging(net5_repay_days 4)为减分项，降档moderate

### 2. 中国核电 (601985) — BUY/small

- **入场价**: ¥9.67
- **止损**: ¥9.19
- **目标**: ¥10.6
- **RPS120**: 91.04%
- **板块**: 电力 (35/128 hot)

电力rank35 hot、RPS120=91.04甜点区、dist_ma全负(贴MA下方未追高)；核电催化密集：江苏核电7号机组商运(12-01)+漳州5/6号机组落地(12-03)+与中广核战略合作(12-07,人民财讯)；风险：带息债务占投入资本67%偿债压力大、Q3净利-5.0%；IV代理50ETF=14.58%<15%减半至3%

## 跳过标的

1. **长江电力** (600900) (RPS 93.79%) — RPS120=93.79处92-95扩展区，但电力rank35非top10%、1风险因子、无>50%业绩催化——豁免条件不成立
2. **兴蓉环境** (000598) (RPS 92.25%) — RPS120=92.25扩展区且0风险豁免成立，但环境治理rank62/128非top30%——Rule 1一票否决
3. **瀚蓝环境** (600323) (RPS 92.83%) — RPS120=92.83扩展区，环境治理rank62非top10%、1风险、净利+29.85%<50%——无豁免
4. **中国国贸** (600007) (RPS 91.48%) — RPS120=91.48甜点区，但房地产开发rank91/128 cold——行业引力优先
5. **海康威视** (002415) (RPS 93.16%) — 计算机设备rank100/128 cold，sector gravity否决（个股RPS120=93.16再高也不买）
6. **陕西煤业** (601225) (RPS 93.42%) — 煤炭开采rank93/128 cold，无入场
7. **成都银行** (601838) (RPS 94.32%) — 城商行Ⅱ rank125/128 cold，银行板块遭资金切向消费/公用事业
8. **中国广核** (003816) (RPS 93.49%) — 重入举证不成立：12-02时间止损离场(-0.21%)，本次93.49扩展区+1风险无豁免，价位/形态/催化均无明显差异

## 今日研究结论

- 新开仓: 2只
- 平仓: 0只
- 跳过: 8只

### 新教训
- 电力板块今日在雨雪冰冻天气+中央经济工作会议'渐进稳妥推进公用事业价格改革'+火电/核电盈利修复三重催化下掀起涨停潮(证券时报/21财经 12-14)，成为防御板块中兼具动量与催化的进攻方向——公用事业从'避险'转'进攻'（signal、sector、timing）
- RPS>95%封顶再次过滤掉策略池绝大多数候选：77只中仅宝新能源(RPS120=91.18)、中国核电(91.04)落入80-92甜点区且所在行业(电力rank35)进入top30%——动量极致拥挤于高位股，可买标的稀缺时应聚焦而非放宽门槛（observation、entry-filter）
- 黑色家电4个交易日从hot(12-10 rank7)滑落至cold(今日rank104)、航运港口(青岛港)同步从hot跌至rank114 cold——持仓行业热度可快速消退，5日动量排名的急速下滑是资金撤离的前兆，需紧盯cold_days≥3机械卖线（observation、exit-rule、sector）
