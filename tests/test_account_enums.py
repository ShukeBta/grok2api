"""Tests for app.control.account.enums."""

from app.control.account.enums import AccountStatus, FeedbackKind, QuotaSource


class TestAccountStatus:
    def test_values(self):
        assert AccountStatus.ACTIVE == "active"
        assert AccountStatus.COOLING == "cooling"
        assert AccountStatus.EXPIRED == "expired"
        assert AccountStatus.DISABLED == "disabled"

    def test_is_str_enum(self):
        assert isinstance(AccountStatus.ACTIVE, str)


class TestQuotaSource:
    def test_values(self):
        assert QuotaSource.DEFAULT == 0
        assert QuotaSource.REAL == 1
        assert QuotaSource.ESTIMATED == 2

    def test_int_conversion(self):
        assert int(QuotaSource.REAL) == 1


class TestFeedbackKind:
    def test_all_values(self):
        assert FeedbackKind.SUCCESS == "success"
        assert FeedbackKind.UNAUTHORIZED == "unauthorized"
        assert FeedbackKind.FORBIDDEN == "forbidden"
        assert FeedbackKind.RATE_LIMITED == "rate_limited"
        assert FeedbackKind.SERVER_ERROR == "server_error"
        assert FeedbackKind.DISABLE == "disable"
        assert FeedbackKind.DELETE == "delete"
        assert FeedbackKind.RESTORE == "restore"
