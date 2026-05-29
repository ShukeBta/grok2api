"""Tests for app.platform.errors."""

from app.platform.errors import (
    AppError,
    AuthError,
    ErrorKind,
    RateLimitError,
    StreamIdleTimeout,
    UpstreamError,
    ValidationError,
)


class TestErrorKind:
    def test_values(self):
        assert ErrorKind.VALIDATION == "invalid_request_error"
        assert ErrorKind.AUTHENTICATION == "authentication_error"
        assert ErrorKind.RATE_LIMIT == "rate_limit_exceeded"
        assert ErrorKind.UPSTREAM == "upstream_error"
        assert ErrorKind.SERVER == "server_error"


class TestAppError:
    def test_defaults(self):
        err = AppError("boom")
        assert err.message == "boom"
        assert err.kind == ErrorKind.SERVER
        assert err.code == "internal_error"
        assert err.status == 500
        assert err.details == {}

    def test_custom_fields(self):
        err = AppError(
            "bad", kind=ErrorKind.VALIDATION, code="v1", status=400, details={"param": "x"}
        )
        assert err.status == 400
        assert err.details == {"param": "x"}

    def test_to_dict(self):
        err = AppError("msg", kind=ErrorKind.SERVER, code="c1")
        d = err.to_dict()
        assert d["error"]["message"] == "msg"
        assert d["error"]["type"] == ErrorKind.SERVER
        assert d["error"]["code"] == "c1"

    def test_to_dict_with_param(self):
        err = AppError("msg", details={"param": "model"})
        d = err.to_dict()
        assert d["error"]["param"] == "model"

    def test_is_exception(self):
        err = AppError("x")
        assert isinstance(err, Exception)
        assert str(err) == "x"


class TestValidationError:
    def test_defaults(self):
        err = ValidationError("bad field", param="name")
        assert err.status == 400
        assert err.kind == ErrorKind.VALIDATION
        assert err.param == "name"


class TestAuthError:
    def test_defaults(self):
        err = AuthError()
        assert err.status == 401
        assert err.kind == ErrorKind.AUTHENTICATION

    def test_custom_message(self):
        err = AuthError("token expired")
        assert err.message == "token expired"


class TestRateLimitError:
    def test_defaults(self):
        err = RateLimitError()
        assert err.status == 429
        assert err.kind == ErrorKind.RATE_LIMIT


class TestUpstreamError:
    def test_defaults(self):
        err = UpstreamError("upstream down")
        assert err.status == 502
        assert err.kind == ErrorKind.UPSTREAM

    def test_custom_status(self):
        err = UpstreamError("bad gw", status=503, body="err body")
        assert err.status == 503
        assert err.details["body"] == "err body"


class TestStreamIdleTimeout:
    def test_message(self):
        err = StreamIdleTimeout(30.0)
        assert "30.0" in err.message
        assert err.status == 504
        assert err.code == "stream_idle_timeout"
