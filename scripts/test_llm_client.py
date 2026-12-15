import os
from pathlib import Path

import llm_client


def test_normalize_llm_provider_aliases():
    assert llm_client.normalize_llm_provider("openai") == "openai"
    assert llm_client.normalize_llm_provider("gpt") == "openai"
    assert llm_client.normalize_llm_provider("hybrid") == "hybrid"
    assert llm_client.normalize_llm_provider("claude") == "anthropic"
    assert llm_client.normalize_llm_provider("anthropic") == "anthropic"


def test_normalize_llm_provider_invalid():
    try:
        llm_client.normalize_llm_provider("bogus")
    except ValueError as exc:
        assert "Unknown LLM provider" in str(exc)
    else:
        raise AssertionError("Expected ValueError for invalid provider")


def test_read_env_file_strips_quotes(tmp_path: Path):
    env_file = tmp_path / ".env"
    env_file.write_text(
        'OPENAI_API_KEY="abc123"\nANTHROPIC_API_KEY=\'xyz789\'\n# comment\n',
        encoding="utf-8",
    )
    values = llm_client._read_env_file(env_file)
    assert values["OPENAI_API_KEY"] == "abc123"
    assert values["ANTHROPIC_API_KEY"] == "xyz789"


def test_parse_json_prefers_dict_over_earlier_list_block():
    """Regression: 2026-07-13 afternoon run failed because the model emitted a
    standalone ``new_learnings`` array in its own ```json block *before* the
    full decision object. The parser must skip the list and return the dict."""
    text = (
        "## Research Memo\n\nSome prose.\n\n"
        "```json\n"
        '[{"text": "a learning", "type": "heuristic"}]\n'
        "```\n\n"
        "More prose.\n\n"
        "```json\n"
        '{"market_call": "恐慌", "new_positions": [], '
        '"new_learnings": [{"text": "a learning"}]}\n'
        "```\n"
    )
    result = llm_client._parse_json_from_text(text)
    assert isinstance(result, dict)
    assert result["market_call"] == "恐慌"
    assert result["new_positions"] == []


def test_parse_json_direct_list_is_not_accepted():
    """A top-level JSON list is never a valid decision object -> {}."""
    assert llm_client._parse_json_from_text('[{"text": "x"}]') == {}


def test_get_env_value_prefers_process_env_over_file(tmp_path: Path, monkeypatch):
    env_file = tmp_path / ".env"
    env_file.write_text('OPENAI_API_KEY=file_value\n', encoding="utf-8")
    monkeypatch.setattr(llm_client, "ENV_FILE", env_file)
    monkeypatch.setenv("OPENAI_API_KEY", "process_value")
    assert llm_client._get_env_value("OPENAI_API_KEY") == "process_value"


def test_get_env_value_falls_back_to_file(tmp_path: Path, monkeypatch):
    env_file = tmp_path / ".env"
    env_file.write_text('TAVILY_API_KEY=file_value\n', encoding="utf-8")
    monkeypatch.setattr(llm_client, "ENV_FILE", env_file)
    monkeypatch.delenv("TAVILY_API_KEY", raising=False)
    assert llm_client._get_env_value("TAVILY_API_KEY") == "file_value"


def test_read_claude_settings_env(tmp_path: Path):
    settings_file = tmp_path / "settings.json"
    settings_file.write_text(
        '{"env": {"ANTHROPIC_AUTH_TOKEN": "token123", "ANTHROPIC_BASE_URL": "http://example.com/api", "name": "profile"}}',
        encoding="utf-8",
    )
    values = llm_client._read_claude_settings_env(settings_file)
    assert values["ANTHROPIC_AUTH_TOKEN"] == "token123"
    assert values["ANTHROPIC_BASE_URL"] == "http://example.com/api"
    assert values["name"] == "profile"


def test_get_env_value_falls_back_to_claude_settings(tmp_path: Path, monkeypatch):
    settings_file = tmp_path / "settings.json"
    settings_file.write_text(
        '{"env": {"ANTHROPIC_AUTH_TOKEN": "settings_token", "ANTHROPIC_BASE_URL": "http://settings.example/api"}}',
        encoding="utf-8",
    )
    env_file = tmp_path / ".env"
    env_file.write_text('', encoding="utf-8")
    monkeypatch.setattr(llm_client, "CLAUDE_SETTINGS_FILE", settings_file)
    monkeypatch.setattr(llm_client, "ENV_FILE", env_file)
    monkeypatch.delenv("ANTHROPIC_AUTH_TOKEN", raising=False)
    monkeypatch.delenv("ANTHROPIC_BASE_URL", raising=False)
    assert llm_client._get_env_value("ANTHROPIC_AUTH_TOKEN") == "settings_token"
    assert llm_client._get_env_value("ANTHROPIC_API_URL", "ANTHROPIC_BASE_URL") == "http://settings.example/api"


# --------------------------------------------------------------------------- #
# Truncation signal (2026-10-13: a cut-off deep-report revision was returned as
# a finished answer — the loop treated "no tool calls" as "done").
# --------------------------------------------------------------------------- #
from types import SimpleNamespace


def _openai_client(finish_reason):
    msg = SimpleNamespace(content="报告正文", tool_calls=None)
    resp = SimpleNamespace(choices=[SimpleNamespace(message=msg, finish_reason=finish_reason)],
                           usage=SimpleNamespace(prompt_tokens=10, completion_tokens=5))
    return SimpleNamespace(chat=SimpleNamespace(
        completions=SimpleNamespace(create=lambda **k: resp)))


def test_openai_loop_reports_a_cut_off_reply():
    meta = {}
    llm_client._run_openai_tool_loop(_openai_client("length"), [], "m", 100, 0, [], meta=meta)
    assert meta == {"stop_reason": "length", "truncated": True}


def test_openai_loop_reports_a_complete_reply():
    meta = {}
    llm_client._run_openai_tool_loop(_openai_client("stop"), [], "m", 100, 0, [], meta=meta)
    assert meta["truncated"] is False


def test_openai_loop_without_meta_still_returns_the_text():
    text, *_ = llm_client._run_openai_tool_loop(_openai_client("length"), [], "m", 100, 0, [])
    assert text == "报告正文"


def test_anthropic_loop_reports_a_cut_off_reply(monkeypatch):
    block = SimpleNamespace(type="text", text="报告正文", model_dump=lambda: {"type": "text", "text": "报告正文"})
    resp = SimpleNamespace(content=[block], stop_reason="max_tokens",
                           usage=SimpleNamespace(input_tokens=10, output_tokens=5))
    monkeypatch.setattr(llm_client, "_anthropic_messages_create", lambda client, **k: resp)
    meta = {}
    llm_client._run_tool_loop(object(), [], "m", 100, 0, [], meta=meta)
    assert meta["truncated"] is True


def _no_env_files(tmp_path: Path, monkeypatch):
    monkeypatch.setattr(llm_client, "ENV_FILE", tmp_path / "missing.env")
    monkeypatch.setattr(llm_client, "CLAUDE_SETTINGS_FILE", tmp_path / "missing.json")


def test_relay_proxy_unset_means_direct_and_no_probe(tmp_path: Path, monkeypatch):
    _no_env_files(tmp_path, monkeypatch)
    monkeypatch.delenv("ANTHROPIC_PROXY", raising=False)
    monkeypatch.setattr(llm_client.requests, "get",
                        lambda *a, **k: (_ for _ in ()).throw(AssertionError("probed")))
    assert llm_client._relay_proxy("http://relay.example/api") is None


def test_relay_proxy_used_when_it_reaches_the_relay(tmp_path: Path, monkeypatch):
    _no_env_files(tmp_path, monkeypatch)
    monkeypatch.setenv("ANTHROPIC_PROXY", "http://127.0.0.1:8118")
    seen = {}

    def fake_get(url, proxies=None, timeout=None):
        seen.update(url=url, proxies=proxies)
        return SimpleNamespace(status_code=401)   # any HTTP answer = reachable

    monkeypatch.setattr(llm_client.requests, "get", fake_get)
    assert llm_client._relay_proxy("http://relay.example/api") == "http://127.0.0.1:8118"
    assert seen == {"url": "http://relay.example/api",
                    "proxies": {"http": "http://127.0.0.1:8118", "https": "http://127.0.0.1:8118"}}


def test_relay_proxy_that_cannot_reach_the_relay_falls_back_loudly(tmp_path: Path, monkeypatch, capsys):
    _no_env_files(tmp_path, monkeypatch)
    monkeypatch.setenv("ANTHROPIC_PROXY", "http://127.0.0.1:8118")

    def fake_get(*a, **k):
        raise llm_client.requests.ConnectionError("Proxy CONNECT aborted")

    monkeypatch.setattr(llm_client.requests, "get", fake_get)
    assert llm_client._relay_proxy("http://relay.example/api") is None
    assert "cannot reach http://relay.example/api" in capsys.readouterr().err


def test_build_anthropic_client_routes_only_through_a_working_proxy(tmp_path: Path, monkeypatch):
    _no_env_files(tmp_path, monkeypatch)
    monkeypatch.delenv("BZ_CLAUDE_API_KEY", raising=False)
    monkeypatch.setenv("ANTHROPIC_AUTH_TOKEN", "k")
    monkeypatch.setenv("ANTHROPIC_BASE_URL", "http://relay.example/api")
    built = []
    monkeypatch.setattr(llm_client.anthropic, "Anthropic", lambda **kw: built.append(kw) or kw)

    monkeypatch.setattr(llm_client, "_relay_proxy", lambda url: "http://127.0.0.1:8118")
    llm_client._build_anthropic_client()
    monkeypatch.setattr(llm_client, "_relay_proxy", lambda url: None)
    llm_client._build_anthropic_client()

    assert "http_client" in built[0] and built[0]["base_url"] == "http://relay.example/api"
    assert "http_client" not in built[1]


def test_load_env_defaults_prefers_dotenv_over_claude_settings(tmp_path: Path, monkeypatch):
    env_file = tmp_path / ".env"
    env_file.write_text("TEST_PRECEDENCE_A=from_env\nTEST_PRECEDENCE_B=from_env\n", encoding="utf-8")
    settings_file = tmp_path / "settings.json"
    settings_file.write_text(
        '{"env": {"TEST_PRECEDENCE_A": "from_settings", "TEST_PRECEDENCE_C": "from_settings"}}',
        encoding="utf-8",
    )
    monkeypatch.setattr(llm_client, "ENV_FILE", env_file)
    monkeypatch.setattr(llm_client, "CLAUDE_SETTINGS_FILE", settings_file)
    monkeypatch.delenv("TEST_PRECEDENCE_A", raising=False)
    monkeypatch.setenv("TEST_PRECEDENCE_B", "from_process")
    monkeypatch.delenv("TEST_PRECEDENCE_C", raising=False)

    llm_client._load_env_defaults()

    assert os.environ["TEST_PRECEDENCE_A"] == "from_env"
    assert os.environ["TEST_PRECEDENCE_B"] == "from_process"
    assert os.environ["TEST_PRECEDENCE_C"] == "from_settings"


def test_build_anthropic_client_uses_bz_key_direct_and_clears_bearer(tmp_path: Path, monkeypatch):
    _no_env_files(tmp_path, monkeypatch)
    monkeypatch.setenv("BZ_CLAUDE_API_KEY", "sk-ant-bz-test")
    monkeypatch.setenv("ANTHROPIC_AUTH_TOKEN", "cr_stale_relay_token")
    monkeypatch.setenv("ANTHROPIC_BASE_URL", "http://relay.example/api")
    probed = []
    monkeypatch.setattr(llm_client, "_relay_proxy", lambda url: probed.append(url) or "http://127.0.0.1:8118")

    client = llm_client._build_anthropic_client()
    try:
        assert probed == ["https://api.anthropic.com"]
        assert str(client.base_url).rstrip("/") == "https://api.anthropic.com"
        assert client.api_key == "sk-ant-bz-test"
        assert client.auth_token is None
        assert client.auth_headers == {"X-Api-Key": "sk-ant-bz-test"}
    finally:
        client.close()


def test_serialize_anthropic_content_strips_parsed_output_and_caller():
    class _ParsedText:
        def model_dump(self, exclude_none=False):
            d = {"type": "text", "text": "hi", "citations": None, "parsed_output": None}
            return {k: v for k, v in d.items() if not (exclude_none and v is None)}

    class _ToolUse:
        def model_dump(self, exclude_none=False):
            return {"type": "tool_use", "id": "tu_1", "name": "web_search",
                    "input": {"query": "a"}, "caller": {"type": "direct"}}

    zero_arg = SimpleNamespace(model_dump=lambda: {"type": "text", "text": "ok", "parsed_output": "x"})
    out = llm_client._serialize_anthropic_content([_ParsedText(), _ToolUse(), zero_arg])
    assert out == [
        {"type": "text", "text": "hi"},
        {"type": "tool_use", "id": "tu_1", "name": "web_search", "input": {"query": "a"}},
        {"type": "text", "text": "ok"},
    ]


def test_anthropic_tool_loop_caches_and_counts_cached_tokens(monkeypatch):
    class _TextBlock:
        type = "text"
        def __init__(self, text):
            self.text = text
        def model_dump(self, exclude_none=False):
            return {"type": "text", "text": self.text, "parsed_output": None}

    class _ToolBlock:
        type = "tool_use"
        id = "tu_1"
        name = "finance_news"
        input = {"query": "测试"}
        def model_dump(self, exclude_none=False):
            return {"type": "tool_use", "id": self.id, "name": self.name,
                    "input": self.input, "caller": {"type": "direct"}}

    responses = [
        SimpleNamespace(
            content=[_TextBlock("checking"), _ToolBlock()],
            stop_reason="tool_use",
            usage=SimpleNamespace(input_tokens=5, output_tokens=20,
                                  cache_creation_input_tokens=1000, cache_read_input_tokens=0),
        ),
        SimpleNamespace(
            content=[_TextBlock("final answer")],
            stop_reason="end_turn",
            usage=SimpleNamespace(input_tokens=10, output_tokens=30,
                                  cache_creation_input_tokens=50, cache_read_input_tokens=1000),
        ),
    ]
    seen_calls = []

    def fake_create(client, **kw):
        seen_calls.append({"cache_control": kw.get("cache_control"),
                           "messages_snapshot": list(kw["messages"])})
        return responses.pop(0)

    monkeypatch.setattr(llm_client, "_anthropic_messages_create", fake_create)
    meta = {}
    tool_log = []
    messages = [{"role": "user", "content": "big prompt"}]
    text, tin, tout, rounds = llm_client._run_tool_loop(
        object(), messages, "claude-opus-5-5", 1000, 0.3, tool_log,
        tool_executor=lambda name, inp: "news result",
        meta=meta,
    )

    assert text == "final answer"
    assert rounds == 2
    assert tin == (5 + 1000) + (10 + 50 + 1000)
    assert tout == 50
    assert meta["cache_creation_input_tokens"] == 1050
    assert meta["cache_read_input_tokens"] == 1000
    assert all(c["cache_control"] == {"type": "ephemeral"} for c in seen_calls)
    assistant_blocks = seen_calls[1]["messages_snapshot"][1]["content"]
    assert all("parsed_output" not in b and "caller" not in b for b in assistant_blocks)


def test_anthropic_text_once_skips_prompt_caching(monkeypatch):
    seen = {}
    resp = SimpleNamespace(
        content=[SimpleNamespace(type="text", text="ok")],
        usage=SimpleNamespace(input_tokens=12, output_tokens=3),
    )

    def fake_create(client, **kw):
        seen.update(kw)
        return resp

    monkeypatch.setattr(llm_client, "_anthropic_messages_create", fake_create)
    text, tin, tout, rounds = llm_client._run_anthropic_text_once(
        object(), [{"role": "user", "content": "hi"}], "claude-opus-5-5", 100, 0.0
    )
    assert (text, tin, tout, rounds) == ("ok", 12, 3, 1)
    assert "cache_control" not in seen


class _FakeStream:
    """messages.stream() stand-in: no events; final message or the SDK's assert."""

    def __init__(self, final):
        self.final = final

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def __iter__(self):
        return iter(())

    def get_final_message(self):
        assert self.final is not None
        return self.final


def _fake_client(finals: list, calls: list):
    def stream(**kwargs):
        calls.append(dict(kwargs))
        return _FakeStream(finals.pop(0))
    return SimpleNamespace(messages=SimpleNamespace(stream=stream))


def test_empty_stream_retries_once_without_temperature(monkeypatch):
    # The relay drops a tools-request 400 ("temperature is deprecated") as a
    # nameless SSE line: the stream ends empty. Retry without temperature.
    monkeypatch.setattr(llm_client, "_NO_TEMPERATURE_MODELS", set())
    calls = []
    msg = object()
    client = _fake_client([None, msg], calls)
    assert llm_client._anthropic_messages_create(client, model="m", temperature=0.3) is msg
    assert "temperature" in calls[0] and "temperature" not in calls[1]
    assert "m" in llm_client._NO_TEMPERATURE_MODELS


def test_empty_stream_mid_loop_is_retried(monkeypatch):
    # 2026-11-10 noon: round 2 (no temperature left) came back empty once;
    # the same request passed on replay.
    monkeypatch.setattr(llm_client, "_NO_TEMPERATURE_MODELS", set())
    monkeypatch.setattr(llm_client.time, "sleep", lambda s: None)
    calls = []
    msg = object()
    client = _fake_client([None, None, msg], calls)
    assert llm_client._anthropic_messages_create(client, model="m") is msg
    assert len(calls) == 3


def test_empty_stream_raises_after_the_retries(monkeypatch):
    monkeypatch.setattr(llm_client, "_NO_TEMPERATURE_MODELS", set())
    monkeypatch.setattr(llm_client.time, "sleep", lambda s: None)
    calls = []
    client = _fake_client([None] * (1 + llm_client.EMPTY_STREAM_RETRIES), calls)
    try:
        llm_client._anthropic_messages_create(client, model="m")
    except llm_client.EmptyStreamError as exc:
        assert "'m'" in str(exc)
    else:
        raise AssertionError("an empty stream must not pass silently")
    assert len(calls) == 1 + llm_client.EMPTY_STREAM_RETRIES


def test_web_search_error_flags_every_failure_shape():
    """The doctor's web_search check reads this; each return path of
    execute_web_search that is not results must be caught."""
    for msg in ("Error: No Tavily API key. Set TAVILY_API_KEYS or TAVILY_API_KEY.",
                'Tavily HTTP 432: {"detail":{"error":"This request exceeds your plan"}}',
                "Tavily search timed out (>15s)",
                "Tavily search error: boom"):
        assert llm_client.web_search_error("web_search", msg) == msg[:200]
    assert llm_client.web_search_error("web_search", "1. [title](url)\ncontent") is None
    assert llm_client.web_search_error("web_search", "No results found.") is None
    assert llm_client.web_search_error("web_fetch", "Tavily HTTP 432") is None


# --- web_search fallback (Tavily → Exa) and finance_news (2026-11-21) ---

def test_web_search_uses_tavily_when_it_works(monkeypatch):
    monkeypatch.setattr(llm_client, "_tavily_search", lambda q, n: "1. [t](u)\nok")
    monkeypatch.setattr(llm_client, "_exa_search",
                        lambda q, n: (_ for _ in ()).throw(AssertionError("Exa called")))
    assert llm_client.execute_web_search("q") == "1. [t](u)\nok"


def test_web_search_falls_back_to_exa_and_says_so(monkeypatch):
    monkeypatch.setattr(llm_client, "_tavily_search", lambda q, n: "Tavily HTTP 432: limit")
    monkeypatch.setattr(llm_client, "_exa_search", lambda q, n: "1. [t](u)\nexa")
    out = llm_client.execute_web_search("q")
    assert out.startswith(llm_client.EXA_FALLBACK_MARK) and out.endswith("exa")
    assert llm_client.web_search_error("web_search", out) is None   # answered


def test_web_search_fails_only_when_both_fail(monkeypatch):
    monkeypatch.setattr(llm_client, "_tavily_search", lambda q, n: "Tavily HTTP 432: limit")
    monkeypatch.setattr(llm_client, "_exa_search", lambda q, n: "Exa HTTP 402: no credit")
    out = llm_client.execute_web_search("q")
    assert llm_client.web_search_error("web_search", out) == out[:200]
    assert "Exa HTTP 402" in out


def test_finance_news_formats_articles(monkeypatch):
    import pandas as pd
    df = pd.DataFrame([{"关键词": "宝新能源", "新闻标题": "<em>宝新能源</em>：分红公告",
                        "新闻内容": "正文\n第二行", "发布时间": "2026-11-18 20:01:02",
                        "文章来源": "证券日报", "新闻链接": "http://x/1.html"}])
    monkeypatch.setattr(llm_client.ak, "stock_news_em", lambda symbol: df)
    out = llm_client.execute_tool("finance_news", {"query": " 宝新能源 "})
    assert "2026-11-18 20:01 证券日报｜宝新能源：分红公告" in out
    assert "正文 第二行" in out and "http://x/1.html" in out and "<em>" not in out


def test_finance_news_reports_failure_instead_of_raising(monkeypatch):
    def boom(symbol):
        raise ValueError("jsonp changed")
    monkeypatch.setattr(llm_client.ak, "stock_news_em", boom)
    assert llm_client.execute_finance_news("x") == "finance_news error: jsonp changed"


def test_finance_news_is_offered_to_both_loops():
    assert "finance_news" in [t["name"] for t in llm_client.TOOLS]
    assert "finance_news" in [t["function"]["name"] for t in llm_client.OPENAI_TOOLS]
