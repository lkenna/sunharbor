"""Spontaneous rom-com neighborhood micro-happenings and the Sunharbor community bulletin board."""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, Iterable, List, Optional, Sequence, Set, Tuple

from sunharbor.calendar import TimeSlot, WeatherKind
from sunharbor.traits import InterestTag, StatBlock, StatName
from sunharbor.venues import VenueCategory


class HappeningOutcomeTone(str, Enum):
    CHARMING_SPARK = "charming_spark"
    SHARED_LAUGH = "shared_laugh"
    AWKWARD_FUMBLE = "awkward_fumble"


@dataclass(frozen=True)
class PopUpHappeningSpec:
    happening_id: str
    title: str
    venue_categories: Tuple[VenueCategory, ...]
    weather_filter: Optional[Tuple[WeatherKind, ...]]
    slot_filter: Optional[Tuple[TimeSlot, ...]]
    tested_stat: StatName
    difficulty: int
    related_interest: InterestTag
    success_spark_bonus: float
    success_comfort_bonus: float
    fumble_awkward_delta: float
    narrative_blurb: str


POPUP_HAPPENING_CATALOG: Dict[str, PopUpHappeningSpec] = {
    h.happening_id: h
    for h in (
        PopUpHappeningSpec(
            "cloudburst_striped_awning",
            "Shared Awning in a Sudden Cloudburst",
            (VenueCategory.CAFE, VenueCategory.BOOKSHOP, VenueCategory.BAKERY, VenueCategory.MARKET),
            (WeatherKind.RAIN_SHOWER, WeatherKind.HARBOR_FOG),
            None,
            StatName.CHARM,
            42,
            InterestTag.ESPRESSO_CRAFT,
            8.5,
            6.0,
            4.5,
            "ducked under the same striped awning while rain drummed on the cobblestones",
        ),
        PopUpHappeningSpec(
            "bookshop_trivia_tiebreaker",
            "Impromptu Two-Person Bookshop Trivia",
            (VenueCategory.BOOKSHOP, VenueCategory.CAFE),
            None,
            (TimeSlot.AFTERNOON, TimeSlot.EVENING),
            StatName.WIT,
            46,
            InterestTag.INDIE_FICTION,
            7.5,
            7.0,
            3.5,
            "teamed up on a last-minute literary trivia tiebreaker round",
        ),
        PopUpHappeningSpec(
            "runaway_bakery_terrier",
            "The Baker's Runaway Golden Terrier",
            (VenueCategory.BAKERY, VenueCategory.PARK, VenueCategory.MARKET),
            None,
            (TimeSlot.MORNING, TimeSlot.AFTERNOON),
            StatName.EMPATHY,
            38,
            InterestTag.BAKING,
            7.0,
            8.5,
            2.5,
            "helped corral the bakery terrier trotting off with a paper baguette bag",
        ),
        PopUpHappeningSpec(
            "pier_violin_busker",
            "Boardwalk Violinist Song Request",
            (VenueCategory.PIER, VenueCategory.LOUNGE),
            (WeatherKind.STARRY_CLEAR, WeatherKind.COASTAL_BREEZE, WeatherKind.SUNNY),
            (TimeSlot.EVENING, TimeSlot.LATE_NIGHT),
            StatName.CHARM,
            48,
            InterestTag.LIVE_JAZZ,
            9.5,
            5.5,
            4.0,
            "paused by the lighthouse railing while a street violinist played an old standard",
        ),
        PopUpHappeningSpec(
            "coastal_candlelight_flicker",
            "Brief Harbor Wind Candlelight Flicker",
            (VenueCategory.BISTRO, VenueCategory.LOUNGE, VenueCategory.CAFE),
            None,
            (TimeSlot.EVENING, TimeSlot.LATE_NIGHT),
            StatName.COMPOSURE,
            44,
            InterestTag.POETRY,
            8.5,
            6.5,
            3.5,
            "kept the conversation glowing by candlelight when the harbor breeze flickered the lamps",
        ),
        PopUpHappeningSpec(
            "kiln_swapped_glaze_mugs",
            "Mismatched Kiln Shelf Glaze Discovery",
            (VenueCategory.STUDIO, VenueCategory.GALLERY),
            None,
            (TimeSlot.AFTERNOON, TimeSlot.EVENING),
            StatName.WIT,
            40,
            InterestTag.CERAMICS,
            7.0,
            7.5,
            3.0,
            "laughed over two accidentally swapped glaze tests fresh out of the kiln",
        ),
        PopUpHappeningSpec(
            "orchard_peach_sample_tray",
            "Warm Orchard Peach Tasting Stall",
            (VenueCategory.MARKET, VenueCategory.BAKERY),
            (WeatherKind.SUNNY, WeatherKind.COASTAL_BREEZE),
            (TimeSlot.MORNING, TimeSlot.AFTERNOON, TimeSlot.EVENING),
            StatName.CHARM,
            36,
            InterestTag.STREET_FOOD,
            6.5,
            6.5,
            2.0,
            "split the last two honey-peach samples at the farm stand",
        ),
        PopUpHappeningSpec(
            "bouldering_crux_spot",
            "Encouraging Beta on an Overhang Problem",
            (VenueCategory.GYM,),
            None,
            None,
            StatName.EMPATHY,
            44,
            InterestTag.BOULDERING,
            7.5,
            7.0,
            3.5,
            "shared foothold beta that finally unlocked the corner overhang route",
        ),
        PopUpHappeningSpec(
            "vinyl_crate_same_sleeve",
            "Reaching for the Exact Same Vinyl Sleeve",
            (VenueCategory.MARKET, VenueCategory.LOUNGE, VenueCategory.BOOKSHOP),
            None,
            None,
            StatName.STYLE,
            43,
            InterestTag.VINYL_RECORDS,
            9.0,
            6.0,
            3.0,
            "reached for the exact same rare quartet LP in the crate at the same second",
        ),
        PopUpHappeningSpec(
            "perseid_harbor_streak",
            "Unexpected Meteor Streak Over the Water",
            (VenueCategory.PIER, VenueCategory.PARK),
            (WeatherKind.STARRY_CLEAR,),
            (TimeSlot.EVENING, TimeSlot.LATE_NIGHT),
            StatName.COMPOSURE,
            35,
            InterestTag.STARGAZING,
            10.0,
            7.5,
            1.5,
            "caught a bright green meteor streaking right past the harbor beacon",
        ),
        PopUpHappeningSpec(
            "arcade_high_score_crowd",
            "Sudden Co-Op Boss Stage Crowd Cheer",
            (VenueCategory.ARCADE,),
            None,
            (TimeSlot.AFTERNOON, TimeSlot.EVENING, TimeSlot.LATE_NIGHT),
            StatName.WIT,
            45,
            InterestTag.RETRO_GAMES,
            8.0,
            6.5,
            4.0,
            "cleared the final co-op cabinet stage on a single shared quarter",
        ),
        PopUpHappeningSpec(
            "foghorn_espresso_save",
            "Reflex Espresso Lid Save at the Ferry Horn",
            (VenueCategory.CAFE, VenueCategory.PIER, VenueCategory.BAKERY),
            None,
            None,
            StatName.COMPOSURE,
            47,
            InterestTag.SAILING,
            7.0,
            6.0,
            5.0,
            "saved a tipping porcelain cortado right as the noon ferry horn boomed",
        ),
    )
}


@dataclass(frozen=True)
class ResolvedHappening:
    slot_index: int
    happening_id: str
    venue_id: str
    person_a: str
    person_b: str
    outcome_tone: HappeningOutcomeTone
    spark_delta_a: float
    spark_delta_b: float
    comfort_delta: float
    awkward_delta: float
    summary: str


def pick_eligible_happening(
    venue_category: VenueCategory,
    weather: WeatherKind,
    slot: TimeSlot,
    rng: random.Random,
) -> Optional[PopUpHappeningSpec]:
    matches: List[PopUpHappeningSpec] = []
    for spec in POPUP_HAPPENING_CATALOG.values():
        if venue_category not in spec.venue_categories:
            continue
        if spec.weather_filter is not None and weather not in spec.weather_filter:
            continue
        if spec.slot_filter is not None and slot not in spec.slot_filter:
            continue
        matches.append(spec)
    if not matches:
        return None
    return rng.choice(matches)


def resolve_popup_happening(
    slot_index: int,
    venue_id: str,
    spec: PopUpHappeningSpec,
    person_a_id: str,
    stats_a: StatBlock,
    interests_a: Set[InterestTag],
    person_b_id: str,
    stats_b: StatBlock,
    interests_b: Set[InterestTag],
    rng: random.Random,
) -> ResolvedHappening:
    """Evaluate a spontaneous rom-com happening between two people at the same venue."""
    combined_stat = (stats_a.get(spec.tested_stat) + stats_b.get(spec.tested_stat)) * 0.5
    interest_boost = 10.0 if (spec.related_interest in interests_a or spec.related_interest in interests_b) else 0.0
    roll = combined_stat + interest_boost + rng.uniform(-14.0, 18.0)

    if roll >= spec.difficulty + 12:
        tone = HappeningOutcomeTone.CHARMING_SPARK
        sp_a = round(spec.success_spark_bonus * rng.uniform(0.9, 1.2), 2)
        sp_b = round(spec.success_spark_bonus * rng.uniform(0.9, 1.2), 2)
        comf = spec.success_comfort_bonus
        awk = 0.0
    elif roll >= spec.difficulty - 6:
        tone = HappeningOutcomeTone.SHARED_LAUGH
        sp_a = round(spec.success_spark_bonus * 0.60, 2)
        sp_b = round(spec.success_spark_bonus * 0.60, 2)
        comf = round(spec.success_comfort_bonus * 0.85, 2)
        awk = 1.0
    else:
        tone = HappeningOutcomeTone.AWKWARD_FUMBLE
        sp_a = 1.0
        sp_b = 0.5
        comf = 1.5
        awk = spec.fumble_awkward_delta

    return ResolvedHappening(
        slot_index=int(slot_index),
        happening_id=spec.happening_id,
        venue_id=venue_id,
        person_a=person_a_id,
        person_b=person_b_id,
        outcome_tone=tone,
        spark_delta_a=sp_a,
        spark_delta_b=sp_b,
        comfort_delta=comf,
        awkward_delta=awk,
        summary=spec.narrative_blurb,
    )


class BulletinCategory(str, Enum):
    SPARE_TICKET = "spare_ticket"
    STUDY_OR_SKETCH_BUDDY = "study_or_sketch_buddy"
    TRIVIA_PARTNER = "trivia_partner"
    CLIMBING_BELAY = "climbing_belay"


@dataclass
class BulletinPost:
    post_id: str
    author_id: str
    category: BulletinCategory
    venue_id: str
    interest_tag: InterestTag
    created_slot: int
    expires_slot: int
    claimed_by_id: Optional[str] = None

    def is_open(self, current_slot: int) -> bool:
        return self.claimed_by_id is None and current_slot < self.expires_slot


class CommunityBulletinBoard:
    """Public corkboard at Driftwood Roastery & Market Square for hobby/activity partner flyers."""

    MAX_OPEN_POSTS = 24

    def __init__(self) -> None:
        self.posts: List[BulletinPost] = []
        self._seq: int = 1

    def post_flyer(
        self,
        author_id: str,
        category: BulletinCategory,
        venue_id: str,
        interest_tag: InterestTag,
        current_slot: int,
        ttl_slots: int = 16,
    ) -> Optional[BulletinPost]:
        self.prune_expired(current_slot)
        if any(p.author_id == author_id and p.is_open(current_slot) for p in self.posts):
            return None
        if len(self.open_posts(current_slot)) >= self.MAX_OPEN_POSTS:
            return None

        pid = f"flyer_{self._seq:04d}"
        self._seq += 1
        post = BulletinPost(
            post_id=pid,
            author_id=author_id,
            category=category,
            venue_id=venue_id,
            interest_tag=interest_tag,
            created_slot=int(current_slot),
            expires_slot=int(current_slot + max(4, ttl_slots)),
        )
        self.posts.append(post)
        return post

    def open_posts(self, current_slot: int) -> List[BulletinPost]:
        return [p for p in self.posts if p.is_open(current_slot)]

    def claim_matching_flyer(
        self,
        reader_id: str,
        reader_interests: Set[InterestTag],
        current_slot: int,
    ) -> Optional[BulletinPost]:
        candidates = [
            p
            for p in self.posts
            if p.is_open(current_slot)
            and p.author_id != reader_id
            and p.interest_tag in reader_interests
        ]
        if not candidates:
            return None
        chosen = candidates[0]
        chosen.claimed_by_id = reader_id
        return chosen

    def prune_expired(self, current_slot: int) -> int:
        before = len(self.posts)
        self.posts = [p for p in self.posts if p.claimed_by_id is not None or current_slot < p.expires_slot]
        if len(self.posts) > 120:
            self.posts = self.posts[-120:]
        return before - len(self.posts)
