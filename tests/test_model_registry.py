"""Tests for app.control.model.registry."""

import pytest

from app.control.model.enums import Capability
from app.control.model.registry import (
    MODELS,
    get,
    list_by_capability,
    list_enabled,
    resolve,
)


class TestGet:
    def test_known_model(self):
        spec = get("grok-4.20-0309-non-reasoning")
        assert spec is not None
        assert spec.model_name == "grok-4.20-0309-non-reasoning"

    def test_unknown_model(self):
        assert get("nonexistent-model") is None


class TestResolve:
    def test_known_model(self):
        spec = resolve("grok-4.20-0309-non-reasoning")
        assert spec.model_name == "grok-4.20-0309-non-reasoning"

    def test_unknown_raises(self):
        with pytest.raises(ValueError, match="Unknown model"):
            resolve("nonexistent-model")


class TestListEnabled:
    def test_returns_only_enabled(self):
        enabled = list_enabled()
        assert all(m.enabled for m in enabled)

    def test_nonempty(self):
        assert len(list_enabled()) > 0


class TestListByCapability:
    def test_chat_models(self):
        chat = list_by_capability(Capability.CHAT)
        assert len(chat) > 0
        assert all(m.is_chat() for m in chat)

    def test_image_models(self):
        image = list_by_capability(Capability.IMAGE)
        assert len(image) > 0
        assert all(m.is_image() for m in image)

    def test_video_models(self):
        video = list_by_capability(Capability.VIDEO)
        assert len(video) > 0
        assert all(m.is_video() for m in video)


class TestModelsConsistency:
    def test_no_duplicate_names(self):
        names = [m.model_name for m in MODELS]
        assert len(names) == len(set(names))

    def test_all_have_public_name(self):
        for m in MODELS:
            assert m.public_name, f"{m.model_name} has empty public_name"
