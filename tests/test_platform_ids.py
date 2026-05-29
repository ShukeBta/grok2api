"""Tests for app.platform.runtime.ids."""

from app.platform.runtime.ids import next_hex, next_id


class TestNextId:
    def test_returns_int(self):
        assert isinstance(next_id(), int)

    def test_monotonically_increasing(self):
        a = next_id()
        b = next_id()
        c = next_id()
        assert a < b < c


class TestNextHex:
    def test_default_length(self):
        h = next_hex()
        assert len(h) == 12

    def test_custom_length(self):
        h = next_hex(length=8)
        assert len(h) == 8

    def test_is_hex_string(self):
        h = next_hex()
        int(h, 16)  # should not raise

    def test_unique(self):
        results = {next_hex() for _ in range(100)}
        assert len(results) == 100
