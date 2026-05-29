"""Tests for app.dataplane.reverse.protocol.tool_parser."""

from app.dataplane.reverse.protocol.tool_parser import (
    ParsedToolCall,
    parse_tool_calls,
)


class TestParseToolCallsEmpty:
    def test_empty_string(self):
        result = parse_tool_calls("")
        assert result.calls == []
        assert not result.saw_tool_syntax

    def test_none_text(self):
        result = parse_tool_calls(None)
        assert result.calls == []

    def test_whitespace(self):
        result = parse_tool_calls("   \n  ")
        assert result.calls == []

    def test_no_tool_syntax(self):
        result = parse_tool_calls("This is just normal text with no tool calls.")
        assert result.calls == []
        assert not result.saw_tool_syntax


class TestParseXmlToolCalls:
    def test_single_call(self):
        text = """
<tool_calls>
  <tool_call>
    <tool_name>get_weather</tool_name>
    <parameters>{"city": "NYC"}</parameters>
  </tool_call>
</tool_calls>
"""
        result = parse_tool_calls(text)
        assert result.saw_tool_syntax
        assert len(result.calls) == 1
        assert result.calls[0].name == "get_weather"
        assert '"city"' in result.calls[0].arguments

    def test_multiple_calls(self):
        text = """
<tool_calls>
  <tool_call>
    <tool_name>search</tool_name>
    <parameters>{"q": "test"}</parameters>
  </tool_call>
  <tool_call>
    <tool_name>fetch</tool_name>
    <parameters>{"url": "http://example.com"}</parameters>
  </tool_call>
</tool_calls>
"""
        result = parse_tool_calls(text)
        assert len(result.calls) == 2
        assert result.calls[0].name == "search"
        assert result.calls[1].name == "fetch"

    def test_missing_parameters(self):
        text = """
<tool_calls>
  <tool_call>
    <tool_name>ping</tool_name>
  </tool_call>
</tool_calls>
"""
        result = parse_tool_calls(text)
        assert len(result.calls) == 1
        assert result.calls[0].arguments == "{}"


class TestParseJsonEnvelope:
    def test_json_envelope(self):
        text = '{"tool_calls": [{"name": "search", "input": {"q": "test"}}]}'
        result = parse_tool_calls(text)
        assert result.saw_tool_syntax
        assert len(result.calls) == 1
        assert result.calls[0].name == "search"

    def test_json_envelope_with_arguments_key(self):
        text = '{"tool_calls": [{"name": "fn", "arguments": {"x": 1}}]}'
        result = parse_tool_calls(text)
        assert len(result.calls) == 1
        assert result.calls[0].name == "fn"


class TestParseJsonArray:
    def test_bare_array_with_tool_syntax_marker(self):
        # The fast-path syntax check requires a tool_calls keyword to be present
        # before trying any parser; embed the keyword so the array parser is reached.
        text = 'tool_calls [{"name": "search", "input": {"q": "hello"}}]'
        result = parse_tool_calls(text)
        assert len(result.calls) == 1
        assert result.calls[0].name == "search"

    def test_bare_array_without_marker(self):
        # Without a tool_calls-like marker the fast-path exits early.
        text = '[{"name": "search", "input": {"q": "hello"}}]'
        result = parse_tool_calls(text)
        assert result.calls == []
        assert not result.saw_tool_syntax


class TestParseAltXml:
    def test_function_call_xml(self):
        text = """
<function_call>
  <name>calculate</name>
  <arguments>{"x": 1, "y": 2}</arguments>
</function_call>
"""
        result = parse_tool_calls(text)
        assert len(result.calls) == 1
        assert result.calls[0].name == "calculate"

    def test_invoke_xml(self):
        text = '<invoke name="search">{"query": "test"}</invoke>'
        result = parse_tool_calls(text)
        assert len(result.calls) == 1
        assert result.calls[0].name == "search"


class TestAvailableToolsFilter:
    def test_filters_to_available(self):
        text = """
<tool_calls>
  <tool_call>
    <tool_name>search</tool_name>
    <parameters>{"q": "test"}</parameters>
  </tool_call>
  <tool_call>
    <tool_name>delete_all</tool_name>
    <parameters>{}</parameters>
  </tool_call>
</tool_calls>
"""
        result = parse_tool_calls(text, available_tools=["search"])
        assert len(result.calls) == 1
        assert result.calls[0].name == "search"


class TestParsedToolCallMake:
    def test_make_with_dict(self):
        tc = ParsedToolCall.make("fn", {"a": 1})
        assert tc.name == "fn"
        assert '"a"' in tc.arguments
        assert tc.call_id.startswith("call_")

    def test_make_with_string(self):
        tc = ParsedToolCall.make("fn", '{"a":1}')
        assert tc.arguments == '{"a":1}'

    def test_make_with_bad_value(self):
        tc = ParsedToolCall.make("fn", object())
        assert tc.arguments == "{}"
