"""Tests for culinary menus, remembered orders, pet companions, pop-up happenings, and bulletin flyers."""

from __future__ import annotations

import random
import unittest

from sunharbor.calendar import TimeSlot, WeatherKind
from sunharbor.culinary import (
    DietaryPreference,
    FlavorProfile,
    PalateProfile,
    resolve_table_culinary_moment,
)
from sunharbor.pets import (
    PetAffinity,
    PetCompanion,
    PetSpecies,
    PetTemperament,
    evaluate_pet_icebreaker,
)
from sunharbor.town_events import (
    BulletinCategory,
    CommunityBulletinBoard,
    pick_eligible_happening,
    resolve_popup_happening,
)
from sunharbor.traits import InterestTag, LoveLanguage, StatBlock
from sunharbor.venues import VenueCategory


class TestCulinaryAndPets(unittest.TestCase):
    def test_palate_dietary_filtering_and_remembered_order_surprise(self) -> None:
        rng = random.Random(19)
        pal_a = PalateProfile(DietaryPreference.PLANT_BASED, FlavorProfile.SPICED_WARM, "oat_cardamom_cortado")
        pal_b = PalateProfile(DietaryPreference.VEGETARIAN, FlavorProfile.FLORAL_HERBAL, "honey_lavender_latte")

        # Date 1 learns order; Date 2 can trigger remembered_favorite_surprise
        res1 = resolve_table_culinary_moment(
            "driftwood_roastery", "a", pal_a, "b", pal_b, LoveLanguage.ACTS_OF_SERVICE, 0, rng
        )
        self.assertIsNotNone(res1.item_proposer)
        self.assertTrue(pal_a.knows_order_for("b"))

        surprises = [
            resolve_table_culinary_moment(
                "driftwood_roastery", "a", pal_a, "b", pal_b, LoveLanguage.ACTS_OF_SERVICE, 2, random.Random(s)
            ).remembered_favorite_surprise
            for s in range(15)
        ]
        self.assertIn(True, surprises)

    def test_pet_companion_venue_rules_and_allergy_check(self) -> None:
        rng = random.Random(51)
        corgi = PetCompanion("pet_1", "Biscuit", PetSpecies.PEMBROKE_CORGI, PetTemperament.GOOFY_EXTROVERT, "owner_1", grooming_neatness=55.0)
        cat = PetCompanion("pet_2", "Mochi", PetSpecies.TUXEDO_CAT, PetTemperament.REGAL_JUDGE, "owner_2")

        self.assertTrue(corgi.can_accompany_to_venue(VenueCategory.PIER, is_outdoor=True))
        self.assertFalse(corgi.can_accompany_to_venue(VenueCategory.BISTRO, is_outdoor=False))
        self.assertFalse(cat.can_accompany_to_venue(VenueCategory.PIER, is_outdoor=True))

        dog_lover_ev = evaluate_pet_icebreaker(corgi, PetAffinity.DOG_ENTHUSIAST, is_indoor_home=False, rng=rng)
        allergy_ev = evaluate_pet_icebreaker(corgi, PetAffinity.MILD_DANDER_ALLERGY, is_indoor_home=True, rng=rng)
        self.assertGreater(dog_lover_ev.spark_bonus_observer, allergy_ev.spark_bonus_observer)
        self.assertTrue(allergy_ev.allergy_sniffle_triggered)


class TestPopUpHappeningsAndBulletin(unittest.TestCase):
    def test_happening_selection_and_bulletin_board_lifecycle(self) -> None:
        rng = random.Random(7)
        spec = pick_eligible_happening(VenueCategory.CAFE, WeatherKind.RAIN_SHOWER, TimeSlot.AFTERNOON, rng)
        self.assertIsNotNone(spec)

        resolved = resolve_popup_happening(
            10, "driftwood_roastery", spec, "a", StatBlock(charm=75), {InterestTag.ESPRESSO_CRAFT},
            "b", StatBlock(charm=70), {InterestTag.POETRY}, rng,
        )
        self.assertGreater(resolved.spark_delta_a, 0.0)

        board = CommunityBulletinBoard()
        flyer = board.post_flyer("res_1", BulletinCategory.TRIVIA_PARTNER, "page_and_press", InterestTag.INDIE_FICTION, current_slot=5, ttl_slots=10)
        self.assertIsNotNone(flyer)
        # Author cannot double-post while open
        self.assertIsNone(board.post_flyer("res_1", BulletinCategory.SPARE_TICKET, "blue_note_lounge", InterestTag.LIVE_JAZZ, current_slot=6))

        claimed = board.claim_matching_flyer("res_2", {InterestTag.INDIE_FICTION, InterestTag.POETRY}, current_slot=8)
        self.assertIsNotNone(claimed)
        self.assertEqual(claimed.claimed_by_id, "res_2")


if __name__ == "__main__":
    unittest.main()
