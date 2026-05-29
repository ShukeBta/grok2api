"""Tests for app.control.account.models."""

import pytest

from app.control.account.enums import QuotaSource
from app.control.account.models import (
    AccountChangeSet,
    AccountMutationResult,
    AccountPage,
    AccountQuotaSet,
    AccountRecord,
    AccountUsageStats,
    QuotaWindow,
    RuntimeSnapshot,
)


# ---- helpers ----

def _window(remaining=10, total=20, window_seconds=7200, **kw):
    defaults = dict(
        remaining=remaining, total=total, window_seconds=window_seconds,
        reset_at=None, synced_at=None, source=QuotaSource.DEFAULT,
    )
    defaults.update(kw)
    return QuotaWindow(**defaults)


# ---- QuotaWindow ----

class TestQuotaWindow:
    def test_is_exhausted_true(self):
        assert _window(remaining=0).is_exhausted()

    def test_is_exhausted_false(self):
        assert not _window(remaining=5).is_exhausted()

    def test_is_exhausted_negative(self):
        assert _window(remaining=-1).is_exhausted()

    def test_is_window_expired_no_reset(self):
        assert not _window(reset_at=None).is_window_expired(1000)

    def test_is_window_expired_before(self):
        assert not _window(reset_at=2000).is_window_expired(1000)

    def test_is_window_expired_at(self):
        assert _window(reset_at=1000).is_window_expired(1000)

    def test_is_window_expired_after(self):
        assert _window(reset_at=1000).is_window_expired(2000)

    def test_round_trip(self):
        w = _window(remaining=5, total=10, window_seconds=3600, reset_at=9999, synced_at=8888)
        d = w.to_dict()
        w2 = QuotaWindow.from_dict(d)
        assert w2.remaining == 5
        assert w2.total == 10
        assert w2.window_seconds == 3600
        assert w2.reset_at == 9999
        assert w2.synced_at == 8888
        assert w2.source == QuotaSource.DEFAULT

    def test_from_dict_defaults(self):
        w = QuotaWindow.from_dict({})
        assert w.remaining == 0
        assert w.total == 0
        assert w.source == QuotaSource.DEFAULT


# ---- AccountQuotaSet ----

class TestAccountQuotaSet:
    def _make_qs(self):
        return AccountQuotaSet(
            auto=_window(10, 50),
            fast=_window(20, 140),
            expert=_window(5, 50),
            heavy=_window(3, 20),
            grok_4_3=_window(7, 50),
            console=_window(15, 30),
        )

    def test_get_modes(self):
        qs = self._make_qs()
        assert qs.get(0) is qs.auto
        assert qs.get(1) is qs.fast
        assert qs.get(2) is qs.expert
        assert qs.get(3) is qs.heavy
        assert qs.get(4) is qs.grok_4_3
        assert qs.get(5) is qs.console
        assert qs.get(99) is None

    def test_set_modes(self):
        qs = self._make_qs()
        new_w = _window(99, 99)
        for mode_id in range(6):
            qs.set(mode_id, new_w)
            assert qs.get(mode_id) is new_w

    def test_round_trip(self):
        qs = self._make_qs()
        d = qs.to_dict()
        qs2 = AccountQuotaSet.from_dict(d)
        assert qs2.auto.remaining == 10
        assert qs2.fast.remaining == 20
        assert qs2.expert.remaining == 5
        assert qs2.heavy is not None and qs2.heavy.remaining == 3
        assert qs2.grok_4_3 is not None and qs2.grok_4_3.remaining == 7
        assert qs2.console is not None and qs2.console.remaining == 15

    def test_round_trip_without_optional(self):
        qs = AccountQuotaSet(
            auto=_window(10, 50), fast=_window(20, 140), expert=_window(5, 50),
        )
        d = qs.to_dict()
        assert "heavy" not in d
        assert "grok_4_3" not in d
        qs2 = AccountQuotaSet.from_dict(d)
        assert qs2.heavy is None
        assert qs2.grok_4_3 is None


# ---- AccountUsageStats ----

class TestAccountUsageStats:
    def test_defaults(self):
        s = AccountUsageStats()
        assert s.use_count == 0
        assert s.fail_count == 0
        assert s.sync_count == 0

    def test_round_trip(self):
        s = AccountUsageStats(use_count=10, fail_count=2, sync_count=3)
        d = s.to_dict()
        s2 = AccountUsageStats.from_dict(d)
        assert s2.use_count == 10
        assert s2.fail_count == 2
        assert s2.sync_count == 3


# ---- AccountRecord validators ----

class TestAccountRecordTokenValidator:
    def test_strip_sso_prefix(self):
        r = AccountRecord(token="sso=abc123")
        assert r.token == "abc123"

    def test_normalize_unicode_dash(self):
        r = AccountRecord(token="abc\u2014def")
        assert r.token == "abc-def"

    def test_strip_zero_width_chars(self):
        r = AccountRecord(token="abc\u200bdef")
        assert r.token == "abcdef"

    def test_empty_after_normalize_raises(self):
        with pytest.raises(ValueError):
            AccountRecord(token="\u200b\u200c")

    def test_none_raises(self):
        with pytest.raises(ValueError):
            AccountRecord(token=None)


class TestAccountRecordPoolValidator:
    def test_basic(self):
        r = AccountRecord(token="t1", pool="basic")
        assert r.pool == "basic"

    def test_super(self):
        r = AccountRecord(token="t1", pool="super")
        assert r.pool == "super"

    def test_heavy(self):
        r = AccountRecord(token="t1", pool="heavy")
        assert r.pool == "heavy"

    def test_auto_maps_to_basic(self):
        r = AccountRecord(token="t1", pool="auto")
        assert r.pool == "basic"

    def test_empty_maps_to_super(self):
        # Note: `("")` in `("super")` is True because ("super") is a str,
        # not a tuple, and "" is a substring of every string.
        r = AccountRecord(token="t1", pool="")
        assert r.pool == "super"

    def test_unknown_raises(self):
        with pytest.raises(ValueError):
            AccountRecord(token="t1", pool="unknown")


class TestAccountRecordTagsValidator:
    def test_none_returns_empty(self):
        r = AccountRecord(token="t1", tags=None)
        assert r.tags == []

    def test_csv_string(self):
        r = AccountRecord(token="t1", tags="nsfw, vip")
        assert r.tags == ["nsfw", "vip"]

    def test_deduplication(self):
        r = AccountRecord(token="t1", tags=["a", "b", "a"])
        assert r.tags == ["a", "b"]

    def test_empty_tags_filtered(self):
        r = AccountRecord(token="t1", tags=["a", "", "b"])
        assert r.tags == ["a", "b"]


class TestAccountRecordProperties:
    def test_is_nsfw(self):
        r = AccountRecord(token="t1", tags=["nsfw"])
        assert r.is_nsfw
        r2 = AccountRecord(token="t2", tags=[])
        assert not r2.is_nsfw

    def test_is_super(self):
        r = AccountRecord(token="t1", pool="super")
        assert r.is_super

    def test_is_heavy(self):
        r = AccountRecord(token="t1", pool="heavy")
        assert r.is_heavy

    def test_is_deleted(self):
        r = AccountRecord(token="t1", deleted_at=1000)
        assert r.is_deleted()
        r2 = AccountRecord(token="t2")
        assert not r2.is_deleted()

    def test_quota_set(self):
        r = AccountRecord(token="t1")
        qs = r.quota_set()
        assert isinstance(qs, AccountQuotaSet)

    def test_with_quota_set(self):
        r = AccountRecord(token="t1")
        qs = AccountQuotaSet(
            auto=_window(1, 1), fast=_window(2, 2), expert=_window(3, 3),
        )
        r2 = r.with_quota_set(qs)
        assert r2.quota == qs.to_dict()
        assert r.quota != r2.quota


# ---- Lightweight result types ----

class TestLightweightModels:
    def test_account_mutation_result(self):
        r = AccountMutationResult(upserted=1, deleted=2, revision=5)
        assert r.upserted == 1
        assert r.deleted == 2

    def test_account_page(self):
        p = AccountPage(total=100, page=2, page_size=25, total_pages=4)
        assert p.total == 100
        assert p.page == 2

    def test_account_change_set(self):
        cs = AccountChangeSet(revision=3, deleted_tokens=["t1"])
        assert cs.deleted_tokens == ["t1"]

    def test_runtime_snapshot(self):
        rs = RuntimeSnapshot(revision=7)
        assert rs.revision == 7
        assert rs.items == []
