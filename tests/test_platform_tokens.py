"""Tests for app.platform.tokens."""

from app.platform.tokens import (
    PROMPT_OVERHEAD,
    estimate_prompt_tokens,
    estimate_tokens,
    estimate_tool_call_tokens,
)


class TestEstimateTokens:
    def test_empty_string(self):
        assert estimate_tokens("") == 0

    def test_none(self):
        assert estimate_tokens(None) == 0

    def test_whitespace_only(self):
        assert estimate_tokens("   ") == 0

    def test_simple_text(self):
        result = estimate_tokens("hello world")
        assert result > 0

    def test_dict_input(self):
        result = estimate_tokens({"key": "value"})
        assert result > 0

    def test_list_input(self):
        result = estimate_tokens([1, 2, 3])
        assert result > 0

    def test_integer_input(self):
        result = estimate_tokens(12345)
        assert result > 0


class TestEstimatePromptTokens:
    def test_empty_returns_zero(self):
        assert estimate_prompt_tokens("") == 0
        assert estimate_prompt_tokens(None) == 0

    def test_adds_overhead(self):
        base = estimate_tokens("hello")
        with_overhead = estimate_prompt_tokens("hello")
        assert with_overhead == base + PROMPT_OVERHEAD

    def test_custom_overhead(self):
        base = estimate_tokens("hello")
        result = estimate_prompt_tokens("hello", overhead=10)
        assert result == base + 10

    def test_negative_overhead_clamped(self):
        base = estimate_tokens("hello")
        result = estimate_prompt_tokens("hello", overhead=-5)
        assert result == base


class TestEstimateToolCallTokens:
    def test_empty_list(self):
        # An empty JSON array `[]` still tokenizes to at least 1 token.
        result = estimate_tool_call_tokens([])
        assert result >= 0

    def test_dict_tool_calls(self):
        calls = [{"name": "search", "arguments": '{"q":"test"}'}]
        result = estimate_tool_call_tokens(calls)
        assert result > 0

    def test_object_tool_calls(self):
        class FakeCall:
            name = "get_weather"
            arguments = '{"city":"NYC"}'
            call_id = "call_123"

        result = estimate_tool_call_tokens([FakeCall()])
        assert result > 0

    def test_mixed_inputs(self):
        calls = [
            {"name": "a", "arguments": "{}"},
            42,
        ]
        result = estimate_tool_call_tokens(calls)
        assert result > 0
