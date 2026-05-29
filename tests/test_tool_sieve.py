"""Tests for app.products.openai._tool_sieve."""

from app.products.openai._tool_sieve import ToolSieve, _split_at_boundary


class TestSplitAtBoundary:
    def test_no_partial_match(self):
        safe, leftover = _split_at_boundary("hello world", "<tool_calls")
        assert safe == "hello world"
        assert leftover == ""

    def test_partial_match_at_end(self):
        safe, leftover = _split_at_boundary("hello <tool", "<tool_calls")
        assert safe == "hello "
        assert leftover == "<tool"

    def test_single_char_partial(self):
        safe, leftover = _split_at_boundary("some text<", "<tool_calls")
        assert safe == "some text"
        assert leftover == "<"

    def test_empty_text(self):
        safe, leftover = _split_at_boundary("", "<tool_calls")
        assert safe == ""
        assert leftover == ""


class TestToolSieveFeed:
    def test_no_tool_calls(self):
        sieve = ToolSieve(["search"])
        safe, calls = sieve.feed("Hello world!")
        assert "Hello" in safe
        assert calls is None

    def test_complete_tool_call_in_one_chunk(self):
        xml = (
            "Before<tool_calls>"
            "<tool_call><tool_name>search</tool_name>"
            "<parameters>{}</parameters></tool_call>"
            "</tool_calls>"
        )
        sieve = ToolSieve(["search"])
        safe, calls = sieve.feed(xml)
        assert "Before" in safe
        assert calls is not None
        assert len(calls) == 1
        assert calls[0].name == "search"

    def test_streamed_in_chunks(self):
        sieve = ToolSieve(["search"])

        safe1, calls1 = sieve.feed("Hello ")
        assert calls1 is None

        safe2, calls2 = sieve.feed("<tool_calls><tool_call>")
        assert calls2 is None

        safe3, calls3 = sieve.feed(
            "<tool_name>search</tool_name>"
            "<parameters>{}</parameters></tool_call></tool_calls>"
        )
        assert calls3 is not None
        assert len(calls3) == 1

    def test_empty_chunk_after_done(self):
        sieve = ToolSieve(["search"])
        xml = (
            "<tool_calls><tool_call>"
            "<tool_name>search</tool_name>"
            "<parameters>{}</parameters></tool_call></tool_calls>"
        )
        sieve.feed(xml)
        safe, calls = sieve.feed("more text")
        assert safe == "more text"
        assert calls is None


class TestToolSieveFlush:
    def test_flush_empty(self):
        sieve = ToolSieve(["search"])
        assert sieve.flush() is None

    def test_flush_after_done(self):
        sieve = ToolSieve(["search"])
        xml = (
            "<tool_calls><tool_call>"
            "<tool_name>search</tool_name>"
            "<parameters>{}</parameters></tool_call></tool_calls>"
        )
        sieve.feed(xml)
        assert sieve.flush() is None

    def test_flush_incomplete_xml(self):
        sieve = ToolSieve(["search"])
        sieve.feed("<tool_calls><tool_call><tool_name>search</tool_name>")
        result = sieve.flush()
        # saw_tool_syntax is True so returns (possibly empty) list
        assert result is not None or result == []
