"""Tests for 2D TownMap connectivity, indoor wall LOS occlusion, and wardrobe outfit evaluation."""

from __future__ import annotations

import random
import unittest

from sunharbor.calendar import Season, TimeSlot, WeatherKind
from sunharbor.traits import InterestTag, LoveLanguage
from sunharbor.venues import (
    DISTRICT_HOME_ANCHORS,
    VENUE_CATALOG,
    TownMap,
    VisibleResident,
)
from sunharbor.wardrobe import (
    StyleAesthetic,
    WardrobeCloset,
    assemble_ensemble,
    evaluate_outfit_for_date,
)


class TestTownMapAndViewports(unittest.TestCase):
    def test_all_districts_reach_all_venue_doors(self) -> None:
        tmap = TownMap()
        for dist, home in DISTRICT_HOME_ANCHORS.items():
            for vid, spec in VENUE_CATALOG.items():
                route = tmap.find_path(home, spec.door_pos, max_expansions=1800)
                self.assertTrue(len(route) > 0, f"No sidewalk route from {dist} to {vid}")

    def test_building_walls_block_exterior_sightlines(self) -> None:
        tmap = TownMap()
        cafe_inside = tmap.interior_spot_for_venue("driftwood_roastery", 0)
        arcade_inside = tmap.interior_spot_for_venue("pixel_cove_arcade", 0)
        same_room = VisibleResident("r1", "Clara", 26, cafe_inside, "driftwood_roastery", "cozy_knit", 2, "upbeat", "at_venue:driftwood_roastery")
        other_building = VisibleResident("r2", "Theo", 28, arcade_inside, "pixel_cove_arcade", "athleisure", 1, "radiant", "at_venue:pixel_cove_arcade")

        snap = tmap.capture_viewport(0, "obs", cafe_inside, [same_room, other_building], sight_radius=30)
        self.assertEqual([v.person_id for v in snap.visible_residents], ["r1"])


class TestWardrobeAndGifts(unittest.TestCase):
    def test_outfit_formality_weather_and_repetition_scoring(self) -> None:
        tank_fit = assemble_ensemble(["breathable_climb_tank", "stretch_boulder_pants", "trail_runners"])
        chic_fit = assemble_ensemble(["merino_mockneck", "pleated_evening_slacks", "wool_peacoat", "leather_chelsea_boots"])

        # Upscale bistro in winter rain rewards warm rain-ready evening chic over gym tank
        score_tank, notes_tank = evaluate_outfit_for_date(
            tank_fit, venue_dress_code=4, is_outdoor_venue=True,
            season=Season.WINTER, weather=WeatherKind.RAIN_SHOWER, slot=TimeSlot.EVENING,
        )
        score_chic, _ = evaluate_outfit_for_date(
            chic_fit, venue_dress_code=4, is_outdoor_venue=True,
            season=Season.WINTER, weather=WeatherKind.RAIN_SHOWER, slot=TimeSlot.EVENING,
        )
        self.assertGreater(score_chic, score_tank + 8.0)
        self.assertIn("severely_underdressed", notes_tank)

        # Repeating exact same outfit >= 2 prior dates incurs repetition penalty
        score_fresh, _ = evaluate_outfit_for_date(
            chic_fit, 4, False, Season.AUTUMN, WeatherKind.OVERCAST, TimeSlot.EVENING, already_worn_count_with_date=0
        )
        score_repeat, notes_rep = evaluate_outfit_for_date(
            chic_fit, 4, False, Season.AUTUMN, WeatherKind.OVERCAST, TimeSlot.EVENING, already_worn_count_with_date=3
        )
        self.assertGreater(score_fresh, score_repeat)
        self.assertIn("repeated_same_outfit", notes_rep)

    def test_closet_gift_selection_prefers_thoughtful_over_cliche(self) -> None:
        closet = WardrobeCloset(StyleAesthetic.ARTSY_VINTAGE)
        closet.populate_starter_closet(0.75, random.Random(22))
        closet.add_gift("wilted_supermarket_roses", 1)
        closet.add_gift("first_pressing_jazz_lp", 1)

        chosen = closet.choose_best_gift_for_known_tastes(
            {InterestTag.VINYL_RECORDS, InterestTag.LIVE_JAZZ},
            LoveLanguage.THOUGHTFUL_GIFTS,
        )
        self.assertEqual(chosen, "first_pressing_jazz_lp")


if __name__ == "__main__":
    unittest.main()
