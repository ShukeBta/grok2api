"""Tests for app.control.account.quota_defaults."""

from app.control.account.enums import QuotaSource
from app.control.account.models import AccountQuotaSet, QuotaWindow
from app.control.account.quota_defaults import (
    BASIC_CONSOLE_LIMIT,
    BASIC_FAST_LIMIT,
    default_quota_set,
    default_quota_window,
    infer_pool,
    normalize_quota_set,
    normalize_quota_window,
    supported_mode_ids,
    supports_mode,
)


def _w(remaining=10, total=20, window_seconds=7200):
    return QuotaWindow(
        remaining=remaining, total=total, window_seconds=window_seconds,
        reset_at=None, synced_at=None, source=QuotaSource.DEFAULT,
    )


class TestDefaultQuotaSet:
    def test_basic(self):
        qs = default_quota_set("basic")
        assert qs.auto.total == 0  # unsupported
        assert qs.fast.total == BASIC_FAST_LIMIT
        assert qs.expert.total == 0  # unsupported
        assert qs.heavy is None
        assert qs.grok_4_3 is None

    def test_super(self):
        qs = default_quota_set("super")
        assert qs.auto.total == 50
        assert qs.fast.total == 140
        assert qs.expert.total == 50
        assert qs.heavy is None
        assert qs.grok_4_3 is not None and qs.grok_4_3.total == 50

    def test_heavy(self):
        qs = default_quota_set("heavy")
        assert qs.auto.total == 150
        assert qs.fast.total == 400
        assert qs.heavy is not None and qs.heavy.total == 20

    def test_unknown_falls_back_to_basic(self):
        qs = default_quota_set("nonexistent")
        assert qs.fast.total == BASIC_FAST_LIMIT

    def test_returns_fresh_copy(self):
        qs1 = default_quota_set("super")
        qs2 = default_quota_set("super")
        assert qs1 is not qs2
        assert qs1.auto is not qs2.auto


class TestSupportsMode:
    def test_basic(self):
        assert supports_mode("basic", 1)  # fast
        assert supports_mode("basic", 5)  # console
        assert not supports_mode("basic", 0)  # auto
        assert not supports_mode("basic", 2)  # expert
        assert not supports_mode("basic", 3)  # heavy

    def test_super(self):
        assert supports_mode("super", 0)
        assert supports_mode("super", 1)
        assert supports_mode("super", 2)
        assert not supports_mode("super", 3)
        assert supports_mode("super", 4)

    def test_heavy(self):
        for mid in range(6):
            assert supports_mode("heavy", mid)

    def test_unknown_pool_falls_back_to_basic(self):
        assert supports_mode("unknown", 1)
        assert not supports_mode("unknown", 0)


class TestSupportedModeIds:
    def test_basic(self):
        assert supported_mode_ids("basic") == (1, 5)

    def test_super(self):
        assert supported_mode_ids("super") == (0, 1, 2, 4, 5)

    def test_heavy(self):
        assert supported_mode_ids("heavy") == (0, 1, 2, 3, 4, 5)


class TestDefaultQuotaWindow:
    def test_basic_fast(self):
        w = default_quota_window("basic", 1)
        assert w is not None
        assert w.total == BASIC_FAST_LIMIT

    def test_basic_auto_unsupported(self):
        assert default_quota_window("basic", 0) is None

    def test_super_expert(self):
        w = default_quota_window("super", 2)
        assert w is not None
        assert w.total == 50


class TestInferPool:
    def test_auto_50_is_super(self):
        assert infer_pool({0: _w(total=50)}) == "super"

    def test_auto_150_is_heavy(self):
        assert infer_pool({0: _w(total=150)}) == "heavy"

    def test_auto_20_is_basic(self):
        assert infer_pool({0: _w(total=20)}) == "basic"

    def test_missing_auto_is_basic(self):
        assert infer_pool({}) == "basic"

    def test_unknown_total_is_basic(self):
        assert infer_pool({0: _w(total=999)}) == "basic"


class TestNormalizeQuotaWindow:
    def test_basic_fast_clamps_total(self):
        w = _w(remaining=100, total=100, window_seconds=999)
        result = normalize_quota_window("basic", 1, w)
        assert result is not None
        assert result.total == BASIC_FAST_LIMIT
        assert result.remaining == BASIC_FAST_LIMIT

    def test_unsupported_mode_returns_none(self):
        assert normalize_quota_window("basic", 0, _w()) is None

    def test_passthrough_for_non_basic_fast(self):
        w = _w(remaining=42, total=140)
        result = normalize_quota_window("super", 1, w)
        assert result is w

    def test_none_window_returns_none(self):
        assert normalize_quota_window("super", 1, None) is None


class TestNormalizeQuotaSet:
    def test_basic_normalization(self):
        qs = AccountQuotaSet(
            auto=_w(5, 5), fast=_w(50, 50), expert=_w(5, 5),
        )
        result = normalize_quota_set("basic", qs)
        assert result.fast.total == BASIC_FAST_LIMIT
        assert result.auto.total == 0  # falls back to default (unsupported)

    def test_console_set_from_defaults(self):
        qs = AccountQuotaSet(auto=_w(), fast=_w(), expert=_w())
        result = normalize_quota_set("basic", qs)
        assert result.console is not None
        assert result.console.total == BASIC_CONSOLE_LIMIT
