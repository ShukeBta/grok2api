"""Tests for app.dataplane.reverse.classifier."""

from app.dataplane.reverse.classifier import classify_result
from app.dataplane.reverse.types import ResultCategory


class TestClassifyResult:
    def test_200_success(self):
        assert classify_result(200) == ResultCategory.SUCCESS

    def test_429_rate_limited(self):
        assert classify_result(429) == ResultCategory.RATE_LIMITED

    def test_401_auth_failure(self):
        assert classify_result(401) == ResultCategory.AUTH_FAILURE

    def test_403_forbidden(self):
        assert classify_result(403) == ResultCategory.FORBIDDEN

    def test_403_cloudflare(self):
        assert classify_result(403, "cf-challenge detected") == ResultCategory.FORBIDDEN

    def test_404_not_found(self):
        assert classify_result(404) == ResultCategory.NOT_FOUND

    def test_500_upstream(self):
        assert classify_result(500) == ResultCategory.UPSTREAM_5XX

    def test_502_upstream(self):
        assert classify_result(502) == ResultCategory.UPSTREAM_5XX

    def test_unknown_status(self):
        assert classify_result(418) == ResultCategory.UNKNOWN


class TestResultCategoryValues:
    def test_success_is_zero(self):
        assert ResultCategory.SUCCESS == 0

    def test_all_unique(self):
        values = [m.value for m in ResultCategory]
        assert len(values) == len(set(values))
