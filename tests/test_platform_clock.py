"""Tests for app.platform.runtime.clock."""

import time

from app.platform.runtime.clock import ms_to_s, now_ms, now_s, s_to_ms


class TestNowMs:
    def test_returns_int(self):
        assert isinstance(now_ms(), int)

    def test_close_to_wall_clock(self):
        expected = int(time.time() * 1000)
        actual = now_ms()
        assert abs(actual - expected) < 500


class TestNowS:
    def test_returns_int(self):
        assert isinstance(now_s(), int)

    def test_close_to_wall_clock(self):
        expected = int(time.time())
        actual = now_s()
        assert abs(actual - expected) <= 1


class TestMsToS:
    def test_exact_conversion(self):
        assert ms_to_s(5000) == 5

    def test_truncates(self):
        assert ms_to_s(5999) == 5

    def test_zero(self):
        assert ms_to_s(0) == 0


class TestSToMs:
    def test_exact_conversion(self):
        assert s_to_ms(5) == 5000

    def test_zero(self):
        assert s_to_ms(0) == 0
