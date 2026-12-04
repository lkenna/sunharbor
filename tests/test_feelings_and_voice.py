"""Tests for asymmetric FeelingsLedger, acceptance isolation, SocialCadenceController, and PG-13 safety."""

from __future__ import annotations

import inspect
import random
import unittest

from sunharbor.feelings import (
    FeelingsLedger,
    RelationshipStage,
    ask_out_acceptance_probability,
)
from sunharbor.traits import AttachmentStyle, ConversationVibe
from sunharbor.voice import (
    MIN_SOCIAL_PAUSE_MS,
    SocialBatteryState,
    SocialCadenceController,
    contains_disallowed_content,
    enforce_romcom_safety,
)


class TestFeelingsAndIsolation(unittest.TestCase):
    def test_ask_out_acceptance_signature_and_partner_fidelity(self) -> None:
        sig = inspect.signature(ask_out_acceptance_probability)
        self.assertEqual(
            tuple(sig.parameters.keys()),
            (
                "invitee_bond",
                "invitee_attachment",
                "invitee_mood",
                "invitee_battery_low",
                "invitee_has_exclusive_partner",
            ),
        )

        ledger = FeelingsLedger("p_1")
        bond = ledger.bond_toward("p_2")
        bond.spark = 62.0
        bond.comfort = 55.0
        bond.trust = 50.0

        # Exclusive partner elsewhere -> strictly 0.0 probability
        self.assertEqual(
            ask_out_acceptance_probability(bond, AttachmentStyle.SECURE, 0.8, False, True),
            0.0,
        )
        p_single = ask_out_acceptance_probability(bond, AttachmentStyle.SECURE, 0.8, False, False)
        self.assertGreater(p_single, 0.55)

    def test_attachment_style_reciprocity_perception_bias(self) -> None:
        rng = random.Random(77)
        anx_ledger = FeelingsLedger("anx")
        rom_ledger = FeelingsLedger("rom")

        b_anx = anx_ledger.bond_toward("crush")
        b_rom = rom_ledger.bond_toward("crush")
        for step in range(4):
            b_anx.record_impression_shift(step, 6.0, 5.0, 3.0, 8.0, 52.0, AttachmentStyle.ANXIOUS, rng)
            b_rom.record_impression_shift(step, 6.0, 5.0, 3.0, 8.0, 52.0, AttachmentStyle.HOPELESS_ROMANTIC, rng)

        self.assertGreater(b_rom.perceived_reciprocity, b_anx.perceived_reciprocity)
        self.assertIn(b_rom.stage, {RelationshipStage.CRUSHING, RelationshipStage.ACQUAINTANCE, RelationshipStage.FRIEND})


class TestVoiceBatteryAndSafety(unittest.TestCase):
    def test_introvert_vs_extrovert_battery_and_reaction_floor(self) -> None:
        rng = random.Random(31)
        intro = SocialCadenceController(extroversion=0.12, composure_stat=45)
        extro = SocialCadenceController(extroversion=0.90, composure_stat=45)

        for _ in range(4):
            intro.step_venue_exposure(venue_noise_level=5, crowd_count=10)
            extro.step_venue_exposure(venue_noise_level=5, crowd_count=10)

        self.assertLess(intro.battery, extro.battery)
        intro.recharge_solo_slot(quiet_hobby=True)
        self.assertNotEqual(intro.state(), SocialBatteryState.PEOPLED_OUT)

        pauses = [intro.sample_reaction_pause_ms(rng, nerves=0.3) for _ in range(150)]
        self.assertGreaterEqual(min(pauses), MIN_SOCIAL_PAUSE_MS)

    def test_romcom_safety_blocks_underage_and_explicit_tokens(self) -> None:
        rng = random.Random(9)
        voice = SocialCadenceController()
        self.assertTrue(contains_disallowed_content("send nsfw message"))
        self.assertIsNone(enforce_romcom_safety("Want to grab coffee?", speaker_age=18, listener_age=25))
        self.assertIsNone(enforce_romcom_safety("explicit content", speaker_age=26, listener_age=27))

        clean = voice.compose_banter(ConversationVibe.PLAYFUL_BANTER, 26, 27, nerves=0.4, rng=rng)
        self.assertIsNotNone(clean)
        self.assertGreaterEqual(clean.reaction_pause_ms, MIN_SOCIAL_PAUSE_MS)


if __name__ == "__main__":
    unittest.main()
