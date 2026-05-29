"""Tests for app.dataplane.reverse.protocol.xai_usage (pure functions only)."""

from app.dataplane.reverse.protocol.xai_usage import (
    is_invalid_credentials_body,
    is_invalid_credentials_error,
    parse_rate_limits,
)
from app.platform.errors import UpstreamError


class TestParseRateLimits:
    def test_full_response(self):
        body = {
            "windowSizeSeconds": 7200,
            "remainingQueries": 42,
            "totalQueries": 50,
        }
        result = parse_rate_limits(body)
        assert result is not None
        assert result["remaining"] == 42
        assert result["total"] == 50
        assert result["window_seconds"] == 7200

    def test_missing_remaining_returns_none(self):
        assert parse_rate_limits({}) is None

    def test_missing_total_uses_remaining(self):
        body = {"remainingQueries": 10}
        result = parse_rate_limits(body)
        assert result is not None
        assert result["total"] == 10

    def test_missing_window_uses_default(self):
        body = {"remainingQueries": 10, "totalQueries": 20}
        result = parse_rate_limits(body, default_window_seconds=3600)
        assert result is not None
        assert result["window_seconds"] == 3600


class TestIsInvalidCredentialsBody:
    def test_invalid_credentials(self):
        assert is_invalid_credentials_body("invalid-credentials")

    def test_bad_credentials(self):
        assert is_invalid_credentials_body("bad-credentials")

    def test_blocked_user(self):
        assert is_invalid_credentials_body("blocked-user")

    def test_session_not_found(self):
        assert is_invalid_credentials_body("Session not found")

    def test_account_suspended(self):
        assert is_invalid_credentials_body("Account Suspended")

    def test_token_revoked(self):
        assert is_invalid_credentials_body("token revoked")

    def test_token_expired(self):
        assert is_invalid_credentials_body("token expired")

    def test_email_domain_rejected(self):
        assert is_invalid_credentials_body("email-domain-rejected")

    def test_failed_to_look_up_session(self):
        assert is_invalid_credentials_body("failed to look up session id")

    def test_normal_body(self):
        assert not is_invalid_credentials_body("OK")

    def test_empty(self):
        assert not is_invalid_credentials_body("")

    def test_none(self):
        assert not is_invalid_credentials_body(None)

    def test_case_insensitive(self):
        assert is_invalid_credentials_body("INVALID-CREDENTIALS")
        assert is_invalid_credentials_body("Blocked-User")


class TestIsInvalidCredentialsError:
    def test_upstream_401_with_marker(self):
        exc = UpstreamError("fail", status=401, body="invalid-credentials")
        assert is_invalid_credentials_error(exc)

    def test_upstream_403_with_blocked_user(self):
        exc = UpstreamError("fail", status=403, body="blocked-user")
        assert is_invalid_credentials_error(exc)

    def test_upstream_400_with_marker(self):
        exc = UpstreamError("fail", status=400, body="bad-credentials")
        assert is_invalid_credentials_error(exc)

    def test_upstream_500_not_matched(self):
        exc = UpstreamError("fail", status=500, body="invalid-credentials")
        assert not is_invalid_credentials_error(exc)

    def test_upstream_401_no_marker(self):
        exc = UpstreamError("fail", status=401, body="timeout")
        assert not is_invalid_credentials_error(exc)

    def test_not_upstream_error(self):
        exc = ValueError("invalid-credentials")
        assert not is_invalid_credentials_error(exc)
