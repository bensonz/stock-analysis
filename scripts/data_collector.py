#!/usr/bin/env python3
"""
Data Collector — All data fetching for the daily pipeline.

Functions:
- fetch_strategy_pool()      — CheeseForTune API strategy stock list
- batch_enrich(stocks)       — Enrich stocks in RPS 75-95% zone
- fetch_market_overview()    — AkShare indices + breadth + sectors
- fetch_position_prices()    — Current prices for active positions
- fetch_missed_opportunity_prices() — Prices for past recommendations

All functions return dicts, handle errors gracefully, never crash.
"""

import json
import os
import re
import sqlite3
import sys
import time
import urllib.request
import ssl
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional

PROJECT_ROOT = Path(__file__).parent.parent
DATA_DIR = PROJECT_ROOT / "data"
CRAWL_DIR = DATA_DIR / "crawl"
MARKET_DIR = DATA_DIR / "market"
PRICES_DIR = DATA_DIR / "prices"
PRICEDB_DIR = DATA_DIR / "pricedb"
DEFAULT_PRICEDB_PATH = PRICEDB_DIR / "ashare_prices.db"
WATCHLIST_DIR = PROJECT_ROOT / "watchlist"

DEFAULT_STRATEGY_ID = os.getenv("CHEESE_STRATEGY_ID", "407228")
LOCAL_STRATEGY_ID = f"{DEFAULT_STRATEGY_ID}-local-ma-rps"
LOCAL_RISK_EXCLUDE_KEYWORDS = tuple(filter(None, [
    keyword.strip() for keyword in os.getenv(
        "LOCAL_RISK_EXCLUDE_KEYWORDS",
        "ST,*ST,退市,立案,处罚,诉讼,造假,违约,减持,解禁,质押",
    ).split(",")
]))

for d in [CRAWL_DIR, MARKET_DIR, PRICES_DIR]:
    d.mkdir(parents=True, exist_ok=True)

# Import CheeseForTune client (same directory)
sys.path.insert(0, str(Path(__file__).parent))
from cheesefortune_client import CheeseFortuneClient, normalize_code
from pricedb import is_session_open
from run_paths import list_runs_sorted


def fetch_strategy_pool(strategy_id: str = DEFAULT_STRATEGY_ID) -> dict:
    """Fetch strategy stock list from CheeseForTune API.

    Tries the API endpoint first. If that fails, falls back to loading
    the most recent crawl file from data/crawl/.

    Returns:
        {
            "source": "api" | "crawl_file",
            "strategy_id": str,
            "total_stocks": int,
            "stocks": [{"code": str, "name": str, "rps120": float, ...}],
            "error": str | None
        }
    """
    # Try API endpoint for strategy stock list
    try:
        stocks = _fetch_strategy_api(strategy_id)
        if stocks:
            return {
                "source": "api",
                "strategy_id": strategy_id,
                "date": datetime.now().strftime("%Y-%m-%d"),
                "total_stocks": len(stocks),
                "stocks": stocks,
                "error": None,
            }
    except Exception as e:
        print(f"  Strategy API failed: {e}", file=sys.stderr)

    # Fallback: load most recent crawl file
    try:
        crawl_files = sorted(CRAWL_DIR.glob("*.json"), reverse=True)
        if crawl_files:
            data = json.loads(crawl_files[0].read_text(encoding="utf-8"))
            stocks = data.get("stocks", [])
            return {
                "source": f"crawl_file:{crawl_files[0].name}",
                "strategy_id": strategy_id,
                "date": data.get("date"),
                "total_stocks": len(stocks),
                "stocks": stocks,
                "error": None,
            }
    except Exception as e:
        print(f"  Crawl file fallback failed: {e}", file=sys.stderr)

    return {
        "source": "none",
        "strategy_id": strategy_id,
        "date": None,
        "total_stocks": 0,
        "stocks": [],
        "error": "Could not fetch strategy pool from API or crawl files",
    }


def _fallback_to_remote_strategy(
    remote: dict,
    latest_date: str | None,
    debug: dict,
    reason: str,
) -> dict | None:
    """Return a remote strategy fallback result when available."""
    remote_stocks = remote.get("stocks", []) or []
    if not remote_stocks:
        debug["fallback"] = {
            "used": False,
            "reason": reason,
            "remote_source": remote.get("source"),
            "remote_total_stocks": 0,
        }
        return None

    remote_source = remote.get("source", "remote")
    debug["fallback"] = {
        "used": True,
        "reason": reason,
        "remote_source": remote_source,
        "remote_total_stocks": len(remote_stocks),
    }
    debug["final_source"] = f"{remote_source}+fallback"
    debug["final_total_stocks"] = len(remote_stocks)

    return {
        "source": f"{remote_source}+fallback",
        "strategy_id": remote.get("strategy_id", DEFAULT_STRATEGY_ID),
        "date": remote.get("date") or latest_date,
        "total_stocks": len(remote_stocks),
        "stocks": remote_stocks,
        "error": remote.get("error"),
        "debug": debug,
    }


def _build_relaxed_local_strategy_pool(
    screened: list[dict],
    summary_by_code: dict[str, dict],
    snapshots: dict[str, dict],
    latest_date: str,
    drop_reasons: dict[str, list[str]],
) -> list[dict]:
    """Build a fallback pool from locally screened candidates when strict filters remove everything."""
    relaxed = []
    for base in screened:
        code = base["code"]
        summary = summary_by_code.get(code, {})
        snapshot = snapshots.get(code, {})
        highlights = summary.get("highlights") or []
        risks = summary.get("risks") or []

        stock = {
            "code": code,
            "code_full": normalize_code(code),
            "name": summary.get("name") or base.get("name") or code,
            "date": latest_date,
            "price": snapshot.get("price"),
            "change_pct": snapshot.get("change_pct"),
            "market_cap": None,
            "pe": summary.get("pe"),
            "pb": summary.get("pb"),
            "ps_ttm": summary.get("ps_ttm"),
            "pcf_ttm": summary.get("pcf_ttm"),
            "valuation_percentile": summary.get("valuation_percentile"),
            "score_company": summary.get("score_company"),
            "score_trend": summary.get("score_trend"),
            "score_value": summary.get("score_value"),
            "highlights_count": len(highlights),
            "risks_count": len(risks),
            "highlights": highlights,
            "risks": risks,
            "events": summary.get("events") or [],
            "industries": summary.get("industries") or [],
            "concepts": summary.get("concepts") or [],
            "revenue_yoy": summary.get("revenue_yoy"),
            "net_profit_yoy": summary.get("net_profit_yoy"),
            "gross_margin": summary.get("gross_margin"),
            "rps20": base.get("rps20"),
            "rps60": base.get("rps60"),
            "rps120": base.get("rps120"),
            "rps250": base.get("rps250"),
            "ma10": base.get("ma10"),
            "ma20": base.get("ma20"),
            "ma120": base.get("ma120"),
            "ma250": base.get("ma250"),
            "strict_filter_reasons": drop_reasons.get(code, []),
        }

        market_cap = _compute_market_cap(snapshot.get("price"), summary.get("total_shares"))
        if market_cap is not None:
            stock["market_cap"] = round(market_cap, 2)

        relaxed.append(stock)

    relaxed.sort(key=lambda item: (item.get("rps120", 0), item.get("rps250", 0), item.get("rps60", 0)), reverse=True)
    return relaxed


# Uniform RPS momentum gate: rps60/rps120/rps250 must ALL clear this floor.
# See agents/ANALYST.md. Kept uniform at 80 (was rps120/rps250>=85, rps60>=70) so a
# name strong on two timeframes but marginal on the third isn't discarded on a
# technicality, while still requiring genuine strength on every horizon.
RPS_GATE_MIN = 80


def passes_rps_gate(rps60, rps120, rps250, gate_min: float = RPS_GATE_MIN) -> bool:
    """True iff all three RPS timeframes clear the uniform momentum floor."""
    if rps60 is None or rps120 is None or rps250 is None:
        return False
    return rps60 >= gate_min and rps120 >= gate_min and rps250 >= gate_min


def fetch_strategy_pool_local(db_path: str = None) -> dict:
    """Fetch strategy candidates using the local price DB + CheeseForTune filters.

    Falls back to the remote CheeseForTune strategy pool if the local DB is
    missing, stale, or local computation fails.
    """
    db_file = Path(db_path) if db_path else DEFAULT_PRICEDB_PATH
    if not db_file.exists():
        print("  Local pricedb missing — falling back to CheeseForTune strategy", file=sys.stderr)
        return fetch_strategy_pool()

    try:
        from rps_calculator import compute_ma_alignment, compute_ma_rps

        with sqlite3.connect(str(db_file)) as conn:
            latest_row = conn.execute("SELECT MAX(date) FROM daily_prices").fetchone()
            latest_date = latest_row[0] if latest_row and latest_row[0] else None
            if not latest_date:
                raise RuntimeError("local pricedb has no daily_prices rows")

            latest_dt = datetime.strptime(latest_date, "%Y-%m-%d").date()
            # Stale = older than the last *settled* trading session. Mid-session
            # today's bar is intentionally not written (it would be intraday), so
            # the expected latest is the last closed session, not today. Weekends
            # and holidays are fine; staleness only matters on trading days.
            from pricedb import last_settled_trading_day  # local import to avoid cycle at module load
            latest_trading_day = last_settled_trading_day()
            if latest_dt < latest_trading_day:
                raise RuntimeError(
                    f"local pricedb is stale: latest={latest_date}, "
                    f"expected ≥ {latest_trading_day.isoformat()}"
                )

            stock_meta = {
                row[0]: {"name": row[1], "exchange": row[2]}
                for row in conn.execute("SELECT code, name, exchange FROM stocks")
            }

        debug = {
            "mode": "local_pricedb",
            "db_path": str(db_file),
            "latest_date": latest_date,
            "stage_counts": {},
            "drop_counts": {},
            "remote_strategy": {},
            "fallback": {"used": False},
        }

        rps_by_code = compute_ma_rps(str(db_file), latest_date)
        alignment_by_code = compute_ma_alignment(str(db_file), latest_date)
        debug["stage_counts"]["rps_universe"] = len(rps_by_code)
        debug["stage_counts"]["alignment_universe"] = len(alignment_by_code)

        screened = []
        missing_metrics = 0
        threshold_or_alignment = 0
        for code, rps in rps_by_code.items():
            rps60 = rps.get("rps60")
            rps120 = rps.get("rps120")
            rps250 = rps.get("rps250")
            alignment = alignment_by_code.get(code)
            if rps60 is None or rps120 is None or rps250 is None or not alignment:
                missing_metrics += 1
                continue
            if not passes_rps_gate(rps60, rps120, rps250) or not alignment.get("aligned"):
                threshold_or_alignment += 1
                continue

            meta = stock_meta.get(code, {})
            screened.append({
                "code": code,
                "code_full": normalize_code(code),
                "name": meta.get("name", code),
                "exchange": meta.get("exchange"),
                "rps20": rps.get("rps20"),
                "rps60": rps60,
                "rps120": rps120,
                "rps250": rps250,
                "ma10": rps.get("ma10_today"),
                "ma20": round(alignment["ma20"], 4),
                "ma120": round(alignment["ma120"], 4),
                "ma250": round(alignment["ma250"], 4),
                "price_date": latest_date,
            })

        debug["drop_counts"]["missing_metrics"] = missing_metrics
        debug["drop_counts"]["threshold_or_alignment"] = threshold_or_alignment
        debug["stage_counts"]["after_rps_alignment"] = len(screened)
        screened.sort(key=lambda item: (item["rps120"], item["rps250"], item["rps60"]), reverse=True)
        remote = fetch_strategy_pool()
        debug["remote_strategy"] = {
            "source": remote.get("source"),
            "date": remote.get("date"),
            "total_stocks": remote.get("total_stocks", 0),
            "error": remote.get("error"),
        }

        if not screened:
            fallback = _fallback_to_remote_strategy(
                remote,
                latest_date,
                debug,
                reason="local_rps_alignment_yielded_zero_candidates",
            )
            if fallback:
                return fallback
            debug["final_source"] = "local_pricedb"
            debug["final_total_stocks"] = 0
            return {
                "source": "local_pricedb",
                "strategy_id": LOCAL_STRATEGY_ID,
                "date": latest_date,
                "total_stocks": 0,
                "stocks": [],
                "error": None,
                "debug": debug,
            }

        enriched_rows = batch_enrich(screened)
        if not enriched_rows:
            raise RuntimeError("CheeseForTune enrichment returned no results")

        debug["stage_counts"]["after_enrichment"] = len(enriched_rows)
        snapshots = _load_price_snapshots(str(db_file), [stock["code"] for stock in screened], latest_date)
        screened_map = {stock["code"]: stock for stock in screened}
        summary_by_code = {}
        drop_reasons: dict[str, list[str]] = {}
        final_stocks = []
        drop_counts = {
            "summary_error": 0,
            "missing_base": 0,
            "st_name": 0,
            "weak_highlights_or_risks": 0,
            "excluded_risk": 0,
            "market_cap": 0,
        }

        for summary in enriched_rows:
            if not isinstance(summary, dict) or summary.get("error"):
                drop_counts["summary_error"] += 1
                continue

            code = str(summary.get("code", "")).split(".")[0]
            summary_by_code[code] = summary
            base = screened_map.get(code)
            if not base:
                drop_counts["missing_base"] += 1
                continue

            name = summary.get("name") or base.get("name") or code
            reasons = drop_reasons.setdefault(code, [])
            if _is_st_stock(name):
                drop_counts["st_name"] += 1
                reasons.append("st_name")
                continue

            highlights = summary.get("highlights") or []
            risks = summary.get("risks") or []
            highlights_count = len(highlights)
            risks_count = len(risks)
            if highlights_count < 4 or risks_count > 5:
                drop_counts["weak_highlights_or_risks"] += 1
                reasons.append(f"weak_highlights_or_risks(highlights={highlights_count},risks={risks_count})")
                continue
            if _has_excluded_risk(risks):
                drop_counts["excluded_risk"] += 1
                reasons.append("excluded_risk")
                continue

            price_snapshot = snapshots.get(code, {})
            price = price_snapshot.get("price")
            market_cap = _compute_market_cap(price, summary.get("total_shares"))
            if market_cap is None or not (20 <= market_cap <= 810):
                drop_counts["market_cap"] += 1
                reasons.append(f"market_cap={market_cap}")
                continue

            stock = {
                "code": code,
                "code_full": normalize_code(code),
                "name": name,
                "date": latest_date,
                "price": price,
                "change_pct": price_snapshot.get("change_pct"),
                "market_cap": round(market_cap, 2),
                "pe": summary.get("pe"),
                "pb": summary.get("pb"),
                "ps_ttm": summary.get("ps_ttm"),
                "pcf_ttm": summary.get("pcf_ttm"),
                "valuation_percentile": summary.get("valuation_percentile"),
                "score_company": summary.get("score_company"),
                "score_trend": summary.get("score_trend"),
                "score_value": summary.get("score_value"),
                "highlights_count": highlights_count,
                "risks_count": risks_count,
                "highlights": highlights,
                "risks": risks,
                "events": summary.get("events") or [],
                "industries": summary.get("industries") or [],
                "concepts": summary.get("concepts") or [],
                "revenue_yoy": summary.get("revenue_yoy"),
                "net_profit_yoy": summary.get("net_profit_yoy"),
                "gross_margin": summary.get("gross_margin"),
                "rps20": base.get("rps20"),
                "rps60": base.get("rps60"),
                "rps120": base.get("rps120"),
                "rps250": base.get("rps250"),
                "ma10": base.get("ma10"),
                "ma20": base.get("ma20"),
                "ma120": base.get("ma120"),
                "ma250": base.get("ma250"),
            }
            final_stocks.append(stock)

        debug["drop_counts"].update(drop_counts)
        debug["stage_counts"]["after_local_filters"] = len(final_stocks)
        final_stocks.sort(key=lambda item: (item.get("rps120", 0), item.get("rps250", 0)), reverse=True)

        remote_codes = {str(s.get("code", "")).split(".")[0] for s in remote.get("stocks", [])}
        debug["stage_counts"]["after_cross_check"] = len(final_stocks)
        if remote_codes and final_stocks:
            before = len(final_stocks)
            final_stocks = [s for s in final_stocks if s["code"] in remote_codes]
            dropped = before - len(final_stocks)
            debug["drop_counts"]["cross_check_removed"] = dropped
            debug["stage_counts"]["after_cross_check"] = len(final_stocks)
            if dropped:
                print(f"    → {dropped} stocks filtered out (not in CheeseForTune strategy)", file=sys.stderr)

        if not final_stocks:
            relaxed = _build_relaxed_local_strategy_pool(
                screened,
                summary_by_code,
                snapshots,
                latest_date,
                drop_reasons,
            )
            if relaxed:
                debug["fallback"] = {
                    "used": True,
                    "reason": "strict_local_filters_yielded_zero_candidates",
                    "remote_source": remote.get("source"),
                    "remote_total_stocks": remote.get("total_stocks", 0),
                }
                debug["stage_counts"]["after_relaxed_fallback"] = len(relaxed)
                debug["final_source"] = "local_pricedb_relaxed"
                debug["final_total_stocks"] = len(relaxed)
                return {
                    "source": "local_pricedb_relaxed",
                    "strategy_id": LOCAL_STRATEGY_ID,
                    "date": latest_date,
                    "total_stocks": len(relaxed),
                    "stocks": relaxed,
                    "error": None,
                    "debug": debug,
                }

            fallback = _fallback_to_remote_strategy(
                remote,
                latest_date,
                debug,
                reason="local_post_enrichment_filters_yielded_zero_candidates",
            )
            if fallback:
                return fallback

        debug["final_source"] = "local_pricedb+cf_cross"
        debug["final_total_stocks"] = len(final_stocks)
        return {
            "source": "local_pricedb+cf_cross",
            "strategy_id": LOCAL_STRATEGY_ID,
            "date": latest_date,
            "total_stocks": len(final_stocks),
            "stocks": final_stocks,
            "error": None,
            "debug": debug,
        }
    except Exception as e:
        print(f"  Local pricedb strategy failed: {e}", file=sys.stderr)
        return fetch_strategy_pool()


def _load_price_snapshots(db_path: str, codes: list[str], date: str) -> dict:
    """Load latest and previous close for a set of codes on or before date."""
    if not codes:
        return {}

    placeholders = ",".join(["?"] * len(codes))
    query = f"""
        WITH ranked AS (
            SELECT
                code,
                date,
                close,
                ROW_NUMBER() OVER (PARTITION BY code ORDER BY date DESC) AS rn
            FROM daily_prices
            WHERE date <= ? AND code IN ({placeholders})
        )
        SELECT code, date, close, rn
        FROM ranked
        WHERE rn <= 2
        ORDER BY code, rn
    """
    snapshots: dict[str, dict] = {}
    with sqlite3.connect(db_path) as conn:
        rows = conn.execute(query, [date] + list(codes)).fetchall()

    for code, price_date, close, rn in rows:
        if close is None:
            continue
        snap = snapshots.setdefault(code, {"price_date": price_date})
        if rn == 1:
            snap["price"] = float(close)
            snap["price_date"] = price_date
        elif rn == 2:
            prev_close = float(close)
            snap["prev_close"] = prev_close
            latest = snap.get("price")
            if latest not in (None, 0):
                snap["change_pct"] = round((latest - prev_close) / prev_close * 100, 2) if prev_close else None
    return snapshots


def _compute_market_cap(price: float | None, total_shares: float | None) -> float | None:
    """Compute market cap in 亿元 from latest price and total shares."""
    if price in (None, 0) or total_shares in (None, 0):
        return None
    try:
        return float(price) * float(total_shares) / 100_000_000
    except (TypeError, ValueError):
        return None


def _has_excluded_risk(risks: list[dict]) -> bool:
    """Return True when a risk tag/text contains a configured exclude keyword."""
    for risk in risks:
        tag = str(risk.get("tag", "")).strip().lower()
        text = str(risk.get("text", "")).strip().lower()
        for keyword in LOCAL_RISK_EXCLUDE_KEYWORDS:
            needle = keyword.lower()
            if needle and (needle in tag or needle in text):
                return True
    return False


def _is_st_stock(name: str) -> bool:
    """Detect ST / *ST names conservatively."""
    if not name:
        return False
    normalized = str(name).strip().upper()
    return normalized.startswith("ST") or normalized.startswith("*ST") or " ST" in normalized


def _fetch_strategy_api(strategy_id: str) -> Optional[list[dict]]:
    """Try to fetch strategy stock list from CheeseForTune API.

    Uses /api/v2/userSelectStrategy/info/{strategyId}.
    Returns array of arrays: [code.exchange, name, source_date, highlights, mcap, pe, risks, rps120, rps250, rps20, rps60]
    """
    client = CheeseFortuneClient()
    url = f"{client.BASE_URL}/api/v2/userSelectStrategy/info/{strategy_id}"
    try:
        result = client._request(url)
        if result.get("code") == "000" and result.get("datas"):
            datas = result["datas"]
            raw_list = datas.get("list", []) if isinstance(datas, dict) else datas
            if isinstance(raw_list, list) and len(raw_list) > 0:
                # Each item is an array: [code.exchange, name, source_date, highlights, mcap, pe, risks, rps120, rps250, rps20, rps60]
                return _parse_strategy_array(raw_list)
    except Exception:
        pass

    return None


def _parse_strategy_array(raw: list) -> list[dict]:
    """Parse strategy API response (array of arrays) into normalized stock dicts.
    
    Each item: [code.exchange, name, source_date, highlights, mcap, pe, risks, rps120, rps250, rps20, rps60]
    Example: ["002270.SZ", "华明装备", "2026/03/02", 7, 320.22, 10.1, 1, 93.96, 91.02, 72.81, 86.31]
    """
    stocks = []
    for item in raw:
        if not isinstance(item, list) or len(item) < 2:
            continue
        code_full = str(item[0])  # e.g. "002270.SZ"
        code = code_full.split(".")[0]
        stock: dict = {
            "code": code,
            "code_full": code_full,
            "name": item[1] if len(item) > 1 else "",
            "source_date": item[2] if len(item) > 2 else "",
            "highlights_count": item[3] if len(item) > 3 else 0,
            "market_cap": item[4] if len(item) > 4 else None,
            "pe": item[5] if len(item) > 5 else None,
            "risks_count": item[6] if len(item) > 6 else 0,
        }
        # RPS values (indices 7-10)
        if len(item) > 7 and item[7] is not None:
            stock["rps120"] = float(item[7])
        if len(item) > 8 and item[8] is not None:
            stock["rps250"] = float(item[8])
        if len(item) > 9 and item[9] is not None:
            stock["rps20"] = float(item[9])
        if len(item) > 10 and item[10] is not None:
            stock["rps60"] = float(item[10])
        stocks.append(stock)
    return stocks


def _parse_strategy_stocks(raw: list) -> list[dict]:
    """Parse raw API response (dict items) into normalized stock dicts."""
    stocks = []
    for item in raw:
        stock = {
            "code": str(item.get("code", item.get("stockCode", ""))).split(".")[0],
            "name": item.get("name", item.get("stockName", "")),
        }
        # RPS fields (try various key names)
        for rps_key in ["rps120", "rps_120", "RPS120"]:
            if rps_key in item:
                stock["rps120"] = float(item[rps_key])
                break
        for rps_key in ["rps250", "rps_250", "RPS250"]:
            if rps_key in item:
                stock["rps250"] = float(item[rps_key])
                break
        for rps_key in ["rps20", "rps_20", "RPS20"]:
            if rps_key in item:
                stock["rps20"] = float(item[rps_key])
                break
        for rps_key in ["rps60", "rps_60", "RPS60"]:
            if rps_key in item:
                stock["rps60"] = float(item[rps_key])
                break

        # Price / change
        if "price" in item:
            stock["price"] = float(item["price"])
        if "change_pct" in item or "changePct" in item:
            stock["change_pct"] = float(item.get("change_pct", item.get("changePct", 0)))
        if "mcap" in item or "market_cap" in item:
            stock["market_cap"] = item.get("mcap", item.get("market_cap"))
        if "added" in item:
            stock["added"] = item["added"]
        if "date" in item:
            stock["source_date"] = item["date"]
        if "highlights" in item:
            stock["highlights"] = item["highlights"]
        if "risks" in item:
            stock["risks"] = item["risks"]

        stocks.append(stock)
    return stocks


def batch_enrich(stocks: list[dict], max_workers: int = 8) -> list[dict]:
    """Enrich stocks in RPS 75-95% zone using CheeseForTune API.

    Runs concurrent workers (each with its own client instance) to
    parallelize fetching. The server handles concurrent connections fine;
    rate limiting only triggers on rapid sequential calls from one client.

    Args:
        stocks: List of stock dicts with at least "code" key.
        max_workers: Number of concurrent fetchers (default 8).

    Returns:
        List of enriched stock summary dicts.
    """
    if not stocks:
        return []

    codes = [normalize_code(s["code"]) for s in stocks]

    def _fetch_one(i_code):
        i, code = i_code
        print(f"  [{i+1}/{len(codes)}] Fetching {code}...", file=sys.stderr)
        try:
            client = CheeseFortuneClient()
            client.MIN_REQUEST_INTERVAL = 0.3
            return client.get_stock_summary(code)
        except Exception as e:
            return {"code": code, "error": str(e)}

    try:
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            results = list(executor.map(_fetch_one, enumerate(codes)))
        return results
    except Exception as e:
        print(f"  Batch enrich error: {e}", file=sys.stderr)
        return [{"code": c, "error": str(e)} for c in codes]


def fetch_ma_data(stocks: list[dict]) -> dict:
    """MA5/10/20 from settled bars, extension measured against the LIVE price.

    The two prices do different jobs and must come from different places:

    - **The moving averages** come from the price DB, which deliberately holds
      only *settled* sessions. An unsettled intraday bar must never enter a
      moving average.
    - **The distance from those averages** is the anti-chasing test (Rule 2b),
      and it is only meaningful against the price we would actually pay. Until
      2026-08-20 it used the DB's newest close as the numerator, i.e. the
      PREVIOUS session's close while the market was open.

    What that cost, 2026-08-20 noon: 成都先导 688222 had gapped +8% at the open
    and was +13% by 11:35. Screened against the previous close it read
    dist_ma20 = +8.1%, comfortably inside Rule 2b's 12% cap, and the model
    wrote "MA距离全部合规" in good faith. Against the real price it was
    **+19.6%** — a 7.6-point violation. Screening and execution were looking at
    two different prices; only a separate limit-band bug stopped the buy.

    On live-fetch failure the candidate is **rejected, with the reason logged**
    (`screenable=False`, `screen_error=...`) rather than silently falling back
    to the stale close. Refusing to judge is honest; judging on a price that no
    longer exists is not.

    Args:
        stocks: List of stock dicts with "code" or "code_full" keys.

    Returns:
        Dict of {code: {price, price_source, screenable, ma5, ma10, ma20,
                        dist_ma5_pct, dist_ma10_pct, dist_ma20_pct, ...}}
    """
    results = {}
    db_path = DEFAULT_PRICEDB_PATH
    if not db_path.exists():
        print("  MA data: local pricedb not found, skipping", file=sys.stderr)
        return results

    # Live quotes for the whole pool, batched. Same Sina path the position
    # marker uses — the price is trusted enough to spend money at, so it is
    # trusted enough to screen with.
    live = {}
    live_err = None
    try:
        live = _fetch_position_prices_sina(stocks) or {}
    except Exception as e:
        live_err = f"{type(e).__name__}: {e}"
        print(f"  MA data: live quote fetch failed ({live_err}) — "
              f"candidates will be rejected, not screened on stale closes",
              file=sys.stderr)

    try:
        import price_adjust

        conn = sqlite3.connect(str(db_path))
        price_adjust.ensure_adj_schema(conn)
        for stock in stocks:
            code = str(stock.get("code", "")).split(".")[0]
            if not code:
                continue
            # raw close for display + factor for dividend/split-corrected MAs
            rows = conn.execute(
                f"SELECT d.close, {price_adjust.factor_sql()}, d.date FROM daily_prices d"
                f"{price_adjust.adj_join_sql()} "
                "WHERE d.code = ? ORDER BY d.date DESC LIMIT 20",
                (code,),
            ).fetchall()
            if len(rows) < 5:
                continue

            prev_close = rows[0][0]                   # newest SETTLED close
            f0 = float(rows[0][1]) or 1.0
            # adjusted series normalized to today's scale: close_i * f_i / f_0
            closes = [float(r[0]) * float(r[1]) / f0 for r in rows]

            ma5 = sum(closes[:5]) / 5
            ma10 = sum(closes[:10]) / 10 if len(closes) >= 10 else None
            ma20 = sum(closes[:20]) / 20 if len(closes) >= 20 else None

            # Extension is measured against what we would actually pay.
            quote = live.get(code) or {}
            live_px = quote.get("price")
            if isinstance(live_px, (int, float)) and live_px > 0:
                latest, source, screenable, err = float(live_px), "live", True, None
            else:
                latest, source, screenable = prev_close, "prev_close", False
                err = quote.get("error") or live_err or "no live quote returned"

            entry = {
                "code": code,
                "price": latest,
                "price_source": source,
                "screenable": screenable,
                "prev_close": prev_close,
                "ma5": round(ma5, 2),
                "ma10": round(ma10, 2) if ma10 else None,
                "ma20": round(ma20, 2) if ma20 else None,
                "dist_ma5_pct": round((latest - ma5) / ma5 * 100, 1),
                "dist_ma10_pct": round((latest - ma10) / ma10 * 100, 1) if ma10 else None,
                "dist_ma20_pct": round((latest - ma20) / ma20 * 100, 1) if ma20 else None,
            }
            if not screenable:
                # Keep the numbers visible for forensics, but they are computed
                # from a stale price and must not be treated as a pass.
                entry["screen_error"] = str(err)[:200]
                entry["dist_basis_note"] = (
                    f"distances computed from the {rows[0][2]} close {prev_close} "
                    f"— live quote unavailable, candidate rejected")
            results[code] = entry
        conn.close()
    except Exception as e:
        print(f"  MA data fetch error: {e}", file=sys.stderr)

    return results


_SINA_INDEX_CODES = {
    "sh000001": "上证指数",
    "sz399001": "深证成指",
    "sz399006": "创业板指",
    "sh000688": "科创50",
}


def _parse_sina_index_quotes(text: str) -> dict:
    """Parse sina's FULL-format index quotes into {name: {code, close, change_pct, date}}.

    Full format: name,open,prev_close,price,high,low,...,date(30),time(31). The
    short `s_` format used until 2026-09-28 carried no date, so every quote was
    stamped with the clock — a holiday run recorded the prior session's close
    under the holiday's date.
    """
    import re

    indices = {}
    for line in text.strip().split("\n"):
        m = re.match(r'var hq_str_(\w+)="(.*?)";', line.strip())
        if not m or m.group(1) not in _SINA_INDEX_CODES:
            continue
        parts = m.group(2).split(",")
        if len(parts) < 31:
            continue
        try:
            prev_close, price = float(parts[2]), float(parts[3])
        except ValueError:
            continue
        indices[_SINA_INDEX_CODES[m.group(1)]] = {
            "code": m.group(1),
            "close": round(price, 3),
            "change_pct": round((price - prev_close) / prev_close * 100, 2) if prev_close else 0.0,
            "date": parts[30],
        }
    return indices


def _fetch_indices_sina() -> dict:
    """Fetch real-time index data from Sina Finance API.

    Sina's hq.sinajs.cn is reliable and not blocked by Surge/Clash proxies
    (unlike Eastmoney push2 servers whose DNS gets hijacked to 198.18.x.x).

    Returns dict of {name: {code, close, change_pct, date}} or empty on failure.
    """
    import requests as _req

    try:
        url = f"https://hq.sinajs.cn/list={','.join(_SINA_INDEX_CODES)}"
        s = _req.Session()
        s.trust_env = False  # Skip system proxy
        r = s.get(url, headers={"Referer": "https://finance.sina.com.cn"}, timeout=10)
        r.raise_for_status()
        r.encoding = "gbk"
        return _parse_sina_index_quotes(r.text)
    except Exception as e:
        print(f"  Sina index fetch failed: {e}", file=sys.stderr)
        return {}


def _fetch_indices_ifind() -> dict:
    """Index quotes from iFinD. Same {name: {code, close, change_pct, date}} shape."""
    try:
        import ifind_client
    except ImportError:
        return {}
    if not ifind_client.is_available():
        return {}

    wanted = {
        "000001.SH": ("上证指数", "sh000001"),
        "399001.SZ": ("深证成指", "sz399001"),
        "399006.SZ": ("创业板指", "sz399006"),
        "000688.SH": ("科创50", "sh000688"),
    }
    try:
        tables = ifind_client.get_client().real_time(
            list(wanted), "latest,preClose")
    except Exception as e:
        print(f"  iFinD index fetch failed: {e}", file=sys.stderr)
        return {}

    today_str = datetime.now().strftime("%Y-%m-%d")
    indices = {}
    for table in tables:
        entry = wanted.get(table.get("thscode"))
        if not entry:
            continue
        name, our_code = entry
        cols = table.get("table") or {}
        latest = (cols.get("latest") or [None])[0]
        prev = (cols.get("preClose") or [None])[0]
        if latest is None:
            continue
        stamps = table.get("time") or []
        indices[name] = {
            "code": our_code,
            "close": round(float(latest), 3),
            "change_pct": (round((latest - prev) / prev * 100, 2) if prev else 0.0),
            "date": (str(stamps[0])[:10] if stamps else today_str),
        }
    return indices


def _ifind_universe_changes(date: str | None = None) -> tuple[dict, str] | None:
    """{code: changeRatio} for the whole A-share universe, plus the date used.

    One request set (~2.4s) replaces sina's 65-page pagination. Both breadth and
    sector aggregation read from this, so they can never disagree with each
    other the way two independent scrapes can.
    """
    try:
        import ifind_client
    except ImportError:
        return None
    if not ifind_client.is_available():
        return None

    db_path = str(PROJECT_ROOT / "data" / "pricedb" / "ashare_prices.db")
    if not Path(db_path).exists():
        return None
    try:
        conn = sqlite3.connect(db_path)
        if date is None:
            date = conn.execute("SELECT MAX(date) FROM daily_prices").fetchone()[0]
        rows = conn.execute("SELECT d.code, s.exchange FROM daily_prices d "
                            "LEFT JOIN stocks s ON s.code = d.code "
                            "WHERE d.date = ?", (date,)).fetchall()
        conn.close()
    except Exception as e:
        print(f"  iFinD breadth: pricedb read failed: {e}", file=sys.stderr)
        return None
    if not rows:
        return None

    ths_to_code = {ifind_client.to_ths_code(c, ex): c for c, ex in rows}
    try:
        tables = ifind_client.get_client().history_quotation(
            list(ths_to_code), "changeRatio", date, date)
    except Exception as e:
        print(f"  iFinD universe change fetch failed: {e}", file=sys.stderr)
        return None

    changes = {}
    for table in tables:
        code = ths_to_code.get(table.get("thscode"))
        series = (table.get("table") or {}).get("changeRatio") or []
        if code and series and series[0] is not None:
            changes[code] = series[0]
    return (changes, date) if changes else None


def _fetch_breadth_ifind() -> dict | None:
    """Market breadth from the iFinD universe pull."""
    result = _ifind_universe_changes()
    if not result:
        return None
    changes, _date = result
    up = sum(1 for v in changes.values() if v > 0)
    down = sum(1 for v in changes.values() if v < 0)
    flat = sum(1 for v in changes.values() if v == 0)
    return {"up": up, "down": down, "flat": flat, "total": len(changes)}


def _fetch_sectors_ifind() -> dict | None:
    """Top/bottom SW level-1 sectors, aggregated from the universe pull.

    Membership comes from `ths_the_sw_industry_stock` with params
    **[level, date] — level FIRST**. Reversed, iFinD returns an empty string
    rather than an error, which would silently produce zero sectors.

    Membership changes slowly, so it is cached on disk and refreshed monthly.
    """
    result = _ifind_universe_changes()
    if not result:
        return None
    changes, date = result

    membership = _load_sw_industry_map(list(changes), date)
    if not membership:
        return None

    buckets: dict = {}
    for code, chg in changes.items():
        name = membership.get(code)
        if not name:
            continue
        buckets.setdefault(name, []).append(chg)

    sectors = [{"板块名称": name, "涨跌幅": round(sum(v) / len(v), 2),
                "个股数": len(v)}
               for name, v in buckets.items() if v]
    if not sectors:
        return None
    sectors.sort(key=lambda x: x["涨跌幅"], reverse=True)
    return {"top5": sectors[:5], "bottom5": sectors[-5:][::-1]}


SW_INDUSTRY_CACHE = PROJECT_ROOT / "data" / "sw_industry_map.json"
SW_INDUSTRY_MAX_AGE_DAYS = 30


def _load_sw_industry_map(codes: list, date: str) -> dict:
    """{code: SW level-1 name}, cached on disk and refreshed monthly."""
    try:
        blob = json.loads(SW_INDUSTRY_CACHE.read_text(encoding="utf-8"))
        fetched = datetime.strptime(blob["fetched"], "%Y-%m-%d")
        if (datetime.now() - fetched).days < SW_INDUSTRY_MAX_AGE_DAYS and blob.get("map"):
            return blob["map"]
    except (OSError, ValueError, KeyError):
        pass

    try:
        import ifind_client
        tables = ifind_client.get_client().basic_data(
            [ifind_client.to_ths_code(c) for c in codes],
            [{"indicator": "ths_the_sw_industry_stock",
              "indiparams": ["1", date]}])   # [level, date] — order matters
    except Exception as e:
        print(f"  iFinD SW industry fetch failed: {e}", file=sys.stderr)
        return {}

    mapping = {}
    for table in tables:
        code = str(table.get("thscode", "")).split(".")[0]
        names = (table.get("table") or {}).get("ths_the_sw_industry_stock") or []
        if code and names and names[0]:
            mapping[code] = names[0]
    if not mapping:
        print("  iFinD SW industry returned no names — check the [level, date] "
              "param order", file=sys.stderr)
        return {}
    try:
        SW_INDUSTRY_CACHE.parent.mkdir(parents=True, exist_ok=True)
        SW_INDUSTRY_CACHE.write_text(json.dumps(
            {"fetched": datetime.now().strftime("%Y-%m-%d"), "map": mapping},
            ensure_ascii=False), encoding="utf-8")
    except OSError:
        pass
    return mapping


def _fetch_breadth_sina() -> dict | None:
    """Fetch market breadth (up/down/flat counts) from Sina Finance.

    Paginates through Sina's A-share real-time list (80 per page, ~65 pages).
    Returns dict with up/down/flat/total or None on failure.
    """
    import requests as _req

    PAGE_SIZE = 80  # Sina max per page
    MAX_PAGES = 80  # Safety cap (~6400 stocks)
    url = "https://vip.stock.finance.sina.com.cn/quotes_service/api/json_v2.php/Market_Center.getHQNodeData"

    try:
        s = _req.Session()
        s.trust_env = False

        all_stocks = []
        for page in range(1, MAX_PAGES + 1):
            params = {
                "page": page,
                "num": PAGE_SIZE,
                "sort": "symbol",
                "asc": 1,
                "node": "hs_a",
                "symbol": "",
                "_s_r_a": "page",
            }
            r = s.get(url, params=params, timeout=15)
            r.raise_for_status()

            data = json.loads(r.text)
            if not data:
                break
            all_stocks.extend(data)
            if len(data) < PAGE_SIZE:
                break  # Last page

        if not all_stocks:
            return None

        up = sum(1 for st in all_stocks if float(st.get("changepercent", 0)) > 0)
        down = sum(1 for st in all_stocks if float(st.get("changepercent", 0)) < 0)
        flat = sum(1 for st in all_stocks if float(st.get("changepercent", 0)) == 0)
        return {"up": up, "down": down, "flat": flat, "total": len(all_stocks)}
    except Exception as e:
        print(f"  Sina breadth fetch failed: {e}", file=sys.stderr)
        return None


def _fetch_sectors_sina() -> dict | None:
    """Fetch top/bottom sector rankings from Sina Finance.

    Parses Sina's sinaindustry endpoint for sector change percentages.
    Returns dict with top5/bottom5 lists or None on failure.
    """
    import requests as _req
    import re

    try:
        s = _req.Session()
        s.trust_env = False
        r = s.get(
            "http://vip.stock.finance.sina.com.cn/q/view/newSinaHy.php",
            timeout=10,
        )
        r.raise_for_status()

        m = re.search(r'var\s+\w+\s*=\s*({.+})', r.text)
        if not m:
            return None

        sectors = []
        for _key, val in re.findall(r'"(\w+)":"([^"]+)"', m.group(1)):
            parts = val.split(",")
            if len(parts) >= 6 and parts[5]:
                sectors.append({
                    "板块名称": parts[1],
                    "涨跌幅": round(float(parts[5]), 2),
                })

        if not sectors:
            return None

        sectors.sort(key=lambda x: x["涨跌幅"], reverse=True)
        return {
            "top5": sectors[:5],
            "bottom5": sectors[-5:][::-1],  # worst first
        }
    except Exception as e:
        print(f"  Sina sectors fetch failed: {e}", file=sys.stderr)
        return None


def _fetch_market_cheesefortune() -> dict | None:
    """Fetch market overview from CheeseForTune API.

    Returns dict with breadth and sectors, or None on failure.
    Uses v4/marketSummary for breadth and v3/plateStatPc for sectors.
    """
    try:
        from scripts.cheesefortune_client import CheeseFortuneClient
    except ImportError:
        try:
            from cheesefortune_client import CheeseFortuneClient
        except ImportError:
            return None

    try:
        c = CheeseFortuneClient()
        result = {}

        # --- Breadth from marketSummary ---
        try:
            r = c._request(
                f"{c.BASE_URL}/api/v4/market/marketSummary?isCN=true"
            )
            if r.get("code") == "000" and r.get("datas"):
                d = r["datas"]
                rfs = d.get("rise_fall_stat", {})
                if rfs:
                    result["breadth"] = {
                        "up": rfs.get("r", 0),
                        "down": rfs.get("f", 0),
                        "flat": rfs.get("p", 0),
                        "total": rfs.get("r", 0) + rfs.get("f", 0) + rfs.get("p", 0),
                        "distribution": dict(zip(
                            rfs.get("temp", []),
                            rfs.get("list", []),
                        )),
                    }
        except Exception as e:
            print(f"  CheeseForTune breadth failed: {e}", file=sys.stderr)

        # --- Sectors from plateStatPc ---
        try:
            r_top = c._request(
                f"{c.BASE_URL}/api/v3/market/plateStatPc"
                "?ascOrDesc=1&step=1&type=13&isCN=true"
            )
            r_bot = c._request(
                f"{c.BASE_URL}/api/v3/market/plateStatPc"
                "?ascOrDesc=-1&step=1&type=13&isCN=true"
            )

            top5, bot5 = [], []
            if r_top.get("code") == "000":
                for s in r_top["datas"].get("data", [])[:5]:
                    top5.append({
                        "板块名称": s.get("name", s.get("code", "")),
                        "涨跌幅": round(float(s.get("chg", 0)), 2),
                    })
            if r_bot.get("code") == "000":
                for s in r_bot["datas"].get("data", [])[:5]:
                    bot5.append({
                        "板块名称": s.get("name", s.get("code", "")),
                        "涨跌幅": round(float(s.get("chg", 0)), 2),
                    })

            if top5 or bot5:
                result["sectors"] = {"top5": top5, "bottom5": bot5}
        except Exception as e:
            print(f"  CheeseForTune sectors failed: {e}", file=sys.stderr)

        return result if result else None
    except Exception as e:
        print(f"  CheeseForTune market overview failed: {e}", file=sys.stderr)
        return None


def fetch_market_overview() -> dict:
    """Fetch market indices, breadth, and sector data.

    Data sources (in priority order):
    - Indices: Sina Finance real-time → AkShare historical daily
    - Breadth: CheeseForTune marketSummary → Sina paginated → AkShare
    - Sectors: CheeseForTune plateStatPc → Sina sinaindustry → AkShare

    Returns partial data on failure — never crashes.
    """
    try:
        import akshare as ak
    except ImportError:
        ak = None

    result = {"timestamp": datetime.now().isoformat()}

    # --- Major indices (Sina real-time, then AkShare historical fallback) ---
    indices = _fetch_indices_ifind() or _fetch_indices_sina()

    missing = {"上证指数", "深证成指", "创业板指", "科创50"} - set(indices.keys())
    if missing and ak:
        fallback_map = {
            "上证指数": "sh000001",
            "深证成指": "sz399001",
            "创业板指": "sz399006",
            "科创50": "sh000688",
        }
        for name in missing:
            code = fallback_map[name]
            try:
                df = ak.stock_zh_index_daily(symbol=code)
                if df is not None and not df.empty:
                    latest = df.iloc[-1]
                    prev = df.iloc[-2] if len(df) > 1 else latest
                    close_val = float(latest["close"])
                    prev_val = float(prev["close"])
                    change_pct = round((close_val - prev_val) / prev_val * 100, 2) if prev_val else 0
                    indices[name] = {
                        "code": code,
                        "close": close_val,
                        "change_pct": change_pct,
                        "date": str(latest["date"]),
                    }
            except Exception as e:
                indices[name] = {"error": str(e)}

    result["indices"] = indices

    # --- Breadth + Sectors (CheeseForTune primary) ---
    cf = _fetch_market_cheesefortune()

    if cf and "breadth" in cf:
        result["breadth"] = cf["breadth"]
    else:
        # iFinD first (one universe pull), then sina's 65-page scrape
        breadth = _fetch_breadth_ifind() or _fetch_breadth_sina()
        if breadth:
            result["breadth"] = breadth
        elif ak:
            try:
                df = ak.stock_zh_a_spot_em()
                if df is not None and not df.empty:
                    up = int(len(df[df["涨跌幅"] > 0]))
                    down = int(len(df[df["涨跌幅"] < 0]))
                    flat = int(len(df[df["涨跌幅"] == 0]))
                    result["breadth"] = {"up": up, "down": down, "flat": flat, "total": len(df)}
            except Exception as e:
                result["breadth_error"] = str(e)

    if cf and "sectors" in cf:
        result["sectors"] = cf["sectors"]
    else:
        # iFinD first (SW level-1 aggregation), then sina's newSinaHy regex scrape
        sectors = _fetch_sectors_ifind() or _fetch_sectors_sina()
        if sectors:
            result["sectors"] = sectors
        elif ak:
            try:
                df = ak.stock_board_industry_name_em()
                if df is not None and not df.empty and "涨跌幅" in df.columns:
                    top5 = df.nlargest(5, "涨跌幅")[["板块名称", "涨跌幅"]].to_dict("records")
                    bot5 = df.nsmallest(5, "涨跌幅")[["板块名称", "涨跌幅"]].to_dict("records")
                    result["sectors"] = {"top5": top5, "bottom5": bot5}
            except Exception as e:
                result["sectors_error"] = str(e)

    return result


def _fetch_position_prices_ifind(positions: list[dict]) -> dict:
    """Real-time position prices from iFinD. Same shape as the sina path.

    Unit note: `real_time_quotation` returns volume already in 手 (lots), which
    is the convention the rest of the pipeline expects — unlike
    `cmd_history_quotation`, which returns shares. Do not divide here.
    """
    if not positions:
        return {}
    try:
        import ifind_client
    except ImportError:
        return {}
    if not ifind_client.is_available():
        return {}

    ths_to_code, name_map = {}, {}
    for pos in positions:
        code = str(pos.get("code", "")).split(".")[0]
        if not code or len(code) != 6:
            continue
        ths_to_code[ifind_client.to_ths_code(code)] = code
        name_map[code] = pos.get("name", "")
    if not ths_to_code:
        return {}

    prices = {}
    try:
        tables = ifind_client.get_client().real_time(
            list(ths_to_code), "latest,open,high,low,preClose,volume,amount")
    except Exception as e:
        print(f"  iFinD position price fetch failed: {e}", file=sys.stderr)
        return {}

    today_str = datetime.now().strftime("%Y-%m-%d")
    for table in tables:
        code = ths_to_code.get(table.get("thscode"))
        if not code:
            continue
        cols = table.get("table") or {}
        stamps = table.get("time") or []

        def _first(name):
            seq = cols.get(name) or []
            return seq[0] if seq else None

        price = _first("latest")
        prev_close = _first("preClose")
        if not price or price <= 0:
            continue  # suspended / not trading
        volume = _first("volume")
        prices[code] = {
            "code": code,
            "name": name_map.get(code, ""),
            "date": (str(stamps[0])[:10] if stamps else today_str),
            "price": price,
            "open": _first("open"),
            "high": _first("high"),
            "low": _first("low"),
            "prev_close": prev_close,
            "change_pct": (round((price - prev_close) / prev_close * 100, 2)
                           if prev_close else 0),
            "volume": int(volume) if volume else 0,
            "amount": _first("amount"),
            "source": "ifind",
        }
    return prices


def _fetch_position_prices_sina(positions: list[dict]) -> dict:
    """Fetch real-time stock prices from Sina Finance.

    Sina hq.sinajs.cn returns full quote data including OHLC, volume, etc.
    Format for individual stocks: sh600000 (Shanghai) or sz000001 (Shenzhen).

    Response format per stock (comma-separated):
    0: name, 1: open, 2: prev_close, 3: price, 4: high, 5: low,
    6: bid, 7: ask, 8: volume (shares), 9: amount (元),
    ... (bid/ask depth)
    30: date, 31: time

    Returns dict keyed by code with price data, only for stocks that succeeded.
    """
    import re
    import requests as _req

    if not positions:
        return {}

    # Build Sina code list: sh + 6-digit code for Shanghai, sz for Shenzhen
    code_map = {}  # sina_code -> original_code
    for pos in positions:
        code = str(pos.get("code", "")).split(".")[0]
        if not code or len(code) != 6:
            continue
        # Shanghai: starts with 6, 9, or 5 (for ETFs); Shenzhen: starts with 0, 3, or 1
        # 科创板 (688xxx) is Shanghai
        if code.startswith(("6", "9", "5")):
            sina_code = f"sh{code}"
        elif code.startswith(("0", "3", "1", "2")):
            sina_code = f"sz{code}"
        else:
            continue
        code_map[sina_code] = code

    if not code_map:
        return {}

    prices = {}
    try:
        codes_str = ",".join(code_map.keys())
        url = f"https://hq.sinajs.cn/list={codes_str}"
        s = _req.Session()
        s.trust_env = False  # Skip system proxy
        r = s.get(url, headers={"Referer": "https://finance.sina.com.cn"}, timeout=10)
        r.raise_for_status()

        today_str = datetime.now().strftime("%Y-%m-%d")
        name_map = {pos.get("code", "").split(".")[0]: pos.get("name", "") for pos in positions}

        for line in r.text.strip().split("\n"):
            m = re.match(r'var hq_str_(\w+)="(.+?)";', line)
            if not m:
                continue

            sina_code = m.group(1)
            parts = m.group(2).split(",")

            if sina_code not in code_map or len(parts) < 32:
                continue

            code = code_map[sina_code]

            try:
                price = float(parts[3])
                open_price = float(parts[1])
                high = float(parts[4])
                low = float(parts[5])
                prev_close = float(parts[2])
                volume_shares = int(float(parts[8]))
                amount = float(parts[9])
                date_str = parts[30]  # YYYY-MM-DD

                # Skip if price is 0 (suspended/not trading)
                if price <= 0:
                    continue

                # Volume in lots (手) for compatibility — Sina returns shares
                volume = volume_shares // 100

                change_pct = round((price - prev_close) / prev_close * 100, 2) if prev_close else 0

                prices[code] = {
                    "code": code,
                    "name": name_map.get(code, parts[0]),
                    "date": date_str or today_str,
                    "price": price,
                    "open": open_price,
                    "high": high,
                    "low": low,
                    "prev_close": prev_close,
                    "change_pct": change_pct,
                    "volume": volume,
                    "amount": amount,
                    "source": "sina",
                }
            except (ValueError, IndexError):
                continue
    except Exception as e:
        print(f"  Sina position price fetch failed: {e}", file=sys.stderr)

    return prices


def _enrich_with_mavol30(prices: dict):
    """Add MAVOL30 from local pricedb for prices that don't have it (e.g., Sina source).

    Both sides are in lots (手): the feeds' `volume` and daily_prices.volume.
    (daily_prices held shares until 2026-04-20; the ÷100 written for that
    outlived the switch, so MAVOL30 was 100x too small and the volume rule
    could not fire until this was fixed on 2026-12-30.)

    While the session is open `volume` is only part of a day, so it cannot be
    compared with a full-day average: no source's MAVOL30 is kept, and the
    volume rule skips a position without one.
    """
    if is_session_open():
        for p in prices.values():
            p.pop("mavol30", None)
            p.pop("volume_below_mavol30", None)
        return

    need_mavol = [code for code, p in prices.items()
                  if isinstance(p, dict) and not p.get("error") and p.get("mavol30") is None]
    if not need_mavol or not DEFAULT_PRICEDB_PATH.exists():
        return

    try:
        import sqlite3
        conn = sqlite3.connect(str(DEFAULT_PRICEDB_PATH))
        for code in need_mavol:
            rows = conn.execute(
                "SELECT volume FROM daily_prices WHERE code = ? ORDER BY date DESC LIMIT 30",
                (code,),
            ).fetchall()
            if rows:
                volumes = [int(r[0]) for r in rows if r[0] is not None]
                if volumes:
                    mavol30 = round(sum(volumes) / len(volumes), 2)
                    prices[code]["mavol30"] = mavol30
                    current_vol = prices[code].get("volume", 0)
                    prices[code]["volume_below_mavol30"] = bool(current_vol < mavol30)
        conn.close()
    except Exception as e:
        print(f"  MAVOL30 enrichment failed: {e}", file=sys.stderr)


def fetch_position_prices(positions: list[dict]) -> dict:
    """Fetch current prices for active positions.

    Fallback chain (in order):
    0. iFinD real_time_quotation — paid, primary since 2026-08-25
    1. Sina real-time (hq.sinajs.cn) — works through proxy, returns OHLC
    2. AkShare (Eastmoney push2) — may be proxy-blocked
    3. CheeseForTune kline — close only, no OHLC (last resort)

    Args:
        positions: List of position dicts with "code" key.

    Returns:
        Dict keyed by code with price data.
    """
    if not positions:
        return {}

    prices = {}
    failed_positions = []

    # === Source 0: iFinD (primary) ===
    try:
        ifind_prices = _fetch_position_prices_ifind(positions)
    except Exception as e:
        print(f"  iFinD price fetch failed entirely: {e}", file=sys.stderr)
        ifind_prices = {}
    prices.update(ifind_prices)

    remaining = [p for p in positions
                 if p["code"].split(".")[0] not in prices]
    if not remaining:
        _enrich_with_mavol30(prices)
        return prices

    # === Source 1: Sina real-time ===
    try:
        sina_prices = _fetch_position_prices_sina(remaining)
        for pos in remaining:
            code = pos["code"].split(".")[0]
            if code in sina_prices:
                prices[code] = sina_prices[code]
            else:
                failed_positions.append(pos)
    except Exception as e:
        print(f"  Sina price fetch failed entirely: {e}", file=sys.stderr)
        failed_positions = list(remaining)

    if not failed_positions:
        # Add MAVOL30 from pricedb if available (real-time feeds don't have it)
        _enrich_with_mavol30(prices)
        return prices

    # === Source 2: AkShare (fallback) ===
    still_failed = []
    try:
        import akshare as ak
        for pos in failed_positions:
            code = pos["code"].split(".")[0]
            try:
                end_date = datetime.now().strftime("%Y%m%d")
                start_date = (datetime.now() - timedelta(days=60)).strftime("%Y%m%d")
                df = ak.stock_zh_a_hist(
                    symbol=code, period="daily",
                    start_date=start_date, end_date=end_date,
                )
                if df is not None and not df.empty:
                    latest = df.iloc[-1]
                    prev = df.iloc[-2] if len(df) > 1 else latest
                    volumes = [int(v) for v in df["成交量"].tail(30).tolist() if v is not None]
                    mavol30 = round(sum(volumes) / len(volumes), 2) if volumes else None
                    latest_volume = int(latest["成交量"])
                    prices[code] = {
                        "code": code,
                        "name": pos.get("name", ""),
                        "date": str(latest["日期"]),
                        "price": float(latest["收盘"]),
                        "open": float(latest["开盘"]),
                        "high": float(latest["最高"]),
                        "low": float(latest["最低"]),
                        "prev_close": float(prev["收盘"]),
                        "change_pct": float(latest["涨跌幅"]),
                        "volume": latest_volume,
                        "mavol30": mavol30,
                        "volume_below_mavol30": bool(mavol30 and latest_volume < mavol30),
                        "amount": float(latest["成交额"]),
                        "turnover_rate": float(latest["换手率"]),
                        "source": "akshare",
                    }
                else:
                    still_failed.append(pos)
            except Exception:
                still_failed.append(pos)
    except ImportError:
        still_failed = list(failed_positions)

    if not still_failed:
        _enrich_with_mavol30(prices)
        return prices

    # === Source 3: CheeseForTune kline (last resort) ===
    print(f"  Sources 1+2 failed for {len(still_failed)} stocks, trying CheeseForTune kline...", file=sys.stderr)
    try:
        client = CheeseFortuneClient()
        for pos in still_failed:
            code = pos["code"].split(".")[0]
            cf_code = normalize_code(code)
            try:
                kline = client.get_kline(cf_code, days=35)
                if kline and len(kline) > 0:
                    latest = kline[-1]
                    prev = kline[-2] if len(kline) > 1 else latest
                    price = float(latest[1]) if len(latest) > 1 else 0
                    prev_price = float(prev[1]) if len(prev) > 1 else price
                    latest_volume = int(latest[2]) if len(latest) > 2 and latest[2] is not None else 0
                    volumes = [int(row[2]) for row in kline[-30:] if len(row) > 2 and row[2] is not None]
                    mavol30 = round(sum(volumes) / len(volumes), 2) if volumes else None
                    change_pct = round((price - prev_price) / prev_price * 100, 2) if prev_price else 0
                    prices[code] = {
                        "code": code,
                        "name": pos.get("name", ""),
                        "date": str(latest[0]) if latest[0] else "",
                        "price": price,
                        "volume": latest_volume,
                        "mavol30": mavol30,
                        "volume_below_mavol30": bool(mavol30 and latest_volume < mavol30),
                        "change_pct": change_pct,
                        "source": "cheesefortune_kline",
                    }
                else:
                    prices[code] = {"code": code, "error": "No kline data from any source"}
            except Exception as e:
                prices[code] = {"code": code, "error": f"all 3 sources failed: {e}"}
    except Exception as e:
        for pos in still_failed:
            code = pos["code"].split(".")[0]
            prices[code] = {"code": code, "error": f"all sources failed: {e}"}

    _enrich_with_mavol30(prices)
    return prices


def fetch_missed_opportunity_prices(recent_watchlists: list[dict]) -> list[dict]:
    """Get current prices for past recommendations to check missed opportunities.

    Tries AkShare first, falls back to CheeseForTune kline for failures.

    Args:
        recent_watchlists: List of watchlist dicts (loaded from watchlist/*.json)

    Returns:
        List of dicts with code, recommended_date, recommended_price, current_price, return_pct.
    """
    # Collect unique codes from recommendations (excluding AVOID)
    seen = set()
    candidates = []
    for wl in recent_watchlists:
        date = wl.get("date", "")
        for rec in wl.get("recommendations", []):
            recommendation = rec.get("recommendation", rec.get("action", ""))
            if recommendation == "AVOID":
                continue
            code = str(rec.get("code", "")).split(".")[0]
            if not code or code in seen:
                continue
            seen.add(code)
            candidates.append({
                "code": code,
                "name": rec.get("name", ""),
                "recommended_date": date,
                "recommended_price": rec.get("price", 0),
                "recommendation": recommendation,
            })

    if not candidates:
        return []

    # Fetch current prices — use fetch_position_prices which has fallback
    price_data = fetch_position_prices(
        [{"code": c["code"], "name": c.get("name", "")} for c in candidates]
    )

    results = []
    for c in candidates:
        code = c["code"]
        pd = price_data.get(code, {})
        current_price = pd.get("price")
        rec_price = c["recommended_price"]
        return_pct = None
        if current_price and rec_price:
            return_pct = round((current_price - rec_price) / rec_price * 100, 2)
        results.append({
            **c,
            "current_price": current_price,
            "return_pct": return_pct,
        })

    return results


def load_recent_watchlists(days: int = 5) -> list[dict]:
    """Load recent watchlist JSON files from runs/ and legacy watchlist/ dir.

    Args:
        days: Number of days back to look.

    Returns:
        List of watchlist dicts, newest first.
    """
    watchlists = []

    # New location: runs/<date>/<slot>/output/watchlist.json (slot-aware), plus
    # legacy runs/<date>/output/watchlist.json. Sort by run_started_at (from each
    # run's manifest.json, mtime fallback) — NOT by directory name, since
    # "afternoon" < "noon" alphabetically would order slots backwards.
    for _date, _slot, run_dir in list_runs_sorted():
        if len(watchlists) >= days:
            break
        wl_file = run_dir / "output" / "watchlist.json"
        if wl_file.exists():
            try:
                watchlists.append(json.loads(wl_file.read_text(encoding="utf-8")))
            except (json.JSONDecodeError, IOError):
                pass

    # Legacy fallback: watchlist/*.json
    if len(watchlists) < days:
        files = sorted(WATCHLIST_DIR.glob("*.json"), reverse=True)
        for f in files:
            if len(watchlists) >= days:
                break
            try:
                wl = json.loads(f.read_text(encoding="utf-8"))
                # Avoid duplicates by date
                existing_dates = {w.get("date") for w in watchlists}
                if wl.get("date") not in existing_dates:
                    watchlists.append(wl)
            except (json.JSONDecodeError, IOError) as e:
                print(f"  Warning: skipping watchlist {f.name}: {e}", file=sys.stderr)

    return watchlists


def save_crawl_data(date: str, data: dict, output_dir: Path | None = None) -> Path:
    """Save strategy pool crawl data."""
    if output_dir:
        out = output_dir / "crawl.json"
    else:
        out = CRAWL_DIR / f"{date}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return out


def save_intersect_data(date: str, data: dict, output_dir: Path | None = None) -> Path:
    """Save intersection of remote strategy crawl and local RPS universe."""
    if output_dir:
        out = output_dir / "intersect.json"
    else:
        out = CRAWL_DIR / f"{date}.intersect.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return out


# iwencai screens, phrased to match ANALYST.md's momentum thesis. Kept few and
# explicit: each is one request, and the value is in reading them side by side.
IWENCAI_SCREENS = [
    ("涨停", "今日涨停 非ST 上市天数大于60"),
    ("强势动量", "RPS120大于80 且 RPS250大于80 且 MA20大于MA120 非ST"),
    ("放量突破", "今日涨幅大于5% 换手率大于5% 量比大于2 非ST 上市天数大于60"),
]
# Debut sessions print absurd changes (+282% observed 2026-08-25) and have no
# momentum history worth reading.
IWENCAI_MIN_LISTED_DAYS = 60


def _iwencai_rows(table: dict) -> list[dict]:
    """Column-major iwencai table → row dicts with the date suffix stripped.

    iwencai embeds the query date in column names (`涨跌幅:前复权[20260825]`),
    so keys are not stable across days. Normalizing here keeps every consumer
    from having to know today's date.
    """
    if not table:
        return []
    clean = {}
    for name, values in table.items():
        key = re.sub(r"\[\d{8}\]", "", str(name)).strip()
        clean[key] = values
    length = max((len(v) for v in clean.values() if isinstance(v, list)), default=0)
    rows = []
    for i in range(length):
        row = {}
        for key, values in clean.items():
            if isinstance(values, list) and i < len(values):
                row[key] = values[i]
        if row.get("股票代码"):
            rows.append(row)
    return rows


def _listed_days(row: dict):
    """Listed-days value under whichever column name iwencai chose.

    iwencai names columns after the query phrasing — "上市天数大于60" yields
    `上市天数`, while other phrasings yield `上市交易日天数`. Matching on a
    single literal silently disables the new-listing filter.
    """
    for key, value in row.items():
        if "上市" in key and "天数" in key:
            return value
    return None


def fetch_ifind_candidates() -> dict:
    """Run the iwencai screens and return their results as a display artifact.

    Deliberately NOT wired into the hard RPS/MA gate in fetch_strategy_pool_local
    — this is a second opinion to read alongside the CheeseForTune pool, not a
    new trading trigger. Graduating it into decisions is a separate call that
    should follow evidence, the same way the regime detector stayed
    display-only (and was retired 2026-11-03 when the evidence never came).
    """
    try:
        import ifind_client
    except ImportError:
        return {"available": False, "reason": "ifind_client not importable"}
    if not ifind_client.is_available():
        return {"available": False, "reason": "IFIND_REFRESH_TOKEN not configured"}

    client = ifind_client.get_client()
    screens = []
    for label, query in IWENCAI_SCREENS:
        try:
            rows = _iwencai_rows(client.iwencai(query))
        except Exception as e:
            screens.append({"label": label, "query": query,
                            "error": f"{type(e).__name__}: {e}"[:200]})
            continue

        kept, dropped = [], 0
        for row in rows:
            listed = _listed_days(row)
            try:
                if listed is not None and float(listed) < IWENCAI_MIN_LISTED_DAYS:
                    dropped += 1
                    continue
            except (TypeError, ValueError):
                pass
            kept.append(row)
        screens.append({"label": label, "query": query,
                        "count": len(kept), "dropped_new_listings": dropped,
                        "stocks": kept})

    return {
        "available": True,
        "fetched_at": datetime.now().astimezone().isoformat(),
        "note": ("display-only second opinion; does NOT feed the RPS/MA gate. "
                 "iwencai ignores searchtype and returns suspended names, so "
                 "counts may exceed the tradeable universe."),
        "screens": screens,
    }


def save_ifind_candidates(date: str, data: dict, output_dir: Path | None = None) -> Path:
    """Save the iwencai screen results."""
    out = (output_dir / "ifind_candidates.json") if output_dir \
        else (DATA_DIR / "ifind_candidates" / f"{date}.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n",
                   encoding="utf-8")
    return out


def save_market_data(date: str, data: dict, output_dir: Path | None = None) -> Path:
    """Save market overview data."""
    if output_dir:
        out = output_dir / "market.json"
    else:
        out = MARKET_DIR / f"{date}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return out


def save_price_data(date: str, data: dict, output_dir: Path | None = None) -> Path:
    """Save price snapshots."""
    if output_dir:
        out = output_dir / "prices.json"
    else:
        out = PRICES_DIR / f"{date}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return out


def save_strategy_pool_debug(date: str, data: dict, output_dir: Path | None = None) -> Path:
    """Save strategy pool debug metadata."""
    if output_dir:
        out = output_dir / "strategy_pool_debug.json"
    else:
        out = CRAWL_DIR / f"{date}.debug.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return out


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage:")
        print("  python data_collector.py strategy     # Fetch strategy pool")
        print("  python data_collector.py market        # Fetch market overview")
        print("  python data_collector.py positions     # Fetch position prices")
        sys.exit(1)

    cmd = sys.argv[1]
    if cmd == "strategy":
        result = fetch_strategy_pool()
        print(json.dumps(result, ensure_ascii=False, indent=2))
    elif cmd == "market":
        result = fetch_market_overview()
        print(json.dumps(result, ensure_ascii=False, indent=2))
    elif cmd == "positions":
        from position_manager import load_active_positions
        positions = load_active_positions()
        result = fetch_position_prices(positions)
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(f"Unknown command: {cmd}")
