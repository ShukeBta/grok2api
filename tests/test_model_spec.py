"""Tests for app.control.model.spec."""

from app.control.model.enums import Capability, ModeId, Tier
from app.control.model.spec import ModelSpec


def _chat_spec(**kw):
    defaults = dict(
        model_name="test-model",
        mode_id=ModeId.FAST,
        tier=Tier.BASIC,
        capability=Capability.CHAT,
        enabled=True,
        public_name="Test Model",
    )
    defaults.update(kw)
    return ModelSpec(**defaults)


class TestPredicates:
    def test_is_chat(self):
        assert _chat_spec(capability=Capability.CHAT).is_chat()
        assert not _chat_spec(capability=Capability.IMAGE).is_chat()

    def test_is_image(self):
        assert _chat_spec(capability=Capability.IMAGE).is_image()
        assert not _chat_spec(capability=Capability.CHAT).is_image()

    def test_is_image_edit(self):
        assert _chat_spec(capability=Capability.IMAGE_EDIT).is_image_edit()

    def test_is_video(self):
        assert _chat_spec(capability=Capability.VIDEO).is_video()

    def test_is_voice(self):
        assert _chat_spec(capability=Capability.VOICE).is_voice()

    def test_is_console_chat(self):
        assert _chat_spec(capability=Capability.CONSOLE_CHAT).is_console_chat()
        assert not _chat_spec(capability=Capability.CHAT).is_console_chat()


class TestPoolName:
    def test_basic(self):
        assert _chat_spec(tier=Tier.BASIC).pool_name() == "basic"

    def test_super(self):
        assert _chat_spec(tier=Tier.SUPER).pool_name() == "super"

    def test_heavy(self):
        assert _chat_spec(tier=Tier.HEAVY).pool_name() == "heavy"


class TestPoolId:
    def test_basic(self):
        assert _chat_spec(tier=Tier.BASIC).pool_id() == 0

    def test_super(self):
        assert _chat_spec(tier=Tier.SUPER).pool_id() == 1

    def test_heavy(self):
        assert _chat_spec(tier=Tier.HEAVY).pool_id() == 2


class TestPoolCandidates:
    def test_basic_default(self):
        assert _chat_spec(tier=Tier.BASIC).pool_candidates() == (0, 1, 2)

    def test_super_default(self):
        assert _chat_spec(tier=Tier.SUPER).pool_candidates() == (1, 2)

    def test_heavy_default(self):
        assert _chat_spec(tier=Tier.HEAVY).pool_candidates() == (2,)

    def test_basic_prefer_best(self):
        assert _chat_spec(tier=Tier.BASIC, prefer_best=True).pool_candidates() == (2, 1, 0)

    def test_super_prefer_best(self):
        assert _chat_spec(tier=Tier.SUPER, prefer_best=True).pool_candidates() == (2, 1)

    def test_heavy_prefer_best(self):
        assert _chat_spec(tier=Tier.HEAVY, prefer_best=True).pool_candidates() == (2,)


class TestFrozen:
    def test_spec_is_frozen(self):
        spec = _chat_spec()
        try:
            spec.model_name = "other"  # type: ignore[misc]
            assert False, "Should have raised"
        except AttributeError:
            pass
