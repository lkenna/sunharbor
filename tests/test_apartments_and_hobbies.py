"""Tests for home apartments, decor upgrades, cozy home evenings, hobby keepsakes, and scrapbooks."""

from __future__ import annotations

import random
import unittest

from sunharbor.apartments import ApartmentRegistry
from sunharbor.careers import CashLedger
from sunharbor.hobbies import HOBBY_PROJECT_CATALOG, HobbyPortfolio, ProjectQuality
from sunharbor.memories import MemoryCategory, MemoryScrapbook, MemoryTone
from sunharbor.traits import (
    AttachmentStyle,
    DealbreakerIck,
    InterestTag,
    LoveLanguage,
    PersonalityVector,
    StatBlock,
)
from sunharbor.venues import DistrictId


class TestApartmentsAndHomeEvenings(unittest.TestCase):
    def test_decor_purchase_clutter_and_home_evening_conservation(self) -> None:
        rng = random.Random(14)
        ledger = CashLedger()
        ledger.record_inflow("initial_savings", 600)
        reg = ApartmentRegistry()

        traits = PersonalityVector.sample(rng)
        interests = {InterestTag.VINYL_RECORDS, InterestTag.BAKING}
        unit = reg.assign_home_for_resident("host_1", DistrictId.OLD_TOWN_ARTS, traits, interests, rng)
        self.assertGreaterEqual(len(unit.installed_decor), 2)

        cash = 600
        cash, bought_decor = reg.purchase_best_decor("host_1", cash, interests, ledger)
        self.assertIsNotNone(bought_decor)
        self.assertTrue(ledger.is_conserved(cash))

        outcome, cash = reg.resolve_home_evening(
            slot_index=20,
            host_id="host_1",
            host_cash=cash,
            host_interests=interests,
            host_charm=60,
            guest_id="guest_1",
            guest_interests={InterestTag.VINYL_RECORDS, InterestTag.POETRY},
            guest_icks={DealbreakerIck.UNDERDRESSED_SLOPPY},
            guest_love_language=LoveLanguage.QUALITY_TIME,
            ledger=ledger,
            rng=rng,
        )
        self.assertIsNotNone(outcome)
        self.assertTrue(ledger.is_conserved(cash))
        self.assertGreaterEqual(outcome.guest_rating, 1.0)


class TestHobbiesAndScrapbook(unittest.TestCase):
    def test_hobby_project_completes_into_handmade_keepsake(self) -> None:
        rng = random.Random(63)
        portfolio = HobbyPortfolio("artist_1")
        stats = StatBlock(style=78, charm=65)
        spec = HOBBY_PROJECT_CATALOG["harbor_watercolor_triptych"]
        portfolio.start_project(spec, slot_index=0)

        keepsake = None
        for step in range(spec.sessions_required):
            keepsake = portfolio.work_on_project(step + 1, stats, rng, collaborator_id="crush_1")

        self.assertIsNotNone(keepsake)
        self.assertIn(keepsake.quality, list(ProjectQuality))
        impact = keepsake.evaluate_gift_impact(
            "crush_1", {InterestTag.WATERCOLOR_ART}, LoveLanguage.THOUGHTFUL_GIFTS
        )
        self.assertGreater(impact, 14.0)

    def test_scrapbook_inside_jokes_and_selective_rumination(self) -> None:
        rng = random.Random(88)
        book = MemoryScrapbook("res_001")
        book.record_memory(4, MemoryCategory.FIRST_MEETING, MemoryTone.BUTTERFLIES, "res_002", "driftwood_roastery", "Met over espresso")
        book.record_memory(12, MemoryCategory.DATE_MISHAP, MemoryTone.CRINGE_AWKWARD, "res_003", "pixel_cove_arcade", "Awkward silence")

        joke = book.mint_inside_joke("res_002", 16, "driftwood_roastery", rng)
        self.assertTrue(len(joke.tagline) > 5)
        recalled = book.recall_inside_joke_with("res_002", rng)
        self.assertIsNotNone(recalled)
        self.assertEqual(recalled[0].callbacks_count, 1)

        mem, _, _ = book.ruminate_during_solo_slot(AttachmentStyle.ANXIOUS, rng)
        self.assertIsNotNone(mem)
        self.assertEqual(book.milestone_for("res_002").first_met_slot, 4)


if __name__ == "__main__":
    unittest.main()
