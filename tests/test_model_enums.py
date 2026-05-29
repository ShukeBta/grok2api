"""Tests for app.control.model.enums."""

from app.control.model.enums import (
    ALL_MODES,
    ALL_MODES_FULL,
    ALL_MODES_WITH_HEAVY,
    MODE_STRINGS,
    Capability,
    ModeId,
    Tier,
)


class TestModeId:
    def test_values(self):
        assert ModeId.AUTO == 0
        assert ModeId.FAST == 1
        assert ModeId.EXPERT == 2
        assert ModeId.HEAVY == 3
        assert ModeId.GROK_4_3 == 4
        assert ModeId.CONSOLE == 5

    def test_to_api_str_standard(self):
        assert ModeId.AUTO.to_api_str() == "auto"
        assert ModeId.FAST.to_api_str() == "fast"
        assert ModeId.EXPERT.to_api_str() == "expert"
        assert ModeId.HEAVY.to_api_str() == "heavy"

    def test_to_api_str_grok_4_3_override(self):
        assert ModeId.GROK_4_3.to_api_str() == "grok-420-computer-use-sa"

    def test_to_api_str_console(self):
        assert ModeId.CONSOLE.to_api_str() == "console"


class TestTier:
    def test_values(self):
        assert Tier.BASIC == 0
        assert Tier.SUPER == 1
        assert Tier.HEAVY == 2


class TestCapability:
    def test_individual_flags(self):
        assert Capability.CHAT == 1
        assert Capability.IMAGE == 2
        assert Capability.IMAGE_EDIT == 4
        assert Capability.VIDEO == 8
        assert Capability.VOICE == 16
        assert Capability.ASSET == 32
        assert Capability.CONSOLE_CHAT == 64

    def test_bitmask_combination(self):
        combined = Capability.CHAT | Capability.IMAGE
        assert bool(combined & Capability.CHAT)
        assert bool(combined & Capability.IMAGE)
        assert not bool(combined & Capability.VIDEO)


class TestModeConstants:
    def test_all_modes(self):
        assert ALL_MODES == (ModeId.AUTO, ModeId.FAST, ModeId.EXPERT)

    def test_all_modes_with_heavy(self):
        assert ALL_MODES_WITH_HEAVY == (ModeId.AUTO, ModeId.FAST, ModeId.EXPERT, ModeId.HEAVY)

    def test_all_modes_full(self):
        assert ALL_MODES_FULL == (
            ModeId.AUTO, ModeId.FAST, ModeId.EXPERT, ModeId.HEAVY, ModeId.GROK_4_3,
        )

    def test_mode_strings(self):
        assert MODE_STRINGS[ModeId.AUTO] == "auto"
        assert MODE_STRINGS[ModeId.FAST] == "fast"
        assert MODE_STRINGS[ModeId.EXPERT] == "expert"
        assert MODE_STRINGS[ModeId.HEAVY] == "heavy"
