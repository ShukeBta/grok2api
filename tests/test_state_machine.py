"""Tests for app.control.account.state_machine."""

from app.control.account.enums import AccountStatus, FeedbackKind, QuotaSource
from app.control.account.models import AccountQuotaSet, AccountRecord, QuotaWindow
from app.control.account.state_machine import (
    AccountFeedback,
    StatePolicy,
    apply_feedback,
    clear_failures,
    derive_status,
    is_manageable,
    is_selectable,
)


def _window(remaining=10, total=20, window_seconds=7200):
    return QuotaWindow(
        remaining=remaining, total=total, window_seconds=window_seconds,
        reset_at=None, synced_at=None, source=QuotaSource.DEFAULT,
    )


def _record(status=AccountStatus.ACTIVE, pool="super", **kw):
    qs = AccountQuotaSet(
        auto=_window(10, 50), fast=_window(20, 140), expert=_window(5, 50),
    )
    defaults = dict(token="test-token", pool=pool, status=status, quota=qs.to_dict())
    defaults.update(kw)
    return AccountRecord(**defaults)


# ---- AccountFeedback.from_status_code ----

class TestAccountFeedbackFromStatusCode:
    def test_200(self):
        fb = AccountFeedback.from_status_code(200)
        assert fb.kind == FeedbackKind.SUCCESS

    def test_401(self):
        fb = AccountFeedback.from_status_code(401)
        assert fb.kind == FeedbackKind.UNAUTHORIZED

    def test_403(self):
        fb = AccountFeedback.from_status_code(403)
        assert fb.kind == FeedbackKind.FORBIDDEN

    def test_429(self):
        fb = AccountFeedback.from_status_code(429)
        assert fb.kind == FeedbackKind.RATE_LIMITED

    def test_500(self):
        fb = AccountFeedback.from_status_code(500)
        assert fb.kind == FeedbackKind.SERVER_ERROR

    def test_502(self):
        fb = AccountFeedback.from_status_code(502)
        assert fb.kind == FeedbackKind.SERVER_ERROR

    def test_other_status(self):
        fb = AccountFeedback.from_status_code(418)
        assert fb.kind == FeedbackKind.SERVER_ERROR

    def test_apply_usage_false(self):
        fb = AccountFeedback.from_status_code(200)
        assert fb.apply_usage is False


# ---- derive_status ----

class TestDeriveStatus:
    def test_active_stays_active(self):
        r = _record(status=AccountStatus.ACTIVE)
        assert derive_status(r) == AccountStatus.ACTIVE

    def test_disabled_stays_disabled(self):
        r = _record(status=AccountStatus.DISABLED)
        assert derive_status(r) == AccountStatus.DISABLED

    def test_expired_stays_expired(self):
        r = _record(status=AccountStatus.EXPIRED)
        assert derive_status(r) == AccountStatus.EXPIRED

    def test_cooling_with_no_cooldown_until(self):
        r = _record(status=AccountStatus.COOLING)
        assert derive_status(r) == AccountStatus.COOLING

    def test_cooling_not_expired_yet(self):
        r = _record(status=AccountStatus.COOLING, ext={"cooldown_until": 9999999999999})
        assert derive_status(r, now=1000) == AccountStatus.COOLING

    def test_cooling_expired(self):
        r = _record(status=AccountStatus.COOLING, ext={"cooldown_until": 1000})
        assert derive_status(r, now=2000) == AccountStatus.ACTIVE


# ---- is_selectable ----

class TestIsSelectable:
    def test_active_with_remaining(self):
        r = _record(status=AccountStatus.ACTIVE)
        assert is_selectable(r, mode_id=0)

    def test_active_but_exhausted(self):
        qs = AccountQuotaSet(
            auto=_window(0, 50), fast=_window(20, 140), expert=_window(5, 50),
        )
        r = _record(status=AccountStatus.ACTIVE, quota=qs.to_dict())
        assert not is_selectable(r, mode_id=0)

    def test_disabled_not_selectable(self):
        r = _record(status=AccountStatus.DISABLED)
        assert not is_selectable(r, mode_id=0)

    def test_deleted_not_selectable(self):
        r = _record(deleted_at=1000)
        assert not is_selectable(r, mode_id=0)

    def test_cooling_but_expired_is_selectable(self):
        r = _record(status=AccountStatus.COOLING, ext={"cooldown_until": 1000})
        assert is_selectable(r, mode_id=0, now=2000)


# ---- is_manageable ----

class TestIsManageable:
    def test_active(self):
        assert is_manageable(_record(status=AccountStatus.ACTIVE))

    def test_cooling(self):
        assert is_manageable(_record(status=AccountStatus.COOLING))

    def test_disabled(self):
        assert not is_manageable(_record(status=AccountStatus.DISABLED))

    def test_expired(self):
        assert not is_manageable(_record(status=AccountStatus.EXPIRED))

    def test_deleted(self):
        assert not is_manageable(_record(deleted_at=1000))


# ---- apply_feedback ----

class TestApplyFeedback:
    def test_success_decrements_remaining(self):
        r = _record()
        fb = AccountFeedback(kind=FeedbackKind.SUCCESS, mode_id=0, at=1000)
        r2 = apply_feedback(r, fb)
        qs = r2.quota_set()
        assert qs.auto.remaining == 9  # was 10

    def test_success_with_apply_usage_increments_use_count(self):
        r = _record()
        fb = AccountFeedback(kind=FeedbackKind.SUCCESS, mode_id=0, at=1000, apply_usage=True)
        r2 = apply_feedback(r, fb)
        assert r2.usage_use_count == 1
        assert r2.last_use_at == 1000

    def test_success_without_apply_usage(self):
        r = _record()
        fb = AccountFeedback(kind=FeedbackKind.SUCCESS, mode_id=0, at=1000, apply_usage=False)
        r2 = apply_feedback(r, fb)
        assert r2.usage_use_count == 0

    def test_rate_limited_sets_cooling(self):
        r = _record()
        fb = AccountFeedback(kind=FeedbackKind.RATE_LIMITED, mode_id=0, at=1000)
        r2 = apply_feedback(r, fb)
        assert r2.status == AccountStatus.COOLING

    def test_rate_limited_zeroes_remaining(self):
        r = _record()
        fb = AccountFeedback(kind=FeedbackKind.RATE_LIMITED, mode_id=0, at=1000)
        r2 = apply_feedback(r, fb)
        qs = r2.quota_set()
        assert qs.auto.remaining == 0

    def test_rate_limited_with_retry_after(self):
        r = _record()
        fb = AccountFeedback(
            kind=FeedbackKind.RATE_LIMITED, mode_id=0, at=1000,
            retry_after_ms=5000,
        )
        r2 = apply_feedback(r, fb)
        assert r2.ext.get("cooldown_until") == 6000

    def test_unauthorized_confirmed_expires(self):
        r = _record()
        fb = AccountFeedback(
            kind=FeedbackKind.UNAUTHORIZED, mode_id=0, at=1000,
            confirm_expired=True, reason="token_expired",
        )
        r2 = apply_feedback(r, fb)
        assert r2.status == AccountStatus.EXPIRED

    def test_unauthorized_unconfirmed_no_expire(self):
        r = _record()
        fb = AccountFeedback(
            kind=FeedbackKind.UNAUTHORIZED, mode_id=0, at=1000,
            confirm_expired=False,
        )
        r2 = apply_feedback(r, fb)
        assert r2.status == AccountStatus.ACTIVE

    def test_forbidden_disables_after_strikes(self):
        policy = StatePolicy(forbidden_strikes=2)
        r = _record()
        fb1 = AccountFeedback(kind=FeedbackKind.FORBIDDEN, mode_id=0, at=1000)
        r2 = apply_feedback(r, fb1, policy=policy)
        assert r2.status == AccountStatus.ACTIVE  # 1st strike

        fb2 = AccountFeedback(kind=FeedbackKind.FORBIDDEN, mode_id=0, at=2000)
        r3 = apply_feedback(r2, fb2, policy=policy)
        assert r3.status == AccountStatus.DISABLED  # 2nd strike

    def test_disable_feedback(self):
        r = _record()
        fb = AccountFeedback(kind=FeedbackKind.DISABLE, mode_id=0, at=1000)
        r2 = apply_feedback(r, fb)
        assert r2.status == AccountStatus.DISABLED

    def test_restore_feedback(self):
        r = _record(status=AccountStatus.DISABLED, ext={"disabled_at": 500})
        fb = AccountFeedback(kind=FeedbackKind.RESTORE, mode_id=0, at=1000)
        r2 = apply_feedback(r, fb)
        assert r2.status == AccountStatus.ACTIVE
        assert "disabled_at" not in r2.ext

    def test_quota_window_from_feedback(self):
        r = _record()
        real_win = QuotaWindow(
            remaining=42, total=50, window_seconds=7200,
            reset_at=99999, synced_at=1000, source=QuotaSource.REAL,
        )
        fb = AccountFeedback(
            kind=FeedbackKind.SUCCESS, mode_id=0, at=1000,
            quota_window=real_win,
        )
        r2 = apply_feedback(r, fb)
        qs = r2.quota_set()
        assert qs.auto.remaining == 42
        assert qs.auto.source == QuotaSource.REAL
        assert r2.usage_sync_count == 1

    def test_fail_increments_fail_count(self):
        r = _record()
        fb = AccountFeedback(kind=FeedbackKind.SERVER_ERROR, mode_id=0, at=1000, reason="500")
        r2 = apply_feedback(r, fb)
        assert r2.usage_fail_count == 1
        assert r2.last_fail_at == 1000

    def test_original_not_mutated(self):
        r = _record()
        fb = AccountFeedback(kind=FeedbackKind.SUCCESS, mode_id=0, at=1000)
        r2 = apply_feedback(r, fb)
        assert r is not r2
        # Original quota unchanged
        assert r.quota_set().auto.remaining == 10


# ---- clear_failures ----

class TestClearFailures:
    def test_resets_to_active(self):
        r = _record(
            status=AccountStatus.DISABLED,
            usage_fail_count=5,
            last_fail_at=1000,
            last_fail_reason="forbidden",
            ext={"cooldown_until": 9999, "disabled_at": 500, "forbidden_strikes": 3},
        )
        r2 = clear_failures(r)
        assert r2.status == AccountStatus.ACTIVE
        assert r2.usage_fail_count == 0
        assert r2.last_fail_at is None
        assert r2.last_fail_reason is None
        assert r2.state_reason is None
        assert "cooldown_until" not in r2.ext
        assert "disabled_at" not in r2.ext
        assert "forbidden_strikes" not in r2.ext
