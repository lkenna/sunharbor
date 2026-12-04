"""Tests for personal attributes, attachment styles, compatibility diagnostics, and seasonal calendar."""

from __future__ import annotations

import random
import unittest

from sunharbor.calendar import (
    DAYS_PER_SEASON,
    FESTIVAL_CATALOG,
    SLOTS_PER_DAY,
    Season,
    TimeSlot,
    WeatherKind,
    WorldClock,
    required_warmth_for_weather,
)
from sunharbor.traits import (
    AttachmentStyle,
    ChemistryProfile,
    ConversationVibe,
    DealbreakerIck,
    InterestTag,
    LoveLanguage,
    PersonalityVector,
    StatBlock,
    StatName,
    compute_latent_compatibility,
)


class TestTraitsAndCompatibility(unittest.TestCase):
    def test_stat_practice_progression_and_caps(self) -> None:
        block = StatBlock(charm=45, wit=45, empathy=45, style=45, composure=99)
        gained = block.gain_practice(StatName.CHARM, 500)
        self.assertGreaterEqual(gained, 1)
        self.assertGreater(block.charm, 45)

        block.gain_practice(StatName.COMPOSURE, 5000)
        self.assertEqual(block.composure, 100)

    def test_latent_compatibility_rewards_harmony_over_anxious_avoidant_clash(self) -> None:
        rng = random.Random(10)
        traits_calm = PersonalityVector.sample(rng)
        aligned_a = ChemistryProfile(
            "a",
            AttachmentStyle.SECURE,
            LoveLanguage.QUALITY_TIME,
            ConversationVibe.DEEP_QUESTIONS,
            ConversationVibe.HOBBY_GEEKOUT,
            frozenset({InterestTag.INDIE_FICTION, InterestTag.POETRY, InterestTag.ESPRESSO_CRAFT}),
            frozenset({DealbreakerIck.CHRONICALLY_LATE}),
            traits_calm,
            StatBlock(),
        )
        aligned_b = ChemistryProfile(
            "b",
            AttachmentStyle.SECURE,
            LoveLanguage.QUALITY_TIME,
            ConversationVibe.DEEP_QUESTIONS,
            ConversationVibe.COZY_SMALLTALK,
            frozenset({InterestTag.INDIE_FICTION, InterestTag.POETRY, InterestTag.BOTANY}),
            frozenset(),
            traits_calm,
            StatBlock(),
        )
        clashing_c = ChemistryProfile(
            "c",
            AttachmentStyle.AVOIDANT,
            LoveLanguage.THOUGHTFUL_GIFTS,
            ConversationVibe.COZY_SMALLTALK,
            ConversationVibe.DRY_HUMOR,
            frozenset({InterestTag.RETRO_GAMES}),
            frozenset({DealbreakerIck.ZERO_SHARED_HOBBIES}),
            traits_calm,
            StatBlock(),
        )
        anxious_d = ChemistryProfile(
            "d",
            AttachmentStyle.ANXIOUS,
            LoveLanguage.WORDS_OF_AFFIRMATION,
            ConversationVibe.DEEP_QUESTIONS,
            ConversationVibe.AMBITIOUS_DREAMS,
            frozenset({InterestTag.SAILING}),
            frozenset({DealbreakerIck.ZERO_SHARED_HOBBIES}),
            traits_calm,
            StatBlock(),
        )

        good_diag = compute_latent_compatibility(aligned_a, aligned_b)
        bad_diag = compute_latent_compatibility(clashing_c, anxious_d)
        self.assertGreater(good_diag.overall_score, bad_diag.overall_score + 20.0)
        self.assertIn("anxious_avoidant_push_pull", bad_diag.friction_notes)


class TestCalendarAndFestivals(unittest.TestCase):
    def test_clock_season_rollover_and_festivals(self) -> None:
        rng = random.Random(42)
        clock = WorldClock(rng, start_season=Season.SPRING)
        self.assertEqual(clock.season, Season.SPRING)
        self.assertEqual(clock.current_slot, TimeSlot.MORNING)

        seen_festivals = []
        for _ in range(DAYS_PER_SEASON * SLOTS_PER_DAY):
            fest = clock.active_festival()
            if fest is not None:
                seen_festivals.append(fest.festival_id)
            clock.advance_slot(rng)

        self.assertEqual(clock.season, Season.SUMMER)
        self.assertGreaterEqual(len(seen_festivals), 2)
        self.assertGreater(len(FESTIVAL_CATALOG), 6)
        self.assertGreater(
            required_warmth_for_weather(Season.WINTER, WeatherKind.CRISP_FROST, TimeSlot.LATE_NIGHT),
            required_warmth_for_weather(Season.SUMMER, WeatherKind.SUNNY, TimeSlot.AFTERNOON),
        )


if __name__ == "__main__":
    unittest.main()
