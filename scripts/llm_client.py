#!/usr/bin/env python3
"""
llm_client.py — LLM orchestration for the daily analysis pipeline.

Supported provider modes:
- openai: OpenAI-compatible model only, full prompt + tool loop + JSON refine
- hybrid: Claude research/tool pass, then OpenAI-compatible final decision
- anthropic: Claude only, full prompt + tool loop + JSON refine

Tools: web_search (Tavily), web_fetch (direct HTTP)
"""

import json
import os
import re
import sys
import time
from pathlib import Path
from urllib.parse import quote_plus

import akshare as ak
import anthropic
import openai
import requests

ENV_FILE = Path(__file__).parent.parent / ".env"
CLAUDE_SETTINGS_FILE = Path.home() / ".claude" / "settings.json"


def _read_env_file(env_file: Path | None = None) -> dict[str, str]:
    """Read simple KEY=VALUE pairs from `.env`."""
    env_path = env_file or ENV_FILE
    if not env_path.exists():
        return {}

    values: dict[str, str] = {}
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key:
            values[key] = value
    return values


def _read_claude_settings_env(settings_file: Path | None = None) -> dict[str, str]:
    """Read env values from `~/.claude/settings.json` if present."""
    config_path = settings_file or CLAUDE_SETTINGS_FILE
    if not config_path.exists():
        return {}

    try:
        payload = json.loads(config_path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError, ValueError):
        return {}

    env_values = payload.get("env")
    if not isinstance(env_values, dict):
        return {}

    result: dict[str, str] = {}
    for key, value in env_values.items():
        if isinstance(key, str) and isinstance(value, (str, int, float, bool)):
            result[key] = str(value).strip()
    return result


def _load_env_defaults() -> None:
    """Populate missing env vars from project `.env`, then Claude settings."""
    for source in (_read_env_file(), _read_claude_settings_env()):
        for key, value in source.items():
            os.environ.setdefault(key, value)


def _get_env_value(*names: str, default: str | None = None) -> str | None:
    """Read from process env first, then `.env`, then Claude settings."""
    for name in names:
        value = os.getenv(name)
        if value:
            return value.strip()

    file_values = _read_env_file()
    for name in names:
        value = file_values.get(name)
        if value:
            return value.strip()

    settings_values = _read_claude_settings_env()
    for name in names:
        value = settings_values.get(name)
        if value:
            return value.strip()

    return default


_load_env_defaults()

# --- Config ---

DEFAULT_PROVIDER = "openai"
DEFAULT_MODEL = _get_env_value("ANTHROPIC_MODEL", "CLAUDE_MODEL", default="claude-opus-4-6") or "claude-opus-4-6"
MAX_TOOL_ROUNDS = 15  # Safety cap on tool-use loops per pass
FETCH_TIMEOUT = 15  # seconds per web fetch
FETCH_MAX_CHARS = 8000  # max chars per fetch result

# --- Tools ---

FINANCE_NEWS_DESCRIPTION = (
    "Search Chinese financial news (东方财富 news archive: 财联社, 证券时报, 21财经, 公告解读 …). "
    "Free and always available — prefer it for any A-share company's recent news, announcements, "
    "investigations, 调研 and earnings. Returns up to 10 articles (time, source, title, snippet, link). "
    "Matching is by keyword: search ONE stock NAME (e.g. 宝新能源) — a code also matches other "
    "codes and indexes, and multi-word queries match loosely."
)
FINANCE_NEWS_QUERY_HINT = "One A-share stock name (best), or one short Chinese keyword."

TOOLS = [
    {
        "name": "web_fetch",
        "description": (
            "Fetch and extract readable content from a URL (HTML → text). "
            "Use for specific news articles, stock pages, financial portals. "
            "Returns extracted text content."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "url": {
                    "type": "string",
                    "description": "HTTP or HTTPS URL to fetch.",
                },
                "maxChars": {
                    "type": "integer",
                    "description": f"Maximum characters to return (default {FETCH_MAX_CHARS}).",
                    "default": FETCH_MAX_CHARS,
                },
            },
            "required": ["url"],
        },
    },
    {
        "name": "web_search",
        "description": (
            "Search the web (Tavily; Exa when Tavily fails). Returns structured results with titles, "
            "URLs, and content snippets. Use for market-wide news, sector analysis, macro events and "
            "non-Chinese sources. For one A-share company's news, use finance_news first. "
            "Supports Chinese and English queries."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Search query in Chinese or English.",
                },
                "max_results": {
                    "type": "integer",
                    "description": "Number of results (default 5, max 10).",
                    "default": 5,
                },
            },
            "required": ["query"],
        },
    },
    {
        "name": "finance_news",
        "description": FINANCE_NEWS_DESCRIPTION,
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": FINANCE_NEWS_QUERY_HINT},
            },
            "required": ["query"],
        },
    },
]


# --- Tool implementations ---

def _extract_text(html: str, max_chars: int) -> str:
    """Extract readable text from HTML. Simple but effective."""
    # Remove script/style
    html = re.sub(r"<script[^>]*>.*?</script>", "", html, flags=re.DOTALL | re.IGNORECASE)
    html = re.sub(r"<style[^>]*>.*?</style>", "", html, flags=re.DOTALL | re.IGNORECASE)
    # Remove tags
    text = re.sub(r"<[^>]+>", " ", html)
    # Decode entities
    text = text.replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">")
    text = text.replace("&nbsp;", " ").replace("&quot;", '"')
    # Collapse whitespace
    text = re.sub(r"\s+", " ", text).strip()
    return text[:max_chars]


# --- crawl4ai escalation (headless browser, separate venv) -------------------
#
# August measurement: 39 web_fetches, 6 came back as husks under 600 chars —
# JS search wrappers (baidu /s?wd=), anti-bot shells (sina paper.php, cls.cn).
# The model asked for evidence, got 7 chars, and kept reasoning. requests stays
# the first attempt (~85% of targets are server-rendered articles and it is 5x
# faster); the browser is the ESCALATION, not the default.
#
# The browser lives in its own venv (torch-heavy) and must stay optional: this
# pipeline runs unattended on launchd, and a Chromium that breaks on update
# must degrade to the thin text loudly, never take the run down.
CRAWL4AI_PYTHON = os.getenv(
    "CRAWL4AI_PYTHON",
    "/Users/bz/Work/Personal/tools/crawl4ai-venv/bin/python")
CRAWL4AI_TIMEOUT_SEC = float(os.getenv("CRAWL4AI_TIMEOUT_SEC", "60"))
# Hard cap on escalations per process: a pathological page list must not add
# minutes of browser spin-up to Phase 2. Counts attempts, not successes.
CRAWL4AI_MAX_PER_RUN = int(os.getenv("CRAWL4AI_MAX_PER_RUN", "3"))
_HUSK_CHARS = 600          # empirical: every observed husk was under this
_crawl4ai_used = 0

_CRAWL4AI_MD_SCRIPT = """
import asyncio, sys
from crawl4ai import AsyncWebCrawler, BrowserConfig, CrawlerRunConfig, CacheMode
async def main():
    run = CrawlerRunConfig(cache_mode=CacheMode.BYPASS, wait_until="networkidle",
                           scan_full_page=True)
    async with AsyncWebCrawler(config=BrowserConfig(headless=True)) as c:
        r = await c.arun(url=sys.argv[1], config=run)
        if not r.success:
            print(f"CRAWL_FAILED: {r.error_message}", file=sys.stderr); sys.exit(3)
        sys.stdout.write(r.markdown or "")
asyncio.run(main())
"""

_CRAWL4AI_PNG_SCRIPT = """
import asyncio, base64, sys
from crawl4ai import AsyncWebCrawler, BrowserConfig, CrawlerRunConfig, CacheMode
async def main():
    run = CrawlerRunConfig(cache_mode=CacheMode.BYPASS, wait_until="networkidle",
                           screenshot=True)
    async with AsyncWebCrawler(config=BrowserConfig(headless=True)) as c:
        r = await c.arun(url=sys.argv[1], config=run)
        if not r.success or not r.screenshot:
            print(f"CRAWL_FAILED: {r.error_message or 'no screenshot'}",
                  file=sys.stderr); sys.exit(3)
        sys.stdout.write(r.screenshot)   # already base64
asyncio.run(main())
"""


def _crawl4ai_run(url: str, mode: str) -> tuple[bool, str]:
    """(ok, payload). payload = markdown text, or base64 PNG for 'screenshot'.

    Subprocess into the crawl4ai venv — its torch-weight deps must never enter
    this one. All failure shapes collapse to (False, reason): missing venv,
    non-zero exit, timeout. Callers decide how loud to be.
    """
    import subprocess
    if not Path(CRAWL4AI_PYTHON).exists():
        return False, f"crawl4ai venv not found at {CRAWL4AI_PYTHON}"
    script = _CRAWL4AI_PNG_SCRIPT if mode == "screenshot" else _CRAWL4AI_MD_SCRIPT
    try:
        proc = subprocess.run(
            [CRAWL4AI_PYTHON, "-c", script, url],
            capture_output=True, text=True, timeout=CRAWL4AI_TIMEOUT_SEC)
    except subprocess.TimeoutExpired:
        return False, f"crawl4ai timed out after {CRAWL4AI_TIMEOUT_SEC:.0f}s"
    except Exception as e:
        return False, f"crawl4ai launch failed: {e}"
    if proc.returncode != 0:
        return False, (proc.stderr or "").strip()[-300:] or f"exit {proc.returncode}"
    return True, proc.stdout


def execute_web_fetch(url: str, max_chars: int = FETCH_MAX_CHARS) -> str:
    """Fetch a URL and return extracted text."""
    try:
        headers = {
            "User-Agent": (
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/120.0.0.0 Safari/537.36"
            ),
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
        }
        resp = requests.get(url, headers=headers, timeout=FETCH_TIMEOUT, allow_redirects=True)
        resp.encoding = resp.apparent_encoding or "utf-8"

        if resp.status_code != 200:
            text = f"HTTP {resp.status_code}: {resp.reason}"
        else:
            text = _extract_text(resp.text, max_chars)
    except requests.Timeout:
        text = f"Timeout fetching {url} (>{FETCH_TIMEOUT}s)"
    except Exception as e:
        text = f"Error fetching {url}: {e}"

    if len(text) >= _HUSK_CHARS:
        return text

    # Husk or error: the page likely needs JavaScript (or blocked plain HTTP).
    # Escalate to the headless browser — bounded, and loud either way.
    global _crawl4ai_used
    if _crawl4ai_used >= CRAWL4AI_MAX_PER_RUN:
        return (f"{text}\n[note: thin result; crawl4ai budget "
                f"({CRAWL4AI_MAX_PER_RUN}/run) already spent — treat as unverified]")
    _crawl4ai_used += 1
    print(f"    [web_fetch] thin result ({len(text)} chars) — escalating to "
          f"crawl4ai ({_crawl4ai_used}/{CRAWL4AI_MAX_PER_RUN})", file=sys.stderr)
    ok, payload = _crawl4ai_run(url, "markdown")
    if not ok:
        return (f"{text}\n[note: thin result and crawl4ai fallback failed "
                f"({payload}) — treat as unverified]")
    return (f"[via crawl4ai headless-browser fallback — JS was executed]\n"
            f"{payload[:max_chars]}")


# Anthropic-loop-only tool: the daily pipeline's decision model (DeepSeek,
# openai path) is text-only, so this must never appear in ITS tool list —
# an image block in a tool_result would be rejected or garbled. The Anthropic
# loops (deep_report writer, hybrid research pass) are multimodal and this is
# where chart-shaped pages become readable: crawl4ai's Markdown flattens charts
# into number-soup ("09-0111-0512-31…"), but a rendered screenshot keeps them.
ANTHROPIC_ONLY_TOOLS = [
    {
        "name": "web_screenshot",
        "description": (
            "Render a page in a real headless browser (JavaScript executed) and "
            "return a SCREENSHOT to look at. Use for chart-dense or heavily "
            "JS-rendered pages where web_fetch returns flattened number-soup — "
            "dashboards, IV surfaces, k-line panels. Slower (~10-15s) than "
            "web_fetch; prefer web_fetch for articles and text."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "url": {"type": "string", "description": "HTTP or HTTPS URL to render."},
            },
            "required": ["url"],
        },
    },
]

# Anthropic single-image ceiling is 5MB; base64 inflates 4/3, keep headroom.
_SCREENSHOT_MAX_B64 = int(4.5 * 1024 * 1024)


def execute_web_screenshot(url: str):
    """Render `url` headlessly and return tool_result content BLOCKS (image+text).

    Returns a list (Anthropic content blocks), not a str — callers on text-only
    providers must not route here. Failure shapes return plain text so the
    model knows to fall back to web_fetch.
    """
    ok, payload = _crawl4ai_run(url, "screenshot")
    if not ok:
        return f"Screenshot failed ({payload}). Try web_fetch for the text instead."
    b64 = payload.strip()
    if len(b64) > _SCREENSHOT_MAX_B64:
        return (f"Screenshot too large ({len(b64)//1024}KB base64 > 4.5MB API "
                f"limit). Try web_fetch for the text instead.")
    return [
        {"type": "image",
         "source": {"type": "base64", "media_type": "image/png", "data": b64}},
        {"type": "text",
         "text": f"[rendered screenshot of {url} via crawl4ai headless browser]"},
    ]


#: How execute_web_search reports a failure. `web_search_error` reads these so
#: llm_meta.json records the failure per call, for the doctor's
#: check_web_search_failed (Tavily ran out of quota 2026-11-12 and every run
#: kept "succeeding" on Baidu scraping for 14 slots before anyone noticed).
WEB_SEARCH_ERROR_PREFIXES = ("Error: No Tavily", "Tavily HTTP", "Tavily search")


def web_search_error(tool_name: str, result) -> str | None:
    """The failure text of a web_search result, or None if it returned results."""
    if tool_name == "web_search" and isinstance(result, str) \
            and result.startswith(WEB_SEARCH_ERROR_PREFIXES):
        return result[:200]
    return None


#: Marks a web_search answered by Exa because Tavily failed. The tool log
#: records it as `fallback`, so a dead Tavily stays visible even while Exa
#: hides it from the doctor's failure check.
EXA_FALLBACK_MARK = "[web_search: Tavily failed"


def execute_web_search(query: str, max_results: int = 5) -> str:
    """Tavily first; on any Tavily failure, Exa. Fails only if both fail."""
    tavily = _tavily_search(query, max_results)
    if not tavily.startswith(WEB_SEARCH_ERROR_PREFIXES):
        return tavily
    exa = _exa_search(query, max_results)
    if exa.startswith("Exa"):
        return f"{tavily}\nExa fallback also failed: {exa}"
    return f"{EXA_FALLBACK_MARK} ({tavily[:80]}); results from Exa]\n{exa}"


def _exa_search(query: str, max_results: int) -> str:
    """Exa neural search (free tier: $10 of credit a month, ~$0.007 a search).
    Every failure message starts with "Exa" so execute_web_search can tell."""
    api_key = os.environ.get("EXA_API_KEY", "")
    if not api_key:
        return "Exa: no EXA_API_KEY"
    try:
        resp = requests.post(
            "https://api.exa.ai/search",
            headers={"x-api-key": api_key},
            json={"query": query, "numResults": min(max_results, 10), "type": "auto",
                  "contents": {"text": {"maxCharacters": 500}}},
            timeout=20,
        )
        if resp.status_code != 200:
            return f"Exa HTTP {resp.status_code}: {resp.text[:200]}"
        parts = []
        for i, r in enumerate(resp.json().get("results", []), 1):
            date = (r.get("publishedDate") or "")[:10]
            parts.append(f"{i}. [{r.get('title', '')}]({r.get('url', '')})"
                         f"{f' ({date})' if date else ''}\n{(r.get('text') or '')[:500]}\n")
        return "\n".join(parts) if parts else "No results found."
    except requests.Timeout:
        return "Exa search timed out (>20s)"
    except Exception as e:
        return f"Exa search error: {e}"


def _tavily_search(query: str, max_results: int) -> str:
    """Search via Tavily API. Returns structured results."""
    api_key = os.environ.get("TAVILY_API_KEYS") or os.environ.get("TAVILY_API_KEY", "")
    if not api_key:
        return "Error: No Tavily API key. Set TAVILY_API_KEYS or TAVILY_API_KEY."

    try:
        resp = requests.post(
            "https://api.tavily.com/search",
            json={
                "api_key": api_key,
                "query": query,
                "max_results": min(max_results, 10),
                "search_depth": "basic",
                "include_answer": True,
            },
            timeout=15,
        )
        if resp.status_code != 200:
            return f"Tavily HTTP {resp.status_code}: {resp.text[:200]}"

        data = resp.json()
        parts = []

        # Include Tavily's AI answer if available
        if data.get("answer"):
            parts.append(f"AI Summary: {data['answer']}\n")

        # Format results
        for i, r in enumerate(data.get("results", []), 1):
            title = r.get("title", "")
            url = r.get("url", "")
            content = r.get("content", "")[:500]
            parts.append(f"{i}. [{title}]({url})\n{content}\n")

        return "\n".join(parts) if parts else "No results found."
    except requests.Timeout:
        return "Tavily search timed out (>15s)"
    except Exception as e:
        return f"Tavily search error: {e}"


def execute_finance_news(query: str) -> str:
    """Keyword search over 东方财富's news archive, via akshare (free, no key).

    akshare calls it stock_news_em and documents a stock code, but the API is
    a plain keyword search; a stock NAME gives the cleanest results (a code
    also hits other codes and indexes — 000690 is also a 科创板 index)."""
    try:
        df = ak.stock_news_em(symbol=query.strip())
    except Exception as e:
        return f"finance_news error: {e}"
    if df is None or df.empty:
        return f"finance_news: no articles for {query!r}."
    parts = []
    for i, (_, r) in enumerate(df.iterrows(), 1):
        title = str(r["新闻标题"]).replace("<em>", "").replace("</em>", "")
        body = str(r["新闻内容"]).replace("<em>", "").replace("</em>", "").replace("\n", " ")
        parts.append(f"{i}. {str(r['发布时间'])[:16]} {r['文章来源']}｜{title}\n"
                     f"{body[:300]}\n{r['新闻链接']}\n")
    return f"东方财富新闻检索「{query}」（按相关度）:\n" + "\n".join(parts)


def execute_tool(name: str, input_data: dict) -> str:
    """Dispatch a tool call to its implementation."""
    if name == "web_fetch":
        return execute_web_fetch(
            url=input_data["url"],
            max_chars=input_data.get("maxChars", FETCH_MAX_CHARS),
        )
    elif name == "web_screenshot":
        # Only reachable from the Anthropic loop — the tool is declared in
        # ANTHROPIC_ONLY_TOOLS, never in TOOLS, so DeepSeek cannot call it.
        return execute_web_screenshot(url=input_data["url"])
    elif name == "web_search":
        return execute_web_search(
            query=input_data["query"],
            max_results=input_data.get("max_results", 5),
        )
    elif name == "finance_news":
        return execute_finance_news(query=input_data["query"])
    else:
        return f"Unknown tool: {name}"


# --- LLM call with tool loop ---

# Models that rejected `temperature` ("deprecated for this model", e.g. Fable 5)
# — remembered so we only pay the failed round-trip once per model.
_NO_TEMPERATURE_MODELS: set = set()


class EmptyStreamError(RuntimeError):
    """The stream ended without a message — the relay dropped the error."""


EMPTY_STREAM_RETRIES = 3
EMPTY_STREAM_BACKOFF_SEC = 15  # waits 15s, 30s, 45s


def _stream_final_message(client: anthropic.Anthropic, kwargs: dict):
    # The relay answers a rejected request with HTTP 200 and an SSE error, in
    # two shapes (found 2026-11-10 switching the daily run to Fable 5.2):
    #   `event: error` (no tools)  -> iterating raises it as APIStatusError;
    #   bare `data: {"type":"error"}` (with tools) -> the SDK drops the line,
    #   the stream just ends, and get_final_message() asserts with no text.
    with client.messages.stream(**kwargs) as stream:
        for _ in stream:
            pass
        try:
            return stream.get_final_message()
        except AssertionError:
            raise EmptyStreamError(
                f"stream for {kwargs.get('model')!r} ended with no message "
                "(relay error with no event name; its text is lost)") from None


def _anthropic_messages_create(client: anthropic.Anthropic, **kwargs):
    """Wrap Anthropic calls with a clearer model-availability error.

    Also drops `temperature` for models that no longer accept it (Fable 5
    returns 400 "`temperature` is deprecated for this model").

    Always streams. The SDK refuses a NON-streaming request whose max_tokens
    implies > 10 min ("Streaming is required…", above ~21k tokens) — so every
    MAX_OUTPUT_TOKENS (65536) call raised ValueError before reaching the
    network (found 2026-10-13 raising deep_report's 16384 cap). The final
    message is the same `Message` object create() returns.
    """
    if kwargs.get("model") in _NO_TEMPERATURE_MODELS:
        kwargs.pop("temperature", None)
    try:
        return _stream_final_message(client, kwargs)
    except anthropic.InternalServerError as exc:
        message = str(exc)
        if "No available Claude accounts support the requested model" in message:
            model = kwargs.get("model")
            raise ValueError(
                f"Anthropic model {model!r} is unavailable on the current relay. "
                "Set ANTHROPIC_MODEL in .env to a supported model."
            ) from exc
        raise
    except anthropic.APIStatusError as exc:
        # BadRequestError from the API; a plain APIStatusError (status 200)
        # when the relay wraps the same 400 in its SSE stream.
        if "temperature" in str(exc) and "deprecated" in str(exc):
            _NO_TEMPERATURE_MODELS.add(kwargs.get("model"))
            kwargs.pop("temperature", None)
            return _stream_final_message(client, kwargs)
        raise
    except EmptyStreamError:
        # The relay lost the error text. Two causes seen 2026-11-10: the
        # temperature 400 above (round 1 of every Fable run), and a passing
        # relay error mid-loop (noon run died in round 2; the same loop passed
        # on replay minutes later). The SDK's own 5xx retries never fire,
        # since the relay says 200. Retry a few times, loudly, then raise.
        model = kwargs.get("model")
        if "temperature" in kwargs:
            print(f"  [llm_client] empty stream from {model!r}; "
                  "retrying without temperature", file=sys.stderr)
            _NO_TEMPERATURE_MODELS.add(model)
            kwargs.pop("temperature")
            try:
                return _stream_final_message(client, kwargs)
            except EmptyStreamError:
                pass
        for attempt in range(1, EMPTY_STREAM_RETRIES + 1):
            wait = EMPTY_STREAM_BACKOFF_SEC * attempt
            print(f"  [llm_client] empty stream from {model!r} (relay error, "
                  f"text lost); retry {attempt}/{EMPTY_STREAM_RETRIES} in {wait}s",
                  file=sys.stderr)
            time.sleep(wait)
            try:
                return _stream_final_message(client, kwargs)
            except EmptyStreamError:
                if attempt == EMPTY_STREAM_RETRIES:
                    raise


# Stop reasons meaning "the model ran out of output budget": openai-compatible
# finish_reason "length", anthropic stop_reason "max_tokens".
TRUNCATED_STOPS = ("length", "max_tokens")


def _record_stop(meta: dict | None, stop, label: str) -> None:
    """A tool loop's final turn ends with no tool calls — which a cut-off reply
    also does. Without this the loop returned truncated text as a finished
    answer (2026-10-13: a 688018 deep-report revision lost §3/§4 mid-sentence
    and was published). Warn always; tell the caller through meta."""
    truncated = stop in TRUNCATED_STOPS
    if truncated:
        print(f"  WARNING: {label.strip() or 'llm'} reply cut off at max_tokens "
              f"(stop={stop}) — the text is incomplete", file=sys.stderr)
    if meta is not None:
        meta["stop_reason"] = stop
        meta["truncated"] = truncated


def _serialize_anthropic_content(content) -> list:
    """Convert SDK response blocks to API-safe dicts for re-sending.

    SDK >=0.84 emits `parsed_output` on streamed ParsedTextBlock (rejected by
    api.anthropic.com with 400 Extra inputs are not permitted) and `caller` on
    ToolUseBlock (rejected by Bedrock/relays).
    """
    out = []
    for b in content:
        if hasattr(b, "model_dump"):
            try:
                d = b.model_dump(exclude_none=True)
            except TypeError:
                d = b.model_dump()
        else:
            d = dict(b) if isinstance(b, dict) else b
        if isinstance(d, dict):
            d.pop("parsed_output", None)
            if d.get("type") == "tool_use":
                d.pop("caller", None)
        out.append(d)
    return out


def _anthropic_usage_tokens(usage) -> tuple[int, int, int, int]:
    """Return (total_input, output, cache_creation, cache_read) from usage.

    With prompt caching enabled, Anthropic's `usage.input_tokens` counts only
    uncached tokens after the last cache breakpoint; total input processed is
    input + cache_creation + cache_read.
    """
    uncached = getattr(usage, "input_tokens", 0) or 0
    cache_create = getattr(usage, "cache_creation_input_tokens", None) or 0
    cache_read = getattr(usage, "cache_read_input_tokens", None) or 0
    output = getattr(usage, "output_tokens", 0) or 0
    return uncached + cache_create + cache_read, output, cache_create, cache_read


def _run_tool_loop(
    client: anthropic.Anthropic,
    messages: list,
    model: str,
    max_tokens: int,
    temperature: float,
    tool_log: list,
    label: str = "",
    extra_tools: list | None = None,
    tool_executor=None,
    meta: dict | None = None,
) -> tuple[str, int, int, int]:
    """Run LLM with tool-use loop until final text response.

    extra_tools (Anthropic schema) + tool_executor(name, input) -> str | None
    let a caller add run-scoped tools (e.g. deep_report's stock_fundamentals)
    without exposing them to every pipeline. Executor returning None falls
    through to the global execute_tool dispatch.

    meta, when given, receives the final turn's stop (see _record_stop) and
    prompt-cache token totals when caching is active.

    Returns: (final_text, input_tokens, output_tokens, rounds)
    """
    total_input = 0
    total_output = 0
    total_cache_create = 0
    total_cache_read = 0

    for round_num in range(1, MAX_TOOL_ROUNDS + 1):
        print(f"  {label}round {round_num}...", file=sys.stderr, end="", flush=True)

        response = _anthropic_messages_create(client,
            model=model,
            max_tokens=max_tokens,
            temperature=temperature,
            # Automatic prompt caching: each tool round re-sends the ~80-100k
            # prompt + prior tool results; caching cuts repeat-round input cost.
            cache_control={"type": "ephemeral"},
            # ANTHROPIC_ONLY_TOOLS (web_screenshot) rides only in this loop:
            # these models are multimodal; the openai loop's (DeepSeek) is not
            # and must never see the tool.
            tools=TOOLS + ANTHROPIC_ONLY_TOOLS + list(extra_tools or []),
            messages=messages,
        )

        turn_in, turn_out, turn_cc, turn_cr = _anthropic_usage_tokens(response.usage)
        total_input += turn_in
        total_output += turn_out
        total_cache_create += turn_cc
        total_cache_read += turn_cr

        tool_use_blocks = [b for b in response.content if b.type == "tool_use"]
        text_blocks = [b for b in response.content if b.type == "text"]

        if not tool_use_blocks:
            final_text = "\n".join(b.text for b in text_blocks)
            cache_note = (
                f", cache w={total_cache_create} r={total_cache_read}"
                if (total_cache_create or total_cache_read)
                else ""
            )
            print(f" done ({total_input}+{total_output} tokens{cache_note})", file=sys.stderr)
            _record_stop(meta, getattr(response, "stop_reason", None), label)
            if meta is not None and (total_cache_create or total_cache_read):
                meta["cache_creation_input_tokens"] = total_cache_create
                meta["cache_read_input_tokens"] = total_cache_read
            messages.append({"role": "assistant", "content": _serialize_anthropic_content(response.content)})
            return final_text, total_input, total_output, round_num

        # Execute tool calls
        messages.append({"role": "assistant", "content": _serialize_anthropic_content(response.content)})

        tool_results = []
        for tool_block in tool_use_blocks:
            tool_name = tool_block.name
            tool_input = tool_block.input
            print(f" → {tool_name}({_summarize_input(tool_input)})", file=sys.stderr, end="", flush=True)

            result_text = tool_executor(tool_name, tool_input) if tool_executor else None
            if result_text is None:
                result_text = execute_tool(tool_name, tool_input)
            # A result may be a BLOCK LIST (web_screenshot returns image+text
            # blocks) rather than a str; log a size either way, and pass block
            # lists through as content untouched — the API accepts both shapes.
            if isinstance(result_text, list):
                logged_len = sum(len(b.get("source", {}).get("data", ""))
                                 + len(b.get("text", "")) for b in result_text)
            else:
                logged_len = len(result_text)
            entry = {
                "pass": label.strip(),
                "round": round_num,
                "tool": tool_name,
                "input": tool_input,
                "result_length": logged_len,
            }
            if err := web_search_error(tool_name, result_text):
                entry["error"] = err
            elif isinstance(result_text, str) and result_text.startswith(EXA_FALLBACK_MARK):
                entry["fallback"] = "exa"
            tool_log.append(entry)

            tool_results.append({
                "type": "tool_result",
                "tool_use_id": tool_block.id,
                "content": result_text,
            })

        messages.append({"role": "user", "content": tool_results})
        print("", file=sys.stderr)

    # Hit max rounds
    print(f"  WARNING: Hit max tool rounds ({MAX_TOOL_ROUNDS})", file=sys.stderr)
    final_text = ""
    for msg in reversed(messages):
        if msg["role"] == "assistant":
            if isinstance(msg["content"], list):
                for b in msg["content"]:
                    if hasattr(b, "text"):
                        final_text = b.text
                        break
            break
    if meta is not None and (total_cache_create or total_cache_read):
        meta["cache_creation_input_tokens"] = total_cache_create
        meta["cache_read_input_tokens"] = total_cache_read
    return final_text, total_input, total_output, MAX_TOOL_ROUNDS


def _run_anthropic_text_once(
    client: anthropic.Anthropic,
    messages: list,
    model: str,
    max_tokens: int,
    temperature: float,
    label: str = "",
) -> tuple[str, int, int, int]:
    """Run a single Anthropic response without tools."""
    print(f"  {label}round 1...", file=sys.stderr, end="", flush=True)
    response = _anthropic_messages_create(client,
        model=model,
        max_tokens=max_tokens,
        temperature=temperature,
        messages=messages,
    )
    final_text = "\n".join(getattr(block, "text", "") for block in response.content if getattr(block, "type", "") == "text")
    tin, tout, _, _ = _anthropic_usage_tokens(response.usage)
    print(f" done ({tin}+{tout} tokens)", file=sys.stderr)
    return final_text, tin, tout, 1


# --- OpenAI tool definitions (parallel to Anthropic TOOLS) ---

OPENAI_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "web_fetch",
            "description": (
                "Fetch and extract readable content from a URL (HTML → text). "
                "Use for specific news articles, stock pages, financial portals."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "url": {"type": "string", "description": "HTTP or HTTPS URL to fetch."},
                    "maxChars": {"type": "integer", "description": f"Max chars to return (default {FETCH_MAX_CHARS})."},
                },
                "required": ["url"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "web_search",
            "description": (
                "Search the web (Tavily; Exa when Tavily fails). Returns structured results with titles, "
                "URLs, and content snippets. Use for market-wide news, sector analysis, macro events and "
                "non-Chinese sources. For one A-share company's news, use finance_news first."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Search query in Chinese or English."},
                    "max_results": {"type": "integer", "description": "Number of results (default 5, max 10)."},
                },
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "finance_news",
            "description": FINANCE_NEWS_DESCRIPTION,
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": FINANCE_NEWS_QUERY_HINT},
                },
                "required": ["query"],
            },
        },
    },
]


def anthropic_tool_to_openai(tool: dict) -> dict:
    """Convert an Anthropic tool definition to the OpenAI function schema."""
    return {
        "type": "function",
        "function": {
            "name": tool["name"],
            "description": tool["description"],
            "parameters": tool["input_schema"],
        },
    }


def _as_dict(obj) -> dict:
    """Best-effort object-to-dict helper for SDK models with provider-specific fields."""
    if obj is None:
        return {}
    if isinstance(obj, dict):
        return obj
    if hasattr(obj, "model_dump"):
        return obj.model_dump(exclude_none=True)
    if hasattr(obj, "dict"):
        return obj.dict(exclude_none=True)
    return {k: v for k, v in vars(obj).items() if v is not None}


def _openai_assistant_message_to_param(msg) -> dict:
    """Serialize assistant messages while preserving provider-specific fields.

    DeepSeek V4 Pro in thinking mode requires `reasoning_content` to be
    passed back on the next request when the assistant message also contains
    tool calls. The OpenAI Python SDK model does not expose that field in its
    typed schema, but it is retained in `model_extra` / dumped dicts. Preserve
    it here instead of rebuilding only standard OpenAI fields.
    """
    dumped = _as_dict(msg)
    out = {"role": "assistant", "content": dumped.get("content") or ""}
    if dumped.get("tool_calls"):
        out["tool_calls"] = dumped["tool_calls"]
    reasoning = dumped.get("reasoning_content")
    if not reasoning and hasattr(msg, "model_extra") and isinstance(msg.model_extra, dict):
        reasoning = msg.model_extra.get("reasoning_content")
    if reasoning:
        out["reasoning_content"] = reasoning
    return out


def _run_openai_tool_loop(
    client: openai.OpenAI,
    messages: list,
    model: str,
    max_tokens: int,
    temperature: float,
    tool_log: list,
    label: str = "",
    extra_tools: list | None = None,
    tool_executor=None,
    meta: dict | None = None,
) -> tuple[str, int, int, int]:
    """Run OpenAI LLM with tool-use loop until final text response.

    extra_tools are given in ANTHROPIC schema (converted here) so callers
    define a run-scoped tool once for both providers; see _run_tool_loop.
    meta, when given, receives the final turn's stop: see _record_stop.

    Returns: (final_text, input_tokens, output_tokens, rounds)
    """
    total_input = 0
    total_output = 0
    tools = OPENAI_TOOLS + [anthropic_tool_to_openai(t) for t in (extra_tools or [])]

    for round_num in range(1, MAX_TOOL_ROUNDS + 1):
        print(f"  {label}round {round_num}...", file=sys.stderr, end="", flush=True)

        response = client.chat.completions.create(
            model=model,
            max_tokens=max_tokens,
            temperature=temperature,
            tools=tools,
            messages=messages,
        )

        choice = response.choices[0]
        usage = response.usage or type("U", (), {"prompt_tokens": 0, "completion_tokens": 0})()
        total_input += usage.prompt_tokens
        total_output += usage.completion_tokens

        msg = choice.message
        tool_calls = msg.tool_calls or []

        if not tool_calls:
            # Final text response
            final_text = msg.content or ""
            print(f" done ({total_input}+{total_output} tokens)", file=sys.stderr)
            _record_stop(meta, getattr(choice, "finish_reason", None), label)
            messages.append({"role": "assistant", "content": final_text})
            return final_text, total_input, total_output, round_num

        # Append assistant message with tool calls.
        # Preserve provider-specific fields (notably DeepSeek's reasoning_content)
        # so the next tool-result request is valid in thinking mode.
        messages.append(_openai_assistant_message_to_param(msg))

        # Execute tool calls
        for tc in tool_calls:
            tool_name = tc.function.name
            try:
                tool_input = json.loads(tc.function.arguments)
            except json.JSONDecodeError:
                tool_input = {}

            print(f" → {tool_name}({_summarize_input(tool_input)})", file=sys.stderr, end="", flush=True)

            result_text = tool_executor(tool_name, tool_input) if tool_executor else None
            if result_text is None:
                result_text = execute_tool(tool_name, tool_input)
            entry = {
                "pass": label.strip(),
                "round": round_num,
                "tool": tool_name,
                "input": tool_input,
                "result_length": len(result_text),
            }
            if err := web_search_error(tool_name, result_text):
                entry["error"] = err
            elif isinstance(result_text, str) and result_text.startswith(EXA_FALLBACK_MARK):
                entry["fallback"] = "exa"
            tool_log.append(entry)

            messages.append({
                "role": "tool",
                "tool_call_id": tc.id,
                "content": result_text,
            })

        print("", file=sys.stderr)

    # Hit max rounds
    print(f"  WARNING: Hit max tool rounds ({MAX_TOOL_ROUNDS})", file=sys.stderr)
    # Return last assistant text
    for msg_item in reversed(messages):
        if msg_item.get("role") == "assistant" and msg_item.get("content"):
            return msg_item["content"], total_input, total_output, MAX_TOOL_ROUNDS
    return "", total_input, total_output, MAX_TOOL_ROUNDS


OPENAI_MODEL = _get_env_value("OPENAI_MODEL", "LLM_OPENAI_MODEL", default="gpt-5.4") or "gpt-5.4"
OPENAI_MODEL_LABEL = _get_env_value("OPENAI_MODEL_LABEL", default=OPENAI_MODEL) or OPENAI_MODEL
GPT_TIMEOUT = 120  # seconds — no more hanging

# Completion budget for every LLM entry point. Reasoning models bill their
# thinking against this same ceiling, so it has to cover CoT *and* the answer.
# At 16384 the 2026-08-26 noon run spent the whole budget reasoning and emitted
# 0 chars — both passes reported exactly 16384 output tokens, Phase 2 could not
# parse an empty string, and the run died before writing a manifest. The
# pressure builds silently as LEARNINGS.md grows the prompt each session
# (63333 in on 08-20 → 73225 on 08-26), so a fixed cap is a deadline.
# 65536 is the endpoint's accepted ceiling, probed 2026-08-26. Taking it whole
# costs nothing: the cap truncates, it does not reserve, and billing follows
# tokens actually generated.
MAX_OUTPUT_TOKENS = 65536


def normalize_llm_provider(provider: str | None = None) -> str:
    """Normalize provider aliases to one of: openai, hybrid, anthropic."""
    raw = (provider or _get_env_value("LLM_PROVIDER", default=DEFAULT_PROVIDER) or DEFAULT_PROVIDER).strip().lower()
    aliases = {
        "gpt": "openai",
        "gpt-5.4": "openai",
        "deepseek": "openai",
        "deepseek-v4": "openai",
        "deepseek-v4-pro": "openai",
        "deepseek-v4-flash": "openai",
        "openai": "openai",
        "hybrid": "hybrid",
        "claude+gpt": "hybrid",
        "anthropic": "anthropic",
        "claude": "anthropic",
    }
    normalized = aliases.get(raw)
    if not normalized:
        valid = ", ".join(sorted(set(aliases.values())))
        raise ValueError(f"Unknown LLM provider: {provider!r}. Use one of: {valid}")
    return normalized


ANTHROPIC_OFFICIAL_URL = "https://api.anthropic.com"


def _build_anthropic_client() -> anthropic.Anthropic:
    bz_key = _get_env_value("BZ_CLAUDE_API_KEY")
    if bz_key:
        # Direct official Anthropic API key: always target api.anthropic.com so
        # third-party relay settings in ~/.claude/settings.json (or a parent
        # Claude Code shell) cannot hijack base_url or leak a Bearer token.
        api_key = bz_key
        base_url = ANTHROPIC_OFFICIAL_URL
    else:
        api_key = _get_env_value("ANTHROPIC_AUTH_TOKEN", "ANTHROPIC_API_KEY")
        if not api_key:
            raise ValueError(
                "No Anthropic API key found. Set BZ_CLAUDE_API_KEY, ANTHROPIC_AUTH_TOKEN, "
                "or ANTHROPIC_API_KEY, or provide them in ~/.claude/settings.json."
            )
        base_url = _get_env_value(
            "ANTHROPIC_API_URL",
            "ANTHROPIC_BASE_URL",
            default=ANTHROPIC_OFFICIAL_URL,
        )
    proxy = _relay_proxy(base_url)
    if proxy:
        print(f"[llm_client] Anthropic API ({base_url}) via proxy {proxy}", file=sys.stderr)
        client = anthropic.Anthropic(
            base_url=base_url,
            api_key=api_key,
            http_client=anthropic.DefaultHttpxClient(proxy=proxy),
        )
    else:
        client = anthropic.Anthropic(base_url=base_url, api_key=api_key)
    if bz_key and hasattr(client, "auth_token"):
        # The SDK auto-populates auth_token from os.environ["ANTHROPIC_AUTH_TOKEN"],
        # which would send a stale relay Authorization: Bearer header alongside X-Api-Key.
        client.auth_token = None
    return client


def _relay_proxy(base_url: str) -> str | None:
    """ANTHROPIC_PROXY, if it is set and can reach the Anthropic endpoint; else None.

    Only Anthropic traffic goes through ANTHROPIC_PROXY; DeepSeek and domestic
    data sources stay direct. Any HTTP answer through the proxy counts as
    reachable (api.anthropic.com returns 404 on /, relays return 401 without a
    key). A proxy that cannot reach the endpoint is skipped with a warning, so
    a dead proxy falls back to the direct path.
    """
    proxy = _get_env_value("ANTHROPIC_PROXY")
    if not proxy:
        return None
    try:
        requests.get(base_url, proxies={"http": proxy, "https": proxy}, timeout=5)
    except requests.RequestException as e:
        print(f"[llm_client] ⚠️ ANTHROPIC_PROXY {proxy} cannot reach {base_url} "
              f"({type(e).__name__}) — calling Anthropic directly", file=sys.stderr)
        return None
    return proxy


def _build_openai_client() -> openai.OpenAI:
    api_key = _get_env_value("OPENAI_API_KEY")
    if not api_key:
        raise ValueError("No OpenAI API key found. Set OPENAI_API_KEY.")
    base_url = _get_env_value("OPENAI_BASE_URL", default="https://api.openai.com/v1")
    return openai.OpenAI(api_key=api_key, base_url=base_url)


def build_gpt_prompt(analyst_md: str, summary: str, claude_memo: str) -> str:
    """Build the condensed prompt for GPT's decision-making pass."""
    return f"""# Decision Instructions

{analyst_md}

---

# Market Data Summary

{summary}

---

# Research Analysis (by Claude)

The following research memo was produced by a senior analyst who reviewed
the full market data, ran web searches for catalysts/news, and formed
preliminary views. Review it critically.

{claude_memo}

---

# Your Task

You are the portfolio manager making final decisions. Based on the research
above and the market data summary:

1. Critically evaluate the analyst's recommendations
2. Check for confirmation bias, recency bias, or missing risk factors
3. Make your final decisions
4. Output ONLY valid JSON starting with {{ — no markdown, no explanation
5. Follow the exact JSON schema specified in the Decision Instructions above
"""


def build_summary(phase1_data: dict) -> str:
    """Condense phase1 data (~250KB) into ~5-10KB for GPT.

    Handles both the actual Phase 1 schema (dict indices, {top5,bottom5} sectors,
    'positions' key, 'price' in position_prices, structured iv_sentiment) and
    any future normalized schema.
    """
    sections = []

    # Data-quality banner FIRST: if screening data is stale/degraded the
    # model must know before it reads a single number below.
    _health = phase1_data.get("db_health") or {}
    if _health.get("warnings"):
        sections.append(
            "## ⚠️ 数据质量警报 (Data Quality)\n"
            + "\n".join(f"- {w}" for w in _health["warnings"])
            + "\n- 提示: 数据陈旧/降级时, 下方所有指标以最近可用交易日为准; "
              "新开仓决策应据此更保守 (信号可能滞后), 但持仓风控规则照常执行。"
        )

    def _fmt_num(value):
        return f"{value:,}" if isinstance(value, (int, float)) else value

    def _format_iv_proxy(proxy: dict | None) -> str:
        if not isinstance(proxy, dict):
            return ""
        name = proxy.get("primary_name") or proxy.get("primary_underlying")
        rank = proxy.get("iv_rank")
        sizing = proxy.get("sizing")
        if not name or rank in (None, ""):
            return ""
        return f", iv_proxy={name} IVR={float(rank)*100:.1f}% ({sizing})"

    # Portfolio snapshot (may be None in raw Phase 1 — built later by run_daily)
    pf = phase1_data.get("portfolio") or {}
    if pf:
        reserve_line = ""
        if pf.get("minCashPct") is not None or pf.get("deployableCash") is not None:
            reserve_line = (
                f"\n- Reserve cash: {pf.get('minCashPct', '?')}% / "
                f"Min cash: {_fmt_num(pf.get('minCashValue', '?'))} / "
                f"Deployable: {_fmt_num(pf.get('deployableCash', '?'))}"
            )
        sections.append(
            "## Portfolio Snapshot\n"
            f"- Equity: {pf.get('totalEquity', '?'):,} / Cash: {pf.get('cash', '?'):,} ({pf.get('cashPct', '?')}%)\n"
            f"- Positions: {pf.get('positionsUsed', 0)}/{pf.get('positionsMax', 10)}\n"
            f"- Unrealized P&L: {pf.get('unrealizedPnl', 0):,} | Realized: {pf.get('realizedPnl', 0):,}\n"
            f"- Total return: {pf.get('totalReturnPct', 0)}%"
            f"{reserve_line}"
        )

    entry_regime = phase1_data.get("entry_regime") or {}
    if entry_regime:
        sections.append(
            "## Entry Regime\n"
            f"- Regime: {entry_regime.get('regime', '?')}\n"
            f"- Allow new positions: {entry_regime.get('allow_new_positions', False)}\n"
            f"- Sizing multiplier: {entry_regime.get('sizing_multiplier', 1.0)}x\n"
            f"- Reason: {entry_regime.get('reason', '')}"
        )

    events = phase1_data.get("events") or {}
    if events.get("dated") or events.get("ongoing"):
        rw = events.get("risk_window", {})
        lines = ["## 未来事件窗口 (Foreseeable Events)",
                 f"- 风险档: {rw.get('level', '?')} — {rw.get('advice', '')}"]
        for e in events.get("dated", [])[:8]:
            rel = "[结果已出·影响待落地] " if e.get("released") else ""
            lines.append(f"- {e.get('a_share_impact_date')} (T-{e.get('days_until_impact')}) "
                         f"[{e.get('impact')}] {rel}{e.get('name')} — {e.get('notes', '')}")
        for e in events.get("ongoing", []):
            lines.append(f"- 持续中 [{e.get('impact')}] {e.get('name')} — {e.get('notes', '')}")
        settled = ([e for e in events.get("dated", []) if e.get("released")]
                   + list(events.get("recent", []))[:5])
        if settled:
            lines.append("")
            lines.append("### 已公布事件——必须检索结果 (event results, MANDATORY)")
            lines.append("以下日历事件的数据已经公布。对每一条, 用 web_search 查出实际结果"
                         "(实际值 vs 预期值), 并在 market_summary 中用一句话给出"
                         "「结果 + 对A股的含义」——不许只说'关注XX事件', 事件已经发生了:")
            for e in settled:
                lines.append(f"- {e.get('date')} {e.get('name')}"
                             f"（A股影响日 {e.get('a_share_impact_date')}）")
        st = events.get("fomc_next_session_stats")
        if st:
            lines.append(f"- 实测: FOMC决议次日A股 n={st.get('n')} 中 "
                         f"{st.get('sessions_negative')} 次收跌, 平均EW {st.get('mean_ew_ret_pct')}% "
                         f"({st.get('note', '')})")
        sections.append("\n".join(lines))

    # Recent exits: the model must not re-buy a name it just stopped out of
    # without saying why this time is different (2026-08-13). Measured record
    # of re-entries: scripts/reentry.py (printed live in the prompt by run_daily).
    exits = phase1_data.get("recent_exits") or []
    if exits:
        lines = ["## 近期已平仓 (last 14 days — 我们自己刚卖出的标的)",
                 "若今日候选中出现下列代码, 这是**重入**: 必须在 reason 里明确"
                 "「上次为何离场、这次有何不同」(价位/形态/催化变了什么); 说不出差别就不要买。"]
        for e in exits[:8]:
            slot = {"noon": "午盘", "afternoon": "收盘"}.get(e.get("exitSlot") or "", "")
            lines.append(
                f"- {e['exitDate']}{slot} 卖出 {e['code']} {e['name']} "
                f"@{e.get('exitPrice')} ({e.get('returnPct')}%, 持有{e.get('holdingDays')}天, "
                f"入场{e.get('entryPrice')}) — {str(e.get('exitReason', ''))[:120]}")
        sections.append("\n".join(lines))

    # Market indices — dict (actual) or list
    market = phase1_data.get("market") or {}
    indices = market.get("indices") or {}
    if indices:
        idx_lines = ["## Market Indices"]
        if isinstance(indices, dict):
            for name, info in indices.items():
                if isinstance(info, dict):
                    idx_lines.append(f"- {name}: {info.get('close', '?')} ({info.get('change_pct', '?')}%)")
        elif isinstance(indices, list):
            for idx in indices:
                name = idx.get("name", idx.get("code", "?"))
                idx_lines.append(f"- {name}: {idx.get('close', '?')} ({idx.get('change_pct', '?')}%)")
        sections.append("\n".join(idx_lines))

    # Breadth
    breadth = market.get("breadth") or {}
    if breadth:
        up = breadth.get("up", 0)
        down = breadth.get("down", 0)
        ratio = f"{up/down:.1f}:1" if down > 0 else "N/A"
        sections.append(f"## Breadth\n- Up: {up} / Down: {down} / Ratio: {ratio}")

    # Sectors — {top5, bottom5} (actual) or flat list
    sector_data = market.get("sectors") or {}
    if sector_data:
        lines = ["## Sectors"]
        if isinstance(sector_data, dict):
            for label in ("top5", "bottom5"):
                items = sector_data.get(label, [])
                if items:
                    lines.append(f"\n**{label}:**")
                    for s in items:
                        name = s.get("板块名称", s.get("name", "?"))
                        chg = s.get("涨跌幅", s.get("change_pct", "?"))
                        lines.append(f"- {name}: {chg}%")
        elif isinstance(sector_data, list):
            for s in sector_data[:10]:
                lines.append(f"- {s.get('name', '?')}: {s.get('change_pct', '?')}%")
        sections.append("\n".join(lines))

    # 申万二级 5-day ranking (sector_rank.py): what ANALYST.md Rule 1 needs
    rank = phase1_data.get("sector_rank") or {}
    if rank.get("error"):
        sections.append(f"## Sector Rank (5d)\n- UNAVAILABLE: {rank['error']}")
    elif rank:
        lines = [f"## Sector Rank (5d) — {rank['basis']}, as of {rank['asof']}, "
                 f"n={rank['n']}, hot {rank['hot']}, cold {rank['cold']}"]
        for label in ("top", "bottom"):
            lines.append(f"**{label}:** " + ", ".join(
                f"#{x['rank5']} {x['name']} {x['ret5']:+.1f}% (20d {x['ret20']}%)"
                for x in rank.get(label, [])))
        for code, st in (rank.get("stocks") or {}).items():
            if st.get("band") == "cold":
                lines.append(f"- {code} {st['sector']}: #{st['rank5']} cold "
                             f"{st['cold_days']} sessions running")
        if rank.get("note"):
            lines.append(f"- note: {rank['note']}")
        sections.append("\n".join(lines))

    # Strategy pool — compact table
    pool = (phase1_data.get("strategy_pool") or {}).get("stocks", [])
    if pool:
        # The pool gate has a floor (INTERSECT_MIN_RPS) but no ceiling, so most
        # of it sits above the RPS band ANALYST.md Rule 2 permits — 26 of 45 on
        # 2026-08-27. Rule 2 already says "Above 95%: Skip … empirically
        # load-bearing", but this table showed a bare number and left the model
        # to re-derive that every run. Say it here instead.
        lines = ["## Strategy Pool",
                 "> `OVER-EXTENDED` = RPS120 > 95. ANALYST.md Rule 2: skip these "
                 "unless the catalyst is exceptional — top-of-pool RPS has "
                 "NEGATIVE forward returns at every horizon.",
                 "| Code | Name | RPS120 | RPS20 | PE | MCap | Flag |",
                 "|---|---|---|---|---|---|---|"]
        for s in pool:
            rps120 = s.get("rps120")
            flag = ("OVER-EXTENDED"
                    if isinstance(rps120, (int, float)) and rps120 > 95 else "")
            lines.append(
                f"| {s.get('code', '?')} | {s.get('name', '?')} "
                f"| {s.get('rps120', '?')} | {s.get('rps20', '?')} "
                f"| {s.get('pe', '?')} | {s.get('market_cap', '?')} | {flag} |"
            )
        sections.append("\n".join(lines))

    # Enriched candidates — try both keys
    enriched = phase1_data.get("enriched") or phase1_data.get("enriched_candidates") or []
    if enriched:
        lines = ["## Enriched Candidates"]
        for c in enriched:
            # Get sector from industries list if present
            sector = c.get("sector", "?")
            if sector == "?" and c.get("industries"):
                industries = c["industries"]
                sector = industries[0].get("name", "?") if industries else "?"
            iv_proxy = _format_iv_proxy(c.get("iv_proxy"))
            lines.append(
                f"- **{c.get('code', '?')} {c.get('name', '?')}**: "
                f"PE={c.get('pe', '?')}, "
                f"dist_ma5={c.get('dist_ma5_pct', '?')}%, "
                f"dist_ma10={c.get('dist_ma10_pct', '?')}%, "
                f"dist_ma20={c.get('dist_ma20_pct', '?')}%, "
                f"sector={sector}{iv_proxy}"
            )
        sections.append("\n".join(lines))

    # Positions — try both keys
    positions = phase1_data.get("positions") or phase1_data.get("active_positions") or []
    if positions:
        lines = ["## Active Positions"]
        for p in positions:
            iv_proxy = _format_iv_proxy(p.get("iv_proxy"))
            lines.append(
                f"- **{p.get('code', '?')} {p.get('name', '?')}**: "
                f"entry={p.get('entryPrice', '?')} on {p.get('entryDate', '?')}, "
                f"stop={p.get('stopLoss', '?')}, target={p.get('targetPrice', '?')}, "
                f"sector={p.get('sector', '?')}{iv_proxy}"
            )
        sections.append("\n".join(lines))

    # Position prices — handle both 'price' and 'current_price'
    pos_prices = phase1_data.get("position_prices") or {}
    if pos_prices:
        lines = ["## Position Prices (live)"]
        for code, info in pos_prices.items():
            if isinstance(info, dict):
                price = info.get("price", info.get("current_price", "?"))
                chg = info.get("change_pct", "?")
                lines.append(f"- {code} ({info.get('name', '')}): {price} ({chg}%)")
            else:
                lines.append(f"- {code}: {info}")
        sections.append("\n".join(lines))

    # IV Sentiment — structured format
    iv = phase1_data.get("iv_sentiment") or {}
    if iv:
        lines = ["## IV Sentiment"]
        overall = iv.get("overall_sentiment")
        if isinstance(overall, dict):
            based_on = overall.get("based_on") or []
            basket = f", Core Basket: {','.join(based_on)}" if based_on else ""
            lines.append(
                f"- Signal: {overall.get('signal', '?')}, "
                f"Avg IV Rank: {overall.get('avg_iv_rank', '?')}, "
                f"Avg IV Percentile: {overall.get('avg_iv_percentile', '?')}{basket}"
            )
            if overall.get("implication"):
                lines.append(f"- Implication: {overall['implication']}")
        etf_data = iv.get("etf_iv_data", [])
        if etf_data:
            for etf in etf_data:
                if isinstance(etf, dict):
                    lines.append(
                        f"- {etf.get('name', etf.get('underlying', '?'))}: "
                        f"IV={etf.get('current_iv', '?')}, "
                        f"IVRank={etf.get('iv_rank', '?')}, "
                        f"{etf.get('interpretation', '')}"
                    )
        sections.append("\n".join(lines))

    gex = phase1_data.get("gex") or {}
    if gex.get("etf_gex_data"):
        lines = ["## Gamma敞口 (GEX, ETF期权做市对冲状态)"]
        o = gex.get("overall", {})
        lines.append(f"- 综合: {o.get('signal', '?')} "
                     f"(净负gamma标的: {o.get('net_negative', '?')}; "
                     f"现价处剖面零轴下方: {o.get('below_flip', '?')})")
        if o.get("implication"):
            lines.append(f"- 含义: {o['implication']}")
        # Same null-safe rendering as the report — see fetch_gex.fmt_dist.
        from fetch_gex import fmt_dist, fmt_flip
        for s in gex["etf_gex_data"]:
            lines.append(
                f"- {s.get('name', '?')}: 净GEX{s.get('total_net_gex'):.3g} "
                f"→ {s.get('regime')}; 现价{s.get('spot')} vs 剖面零轴"
                f"{fmt_flip(s)} ({fmt_dist(s)}, "
                f"{s.get('spot_vs_flip') or '剖面不可得'}); put墙{s.get('put_wall')}/"
                f"call墙{s.get('call_wall')}")
        lines.append("- 用法: 判读以净GEX符号为准(正=压制/负=放大); 剖面零轴位置是"
                     "结构参考; 墙位是对冲盘的磁吸/阻力参考。此为顾问性状态, 无机械规则。")
        sections.append("\n".join(lines))

    return "\n\n".join(sections)


def _call_anthropic_only(
    prompt: str,
    model: str = DEFAULT_MODEL,
    max_tokens: int = MAX_OUTPUT_TOKENS,
    temperature: float = 0.3,
    output_dir: Path | None = None,
) -> dict:
    """Claude-only path: full prompt + tools + JSON refine."""
    client = _build_anthropic_client()
    messages = [{"role": "user", "content": prompt}]
    tool_log = []
    start_time = time.time()

    print("  [Pass 1] Claude analysis...", file=sys.stderr)
    loop_meta: dict = {}
    pass1_text, in1, out1, rounds1 = _run_tool_loop(
        client, messages, model, max_tokens, temperature, tool_log, label="P1 ",
        meta=loop_meta,
    )
    if output_dir:
        output_dir.mkdir(parents=True, exist_ok=True)
        (output_dir / "claude_response.txt").write_text(pass1_text, encoding="utf-8")

    claude_json = _parse_json_from_text(pass1_text)
    primary_text = pass1_text
    total_input = in1
    total_output = out1
    total_rounds = rounds1

    if not claude_json:
        print("  [Pass 1b] Claude JSON refine...", file=sys.stderr)
        messages.append({"role": "user", "content": REFINE_PROMPT})
        fb_text, fb_in, fb_out, fb_rounds = _run_anthropic_text_once(
            client, messages, model, max_tokens, temperature, label="P1b "
        )
        if output_dir:
            (output_dir / "claude_refine.txt").write_text(fb_text, encoding="utf-8")
        claude_json = _parse_json_from_text(fb_text)
        total_input += fb_in
        total_output += fb_out
        total_rounds += fb_rounds
        if claude_json:
            primary_text = fb_text
            print("  Claude JSON extracted", file=sys.stderr)
        else:
            print("  WARNING: Claude produced no valid JSON", file=sys.stderr)

    result = {
        "text": primary_text,
        "claude_memo": pass1_text,
        "claude_json": claude_json,
        "gpt_json": {},
        "fallback_used": not bool(claude_json),
        "tool_calls": tool_log,
        "input_tokens": total_input,
        "output_tokens": total_output,
        "rounds": total_rounds,
        "duration_sec": round(time.time() - start_time, 1),
        "provider": "anthropic",
        "decision_source": "Claude primary",
        "primary_model": model,
    }
    if "cache_creation_input_tokens" in loop_meta or "cache_read_input_tokens" in loop_meta:
        result["cache_creation_input_tokens"] = loop_meta.get("cache_creation_input_tokens", 0)
        result["cache_read_input_tokens"] = loop_meta.get("cache_read_input_tokens", 0)
    return result


def _call_openai_only(
    prompt: str,
    max_tokens: int = MAX_OUTPUT_TOKENS,
    temperature: float = 0.3,
    output_dir: Path | None = None,
) -> dict:
    """GPT-only path: full prompt + tools + JSON refine."""
    client = _build_openai_client()
    messages = [{"role": "user", "content": prompt}]
    tool_log = []
    start_time = time.time()

    print(f"  [Pass 1] {OPENAI_MODEL_LABEL} analysis...", file=sys.stderr)
    pass1_text, in1, out1, rounds1 = _run_openai_tool_loop(
        client, messages, OPENAI_MODEL, max_tokens, temperature, tool_log, label="P1 "
    )
    if output_dir:
        output_dir.mkdir(parents=True, exist_ok=True)
        (output_dir / "gpt_response.txt").write_text(pass1_text, encoding="utf-8")

    gpt_json = _parse_json_from_text(pass1_text)
    primary_text = pass1_text
    total_input = in1
    total_output = out1
    total_rounds = rounds1

    if not gpt_json:
        print(f"  [Pass 1b] {OPENAI_MODEL_LABEL} JSON refine...", file=sys.stderr)
        messages.append({"role": "user", "content": REFINE_PROMPT})
        refine_text, refine_in, refine_out, refine_rounds = _run_openai_tool_loop(
            client, messages, OPENAI_MODEL, max_tokens, temperature, tool_log, label="P1b "
        )
        if output_dir:
            (output_dir / "gpt_refine.txt").write_text(refine_text, encoding="utf-8")
        gpt_json = _parse_json_from_text(refine_text)
        total_input += refine_in
        total_output += refine_out
        total_rounds += refine_rounds
        if gpt_json:
            primary_text = refine_text
            print("  OpenAI-compatible JSON extracted", file=sys.stderr)
        else:
            print("  WARNING: OpenAI-compatible model produced no valid JSON", file=sys.stderr)

    return {
        "text": primary_text,
        "claude_memo": "",
        "claude_json": {},
        "gpt_json": gpt_json,
        "fallback_used": not bool(gpt_json),
        "tool_calls": tool_log,
        "input_tokens": total_input,
        "output_tokens": total_output,
        "rounds": total_rounds,
        "duration_sec": round(time.time() - start_time, 1),
        "provider": "openai",
        "decision_source": f"{OPENAI_MODEL_LABEL} primary",
        "primary_model": OPENAI_MODEL,
    }


def _call_hybrid(
    prompt: str,
    model: str = DEFAULT_MODEL,
    max_tokens: int = MAX_OUTPUT_TOKENS,
    temperature: float = 0.3,
    output_dir: Path | None = None,
    phase1_data: dict | None = None,
) -> dict:
    """Claude research + GPT final decision."""
    client = _build_anthropic_client()
    messages = [{"role": "user", "content": prompt}]
    tool_log = []
    start_time = time.time()

    print("  [Pass 1] Claude research...", file=sys.stderr)
    loop_meta: dict = {}
    pass1_text, in1, out1, rounds1 = _run_tool_loop(
        client, messages, model, max_tokens, temperature, tool_log, label="P1 ",
        meta=loop_meta,
    )
    if output_dir:
        output_dir.mkdir(parents=True, exist_ok=True)
        (output_dir / "claude_memo.txt").write_text(pass1_text, encoding="utf-8")

    claude_json = _parse_json_from_text(pass1_text)
    if not claude_json:
        print("  [Pass 1b] Claude fallback JSON...", file=sys.stderr)
        messages.append({"role": "user", "content": REFINE_PROMPT})
        fb_text, fb_in, fb_out, fb_rounds = _run_anthropic_text_once(
            client, messages, model, max_tokens, temperature, label="P1b "
        )
        claude_json = _parse_json_from_text(fb_text)
        in1 += fb_in
        out1 += fb_out
        rounds1 += fb_rounds
        if output_dir:
            (output_dir / "claude_fallback.txt").write_text(fb_text, encoding="utf-8")
        if claude_json:
            print("  Claude fallback JSON extracted", file=sys.stderr)
        else:
            print("  WARNING: Claude fallback also produced no valid JSON", file=sys.stderr)

    total_input = in1
    total_output = out1
    total_rounds = rounds1
    gpt_text = ""
    gpt_json = {}
    fallback_used = False

    openai_key = _get_env_value("OPENAI_API_KEY")
    if openai_key and phase1_data:
        try:
            oai_client = _build_openai_client()
            analyst_md = (Path(__file__).parent.parent / "agents" / "ANALYST.md").read_text(encoding="utf-8")
            summary = build_summary(phase1_data)
            gpt_prompt = build_gpt_prompt(analyst_md, summary, pass1_text)

            print(f"  [Pass 2] {OPENAI_MODEL_LABEL} decision...", file=sys.stderr)
            print(f"    GPT prompt: ~{len(gpt_prompt)//1000}KB", file=sys.stderr)

            response = oai_client.chat.completions.create(
                model=OPENAI_MODEL,
                messages=[{"role": "user", "content": gpt_prompt}],
                max_tokens=max_tokens,
                temperature=temperature,
                timeout=GPT_TIMEOUT,
            )
            gpt_text = response.choices[0].message.content or ""
            usage = response.usage or type("U", (), {"prompt_tokens": 0, "completion_tokens": 0})()
            total_input += usage.prompt_tokens
            total_output += usage.completion_tokens
            total_rounds += 1

            print(f"    done ({usage.prompt_tokens}+{usage.completion_tokens} tokens)", file=sys.stderr)

            if output_dir:
                (output_dir / "gpt_response.txt").write_text(gpt_text, encoding="utf-8")

            gpt_json = _parse_json_from_text(gpt_text)
            if not gpt_json:
                print("  WARNING: Could not parse OpenAI-compatible model response as JSON", file=sys.stderr)
        except Exception as e:
            print(f"  WARNING: {OPENAI_MODEL_LABEL} pass failed: {e}", file=sys.stderr)
    elif not openai_key:
        print("  [Skip] No OPENAI_API_KEY — Claude-only fallback within hybrid mode", file=sys.stderr)
    elif not phase1_data:
        print("  [Skip] No phase1_data — Claude-only fallback within hybrid mode", file=sys.stderr)

    if gpt_json:
        primary_text = gpt_text
        decision_source = f"{OPENAI_MODEL_LABEL} primary"
        fallback_used = False
    else:
        primary_text = pass1_text
        decision_source = "Claude fallback"
        fallback_used = True
        if claude_json:
            print("  Using Claude fallback JSON", file=sys.stderr)
        else:
            print("  WARNING: Neither GPT nor Claude produced valid JSON", file=sys.stderr)

    result = {
        "text": primary_text,
        "claude_memo": pass1_text,
        "claude_json": claude_json,
        "gpt_json": gpt_json,
        "fallback_used": fallback_used,
        "tool_calls": tool_log,
        "input_tokens": total_input,
        "output_tokens": total_output,
        "rounds": total_rounds,
        "duration_sec": round(time.time() - start_time, 1),
        "provider": "hybrid",
        "decision_source": decision_source,
        "primary_model": OPENAI_MODEL if gpt_json else model,
    }
    if "cache_creation_input_tokens" in loop_meta or "cache_read_input_tokens" in loop_meta:
        result["cache_creation_input_tokens"] = loop_meta.get("cache_creation_input_tokens", 0)
        result["cache_read_input_tokens"] = loop_meta.get("cache_read_input_tokens", 0)
    return result


def call_llm(
    prompt: str,
    model: str = DEFAULT_MODEL,
    max_tokens: int = MAX_OUTPUT_TOKENS,
    temperature: float = 0.3,
    output_dir: Path | None = None,
    phase1_data: dict | None = None,
    provider: str | None = None,
) -> dict:
    """Run the configured LLM provider path and return normalized metadata."""
    selected = normalize_llm_provider(provider)
    if selected == "openai":
        return _call_openai_only(
            prompt,
            max_tokens=max_tokens,
            temperature=temperature,
            output_dir=output_dir,
        )
    if selected == "anthropic":
        return _call_anthropic_only(
            prompt,
            model=model,
            max_tokens=max_tokens,
            temperature=temperature,
            output_dir=output_dir,
        )
    return _call_hybrid(
        prompt,
        model=model,
        max_tokens=max_tokens,
        temperature=temperature,
        output_dir=output_dir,
        phase1_data=phase1_data,
    )


REFINE_PROMPT = (
    "现在请直接输出最终 JSON 决策。不要输出任何解释文字、markdown标记或代码块，"
    "直接从 { 开始输出纯 JSON。确保 JSON 完整（所有括号闭合）。"
    "注意：skip_list 中只能引用输入数据中实际存在的价格和指标，不要编造。"
)


def call_llm_v1(
    prompt: str,
    model: str = DEFAULT_MODEL,
    max_tokens: int = MAX_OUTPUT_TOKENS,
    temperature: float = 0.3,
    output_dir: Path | None = None,
) -> dict:
    """Legacy 4-pass approach. Use --legacy-llm flag to activate."""
    client = _build_anthropic_client()
    messages = [{"role": "user", "content": prompt}]
    tool_log = []
    start_time = time.time()

    print("  [P1] Claude analysis...", file=sys.stderr)
    p1, in1, out1, r1 = _run_tool_loop(client, messages, model, max_tokens, temperature, tool_log, label="P1 ")
    if output_dir:
        output_dir.mkdir(parents=True, exist_ok=True)
        (output_dir / "pass1_response.txt").write_text(p1, encoding="utf-8")

    print("  [P2] Claude refine...", file=sys.stderr)
    messages.append({"role": "user", "content": REFINE_PROMPT})
    p2, in2, out2, r2 = _run_anthropic_text_once(client, messages, model, max_tokens, temperature, label="P2 ")
    if output_dir:
        (output_dir / "pass2_response.txt").write_text(p2, encoding="utf-8")

    ti, to, tr = in1 + in2, out1 + out2, r1 + r2
    p3 = p4 = ""
    oai_key = _get_env_value("OPENAI_API_KEY")
    if oai_key:
        try:
            oc = _build_openai_client()
            om = [{"role": "user", "content": prompt}]
            print(f"  [P3] {OPENAI_MODEL_LABEL} analysis...", file=sys.stderr)
            p3, i3, o3, r3 = _run_openai_tool_loop(oc, om, OPENAI_MODEL, max_tokens, temperature, tool_log, label="P3 ")
            ti += i3; to += o3; tr += r3
            if output_dir:
                (output_dir / "pass3_response.txt").write_text(p3, encoding="utf-8")
            print(f"  [P4] {OPENAI_MODEL_LABEL} refine...", file=sys.stderr)
            om.append({"role": "user", "content": REFINE_PROMPT})
            p4, i4, o4, r4 = _run_openai_tool_loop(oc, om, OPENAI_MODEL, max_tokens, temperature, tool_log, label="P4 ")
            ti += i4; to += o4; tr += r4
            if output_dir:
                (output_dir / "pass4_response.txt").write_text(p4, encoding="utf-8")
        except Exception as e:
            print(f"  WARNING: {OPENAI_MODEL_LABEL} failed: {e}", file=sys.stderr)

    return {
        "text": p2, "pass1_text": p1, "pass3_text": p3, "pass4_text": p4,
        "tool_calls": tool_log, "input_tokens": ti, "output_tokens": to,
        "rounds": tr, "duration_sec": round(time.time() - start_time, 1),
    }

def _parse_json_from_text(text: str) -> dict:
    """Extract the decision JSON *object* from LLM response text.

    Prefers a dict. LLMs sometimes emit multiple fenced ```json blocks — e.g. a
    standalone ``new_learnings`` array before the full decision object. Returning
    the first block that parses would grab that array (a list) and fail the
    phase-2 gate ("LLM response is empty or not a dict"), so non-dict blocks are
    skipped in favor of the object.
    """
    # Direct parse — only accept a dict. If the whole payload is a bare list,
    # there is no decision object; return {} so the gate fails cleanly rather
    # than brace-matching an inner element out of the list below.
    try:
        parsed = json.loads(text)
        if isinstance(parsed, dict):
            return parsed
        if isinstance(parsed, list):
            return {}
    except (json.JSONDecodeError, TypeError):
        pass
    if not text:
        return {}
    # Extract from ```json blocks — first block that parses to a dict wins
    json_blocks = re.findall(r"```json\s*(.*?)```", text, re.DOTALL)
    for block in json_blocks:
        try:
            parsed = json.loads(block.strip())
        except json.JSONDecodeError:
            continue
        if isinstance(parsed, dict):
            return parsed
    # Find JSON object by brace matching
    brace_count = 0
    start = None
    for i, ch in enumerate(text):
        if ch == "{":
            if brace_count == 0:
                start = i
            brace_count += 1
        elif ch == "}":
            brace_count -= 1
            if brace_count == 0 and start is not None:
                try:
                    return json.loads(text[start:i + 1])
                except json.JSONDecodeError:
                    start = None
    return {}


def _summarize_input(input_data: dict) -> str:
    """Short summary of tool input for logging."""
    if "url" in input_data:
        url = input_data["url"]
        if len(url) > 60:
            url = url[:57] + "..."
        return url
    if "query" in input_data:
        return input_data["query"][:40]
    return str(input_data)[:40]


# --- Standalone test ---

if __name__ == "__main__":
    # Quick test
    print("Testing web_fetch...")
    result = execute_web_fetch("https://www.baidu.com/s?wd=A股+今日+要闻", max_chars=500)
    print(f"  Got {len(result)} chars")
    print(f"  Preview: {result[:200]}")
