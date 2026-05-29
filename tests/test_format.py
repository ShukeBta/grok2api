"""Tests for app.products.openai._format."""

import json

from app.products.openai._format import (
    build_resp_usage,
    build_usage,
    format_sse,
    make_chat_response,
    make_resp_id,
    make_resp_object,
    make_response_id,
    make_stream_chunk,
    make_thinking_chunk,
    make_tool_call_chunk,
    make_tool_call_done_chunk,
    make_tool_call_response,
)


class TestMakeResponseId:
    def test_prefix(self):
        rid = make_response_id()
        assert rid.startswith("chatcmpl-")

    def test_unique(self):
        ids = {make_response_id() for _ in range(100)}
        assert len(ids) == 100


class TestBuildUsage:
    def test_basic(self):
        u = build_usage(10, 20)
        assert u["prompt_tokens"] == 10
        assert u["completion_tokens"] == 20
        assert u["total_tokens"] == 30

    def test_negative_clamped(self):
        u = build_usage(-5, -10)
        assert u["prompt_tokens"] == 0
        assert u["completion_tokens"] == 0
        assert u["total_tokens"] == 0

    def test_reasoning_tokens(self):
        u = build_usage(10, 30, reasoning_tokens=10)
        assert u["completion_tokens_details"]["reasoning_tokens"] == 10
        assert u["completion_tokens_details"]["text_tokens"] == 20

    def test_prompt_details(self):
        u = build_usage(10, 5)
        assert u["prompt_tokens_details"]["text_tokens"] == 10
        assert u["prompt_tokens_details"]["cached_tokens"] == 0


class TestMakeStreamChunk:
    def test_basic(self):
        c = make_stream_chunk("id1", "grok", "hello")
        assert c["id"] == "id1"
        assert c["model"] == "grok"
        assert c["object"] == "chat.completion.chunk"
        assert c["choices"][0]["delta"]["content"] == "hello"

    def test_final_chunk(self):
        c = make_stream_chunk("id1", "grok", "", is_final=True, finish_reason="stop")
        assert c["choices"][0]["finish_reason"] == "stop"

    def test_annotations_on_final(self):
        ann = [{"type": "url", "url": "http://example.com"}]
        c = make_stream_chunk("id1", "grok", "", is_final=True, annotations=ann)
        assert c["choices"][0]["delta"]["annotations"] == ann

    def test_usage_included(self):
        u = build_usage(5, 10)
        c = make_stream_chunk("id1", "grok", "x", usage=u)
        assert c["usage"] == u


class TestMakeThinkingChunk:
    def test_has_reasoning_content(self):
        c = make_thinking_chunk("id1", "grok", "thinking...")
        delta = c["choices"][0]["delta"]
        assert delta["reasoning_content"] == "thinking..."
        assert "content" not in delta


class TestMakeChatResponse:
    def test_basic(self):
        r = make_chat_response("grok", "Hello!")
        assert r["object"] == "chat.completion"
        assert r["choices"][0]["message"]["content"] == "Hello!"
        assert r["choices"][0]["finish_reason"] == "stop"

    def test_with_reasoning(self):
        r = make_chat_response("grok", "answer", reasoning_content="thinking")
        assert r["choices"][0]["message"]["reasoning_content"] == "thinking"

    def test_with_annotations(self):
        ann = [{"type": "url"}]
        r = make_chat_response("grok", "answer", annotations=ann)
        assert r["choices"][0]["message"]["annotations"] == ann

    def test_usage_auto_calculated(self):
        r = make_chat_response("grok", "hello world", prompt_content="hi")
        assert r["usage"]["prompt_tokens"] > 0
        assert r["usage"]["completion_tokens"] > 0


class TestMakeRespId:
    def test_prefix(self):
        assert make_resp_id("resp").startswith("resp_")
        assert make_resp_id("msg").startswith("msg_")

    def test_unique(self):
        ids = {make_resp_id("resp") for _ in range(100)}
        assert len(ids) == 100


class TestBuildRespUsage:
    def test_basic(self):
        u = build_resp_usage(10, 20)
        assert u["input_tokens"] == 10
        assert u["output_tokens"] == 20
        assert u["total_tokens"] == 30

    def test_negative_clamped(self):
        u = build_resp_usage(-1, -2)
        assert u["input_tokens"] == 0
        assert u["output_tokens"] == 0

    def test_reasoning(self):
        u = build_resp_usage(5, 15, reasoning_tokens=5)
        assert u["output_tokens_details"]["reasoning_tokens"] == 5


class TestMakeRespObject:
    def test_basic(self):
        obj = make_resp_object("resp_1", "grok", "completed", [])
        assert obj["id"] == "resp_1"
        assert obj["status"] == "completed"
        assert obj["output"] == []

    def test_with_usage(self):
        u = build_resp_usage(5, 10)
        obj = make_resp_object("resp_1", "grok", "completed", [], usage=u)
        assert obj["usage"] == u


class TestFormatSse:
    def test_format(self):
        data = {"type": "test"}
        result = format_sse("response.done", data)
        assert result.startswith("event: response.done\n")
        assert "data: " in result
        assert result.endswith("\n\n")
        parsed = json.loads(result.split("data: ")[1].strip())
        assert parsed["type"] == "test"


class TestMakeToolCallChunk:
    def test_first_chunk(self):
        c = make_tool_call_chunk("id1", "grok", 0, "call_1", "search", '{"q":"x"}', is_first=True)
        tc = c["choices"][0]["delta"]["tool_calls"][0]
        assert tc["id"] == "call_1"
        assert tc["function"]["name"] == "search"

    def test_continuation_chunk(self):
        c = make_tool_call_chunk("id1", "grok", 0, "call_1", "search", "args")
        tc = c["choices"][0]["delta"]["tool_calls"][0]
        assert "id" not in tc
        assert tc["function"]["arguments"] == "args"


class TestMakeToolCallDoneChunk:
    def test_finish_reason(self):
        c = make_tool_call_done_chunk("id1", "grok")
        assert c["choices"][0]["finish_reason"] == "tool_calls"

    def test_with_usage(self):
        u = build_usage(5, 10)
        c = make_tool_call_done_chunk("id1", "grok", usage=u)
        assert c["usage"] == u


class TestMakeToolCallResponse:
    def test_basic(self):
        from app.dataplane.reverse.protocol.tool_parser import ParsedToolCall

        tc = ParsedToolCall(call_id="call_1", name="search", arguments='{"q":"test"}')
        r = make_tool_call_response("grok", [tc])
        assert r["choices"][0]["finish_reason"] == "tool_calls"
        assert r["choices"][0]["message"]["tool_calls"][0]["function"]["name"] == "search"
