"""Home apartments, interior decor, roommate dynamics, tidy upkeep, and cozy home-cooked evenings."""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, Iterable, List, Mapping, Optional, Sequence, Set, Tuple

from sunharbor.careers import CashLedger
from sunharbor.traits import (
    DealbreakerIck,
    InterestTag,
    LoveLanguage,
    PersonalityVector,
    StatName,
)
from sunharbor.venues import DistrictId


class ApartmentStyle(str, Enum):
    HARBOR_BUNGALOW = "harbor_bungalow"
    ARTIST_GARRET = "artist_garret"
    SUNLIT_BROWNSTONE = "sunlit_brownstone"
    GARDEN_COTTAGE = "garden_cottage"
    MARKET_LOFT = "market_loft"


class HomeEveningKind(str, Enum):
    COOK_DINNER_TOGETHER = "cook_dinner_together"
    VINYL_AND_TEA = "vinyl_and_tea"
    TWO_PLAYER_BOARDGAME = "two_player_boardgame"
    BALCONY_STARGAZING = "balcony_stargazing"
    BAKING_EXPERIMENT = "baking_experiment"


@dataclass(frozen=True)
class ApartmentTemplate:
    style: ApartmentStyle
    name: str
    district: DistrictId
    max_decor_slots: int
    base_coziness: int
    base_acoustics: int
    has_balcony_or_garden: bool
    supports_roommate: bool


APARTMENT_TEMPLATES: Dict[ApartmentStyle, ApartmentTemplate] = {
    t.style: t
    for t in (
        ApartmentTemplate(
            ApartmentStyle.HARBOR_BUNGALOW,
            "Cedar-Shingle Harbor Bungalow",
            DistrictId.HARBORFRONT,
            max_decor_slots=6,
            base_coziness=62,
            base_acoustics=55,
            has_balcony_or_garden=True,
            supports_roommate=False,
        ),
        ApartmentTemplate(
            ApartmentStyle.ARTIST_GARRET,
            "Skylit Old Town Studio Garret",
            DistrictId.OLD_TOWN_ARTS,
            max_decor_slots=7,
            base_coziness=58,
            base_acoustics=64,
            has_balcony_or_garden=False,
            supports_roommate=True,
        ),
        ApartmentTemplate(
            ApartmentStyle.SUNLIT_BROWNSTONE,
            "Maple Commons Shared Brownstone",
            DistrictId.MAPLE_COMMONS,
            max_decor_slots=8,
            base_coziness=65,
            base_acoustics=52,
            has_balcony_or_garden=True,
            supports_roommate=True,
        ),
        ApartmentTemplate(
            ApartmentStyle.GARDEN_COTTAGE,
            "Wisteria Hilltop Cottage",
            DistrictId.BOTANICAL_HILL,
            max_decor_slots=6,
            base_coziness=70,
            base_acoustics=60,
            has_balcony_or_garden=True,
            supports_roommate=False,
        ),
        ApartmentTemplate(
            ApartmentStyle.MARKET_LOFT,
            "Brick-Timber Market Square Loft",
            DistrictId.MARKET_SQUARE,
            max_decor_slots=7,
            base_coziness=56,
            base_acoustics=68,
            has_balcony_or_garden=False,
            supports_roommate=True,
        ),
    )
}

DISTRICT_DEFAULT_APARTMENT: Dict[DistrictId, ApartmentStyle] = {
    DistrictId.HARBORFRONT: ApartmentStyle.HARBOR_BUNGALOW,
    DistrictId.OLD_TOWN_ARTS: ApartmentStyle.ARTIST_GARRET,
    DistrictId.MAPLE_COMMONS: ApartmentStyle.SUNLIT_BROWNSTONE,
    DistrictId.BOTANICAL_HILL: ApartmentStyle.GARDEN_COTTAGE,
    DistrictId.MARKET_SQUARE: ApartmentStyle.MARKET_LOFT,
}


class DecorCategory(str, Enum):
    LIGHTING = "lighting"
    KITCHEN = "kitchen"
    AUDIO_BOOKS = "audio_books"
    GREENERY = "greenery"
    CRAFT_CORNER = "craft_corner"
    SEATING = "seating"


@dataclass(frozen=True)
class DecorItemDef:
    decor_id: str
    name: str
    category: DecorCategory
    price: int
    coziness_bonus: int
    culinary_bonus: int
    ambience_bonus: int
    related_interests: Tuple[InterestTag, ...]
    unlocks_evening: Optional[HomeEveningKind] = None


DECOR_CATALOG: Dict[str, DecorItemDef] = {
    d.decor_id: d
    for d in (
        DecorItemDef(
            "warm_amber_lamps",
            "Brass Mid-Century Floor Lamps",
            DecorCategory.LIGHTING,
            48,
            coziness_bonus=9,
            culinary_bonus=0,
            ambience_bonus=8,
            related_interests=(InterestTag.ARCHITECTURE, InterestTag.THRIFT_VINTAGE),
        ),
        DecorItemDef(
            "balcony_string_lights",
            "Weatherproof Bistro String Lights",
            DecorCategory.LIGHTING,
            32,
            coziness_bonus=7,
            culinary_bonus=0,
            ambience_bonus=10,
            related_interests=(InterestTag.STARGAZING, InterestTag.POETRY),
            unlocks_evening=HomeEveningKind.BALCONY_STARGAZING,
        ),
        DecorItemDef(
            "cast_iron_dutch_oven",
            "Enameled Sea-Salt Dutch Oven",
            DecorCategory.KITCHEN,
            74,
            coziness_bonus=5,
            culinary_bonus=14,
            ambience_bonus=3,
            related_interests=(InterestTag.BAKING, InterestTag.STREET_FOOD),
            unlocks_evening=HomeEveningKind.COOK_DINNER_TOGETHER,
        ),
        DecorItemDef(
            "manual_espresso_bar",
            "Lever Espresso & Grinder Station",
            DecorCategory.KITCHEN,
            115,
            coziness_bonus=6,
            culinary_bonus=12,
            ambience_bonus=6,
            related_interests=(InterestTag.ESPRESSO_CRAFT, InterestTag.BAKING),
            unlocks_evening=HomeEveningKind.BAKING_EXPERIMENT,
        ),
        DecorItemDef(
            "walnut_turntable_hi_fi",
            "Walnut Belt-Drive Turntable & Speakers",
            DecorCategory.AUDIO_BOOKS,
            128,
            coziness_bonus=8,
            culinary_bonus=0,
            ambience_bonus=16,
            related_interests=(InterestTag.VINYL_RECORDS, InterestTag.LIVE_JAZZ),
            unlocks_evening=HomeEveningKind.VINYL_AND_TEA,
        ),
        DecorItemDef(
            "floor_to_ceiling_shelves",
            "Built-In Cedar Bookcases",
            DecorCategory.AUDIO_BOOKS,
            90,
            coziness_bonus=11,
            culinary_bonus=0,
            ambience_bonus=9,
            related_interests=(InterestTag.INDIE_FICTION, InterestTag.POETRY, InterestTag.ARCHITECTURE),
        ),
        DecorItemDef(
            "hanging_fern_terrarium",
            "Sunlit Hanging Fern & Herb Planters",
            DecorCategory.GREENERY,
            42,
            coziness_bonus=8,
            culinary_bonus=4,
            ambience_bonus=7,
            related_interests=(InterestTag.BOTANY, InterestTag.TIDEPOOL_ECOLOGY),
        ),
        DecorItemDef(
            "oak_game_coffee_table",
            "Inlaid Oak Boardgame Table",
            DecorCategory.SEATING,
            85,
            coziness_bonus=9,
            culinary_bonus=2,
            ambience_bonus=8,
            related_interests=(InterestTag.BOARD_GAMES, InterestTag.RETRO_GAMES),
            unlocks_evening=HomeEveningKind.TWO_PLAYER_BOARDGAME,
        ),
        DecorItemDef(
            "plush_linen_reading_sofa",
            "Deep Oatmeal Linen Loveseat",
            DecorCategory.SEATING,
            140,
            coziness_bonus=16,
            culinary_bonus=0,
            ambience_bonus=10,
            related_interests=(InterestTag.INDIE_FICTION, InterestTag.BAKING),
        ),
        DecorItemDef(
            "window_easel_and_kiln_shelf",
            "North-Light Drafting & Pottery Rack",
            DecorCategory.CRAFT_CORNER,
            78,
            coziness_bonus=6,
            culinary_bonus=0,
            ambience_bonus=9,
            related_interests=(InterestTag.WATERCOLOR_ART, InterestTag.CERAMICS, InterestTag.FILM_PHOTOGRAPHY),
        ),
        DecorItemDef(
            "brass_refractor_telescope",
            "Window-Mount Harbor Telescope",
            DecorCategory.CRAFT_CORNER,
            110,
            coziness_bonus=5,
            culinary_bonus=0,
            ambience_bonus=13,
            related_interests=(InterestTag.STARGAZING, InterestTag.SAILING),
            unlocks_evening=HomeEveningKind.BALCONY_STARGAZING,
        ),
    )
}


@dataclass(frozen=True)
class HomeEveningSpec:
    kind: HomeEveningKind
    title: str
    grocery_cost: int
    min_comfort_required: float
    favored_love_language: LoveLanguage
    favored_interests: Tuple[InterestTag, ...]
    intimacy_weight: float


HOME_EVENING_SPECS: Dict[HomeEveningKind, HomeEveningSpec] = {
    s.kind: s
    for s in (
        HomeEveningSpec(
            HomeEveningKind.COOK_DINNER_TOGETHER,
            "Handmade Pasta & Herb Focaccia Night",
            grocery_cost=24,
            min_comfort_required=42.0,
            favored_love_language=LoveLanguage.ACTS_OF_SERVICE,
            favored_interests=(InterestTag.BAKING, InterestTag.STREET_FOOD, InterestTag.BOTANY),
            intimacy_weight=1.25,
        ),
        HomeEveningSpec(
            HomeEveningKind.VINYL_AND_TEA,
            "Rainy-Night Vinyl Listening & Chamomile",
            grocery_cost=10,
            min_comfort_required=38.0,
            favored_love_language=LoveLanguage.QUALITY_TIME,
            favored_interests=(InterestTag.VINYL_RECORDS, InterestTag.LIVE_JAZZ, InterestTag.POETRY),
            intimacy_weight=1.20,
        ),
        HomeEveningSpec(
            HomeEveningKind.TWO_PLAYER_BOARDGAME,
            "Cozy Co-Op Boardgame & Cider Rematch",
            grocery_cost=14,
            min_comfort_required=34.0,
            favored_love_language=LoveLanguage.SHARED_ADVENTURE,
            favored_interests=(InterestTag.BOARD_GAMES, InterestTag.RETRO_GAMES),
            intimacy_weight=1.10,
        ),
        HomeEveningSpec(
            HomeEveningKind.BALCONY_STARGAZING,
            "Blanket & Constellation Watch on the Deck",
            grocery_cost=8,
            min_comfort_required=45.0,
            favored_love_language=LoveLanguage.WORDS_OF_AFFIRMATION,
            favored_interests=(InterestTag.STARGAZING, InterestTag.SAILING, InterestTag.POETRY),
            intimacy_weight=1.32,
        ),
        HomeEveningSpec(
            HomeEveningKind.BAKING_EXPERIMENT,
            "Late-Night Cinnamon Roll & Espresso Test",
            grocery_cost=16,
            min_comfort_required=36.0,
            favored_love_language=LoveLanguage.THOUGHTFUL_GIFTS,
            favored_interests=(InterestTag.BAKING, InterestTag.ESPRESSO_CRAFT),
            intimacy_weight=1.18,
        ),
    )
}


@dataclass(frozen=True)
class HomeEveningOutcome:
    slot_index: int
    host_id: str
    guest_id: str
    evening_kind: HomeEveningKind
    host_rating: float
    guest_rating: float
    grocery_spent: int
    clutter_penalty_triggered: bool
    roommate_interrupted: bool
    bonded_topics: Tuple[str, ...]


class ApartmentUnit:
    """Represents one resident's living space, cleanliness, decor items, and roommate pairing."""

    def __init__(
        self,
        unit_id: str,
        template: ApartmentTemplate,
        primary_resident_id: str,
        roommate_id: Optional[str] = None,
    ) -> None:
        self.unit_id = unit_id
        self.template = template
        self.primary_resident_id = primary_resident_id
        self.roommate_id = roommate_id
        self.installed_decor: List[str] = []
        self.tidiness: float = 78.0       # 0 (cluttered disaster) .. 100 (spotless)
        self.pantry_stocked: int = 2      # Pre-stocked home meal kits
        self.hosted_evenings_count: int = 0

    def can_install_decor(self, decor_id: str) -> bool:
        if decor_id not in DECOR_CATALOG or decor_id in self.installed_decor:
            return False
        return len(self.installed_decor) < self.template.max_decor_slots

    def install_decor(self, decor_id: str) -> bool:
        if not self.can_install_decor(decor_id):
            return False
        self.installed_decor.append(decor_id)
        return True

    def coziness_score(self) -> float:
        bonus = sum(DECOR_CATALOG[did].coziness_bonus for did in self.installed_decor)
        tidy_mod = (self.tidiness - 55.0) * 0.25
        return round(max(10.0, min(100.0, self.template.base_coziness + bonus + tidy_mod)), 2)

    def culinary_score(self) -> int:
        return 25 + sum(DECOR_CATALOG[did].culinary_bonus for did in self.installed_decor)

    def ambience_score(self) -> int:
        return self.template.base_acoustics + sum(DECOR_CATALOG[did].ambience_bonus for did in self.installed_decor)

    def unlocked_evening_kinds(self) -> List[HomeEveningKind]:
        unlocked: Set[HomeEveningKind] = {HomeEveningKind.COOK_DINNER_TOGETHER}
        if self.template.has_balcony_or_garden:
            unlocked.add(HomeEveningKind.BALCONY_STARGAZING)
        for did in self.installed_decor:
            ev = DECOR_CATALOG[did].unlocks_evening
            if ev is not None:
                unlocked.add(ev)
        return sorted(unlocked, key=lambda k: k.value)

    def step_daily_clutter(self, owner_punctuality: float, roommate_punctuality: Optional[float] = None) -> float:
        """Accumulate natural weekday clutter; tidy residents keep it cleaner automatically."""
        habit = owner_punctuality if roommate_punctuality is None else (owner_punctuality + roommate_punctuality) * 0.5
        drift = -5.5 + habit * 4.2
        self.tidiness = round(max(12.0, min(100.0, self.tidiness + drift)), 2)
        return self.tidiness

    def tidy_up_session(self, effort_points: float = 24.0) -> float:
        self.tidiness = round(min(100.0, self.tidiness + max(5.0, float(effort_points))), 2)
        return self.tidiness

    def matched_decor_interests(self) -> Set[InterestTag]:
        tags: Set[InterestTag] = set()
        for did in self.installed_decor:
            tags.update(DECOR_CATALOG[did].related_interests)
        return tags


class ApartmentRegistry:
    """Manages home apartments, roommate assignments, decor upgrades, and cozy home evenings."""

    def __init__(self) -> None:
        self.units_by_id: Dict[str, ApartmentUnit] = {}
        self.person_to_unit: Dict[str, str] = {}

    def assign_home_for_resident(
        self,
        person_id: str,
        district: DistrictId,
        traits: PersonalityVector,
        interests: Set[InterestTag],
        rng: random.Random,
    ) -> ApartmentUnit:
        # Pair ~28% of sociable budget-minded residents with a district roommate
        if traits.thrift >= 0.52 and traits.extroversion >= 0.45:
            for unit in self.units_by_id.values():
                if (
                    unit.template.district == district
                    and unit.template.supports_roommate
                    and unit.roommate_id is None
                    and rng.random() < 0.35
                ):
                    unit.roommate_id = person_id
                    self.person_to_unit[person_id] = unit.unit_id
                    return unit

        style = DISTRICT_DEFAULT_APARTMENT[district]
        tmpl = APARTMENT_TEMPLATES[style]
        uid = f"apt_{len(self.units_by_id):03d}"
        unit = ApartmentUnit(unit_id=uid, template=tmpl, primary_resident_id=person_id)
        unit.tidiness = round(48.0 + traits.punctuality * 44.0, 2)

        # Seed 2 starter decor items aligned with resident's interests
        decor_pool = sorted(
            DECOR_CATALOG.values(),
            key=lambda d: (len(set(d.related_interests) & interests), -d.price),
            reverse=True,
        )
        for d in decor_pool[:2]:
            unit.install_decor(d.decor_id)

        self.units_by_id[uid] = unit
        self.person_to_unit[person_id] = uid
        return unit

    def unit_for(self, person_id: str) -> Optional[ApartmentUnit]:
        uid = self.person_to_unit.get(person_id)
        return self.units_by_id.get(uid) if uid else None

    def roommate_of(self, person_id: str) -> Optional[str]:
        unit = self.unit_for(person_id)
        if unit is None or unit.roommate_id is None:
            return None
        if unit.primary_resident_id == person_id:
            return unit.roommate_id
        if unit.roommate_id == person_id:
            return unit.primary_resident_id
        return None

    def purchase_best_decor(
        self,
        person_id: str,
        wallet_cash: int,
        interests: Set[InterestTag],
        ledger: CashLedger,
    ) -> Tuple[int, Optional[str]]:
        """Buy one unowned decor upgrade if affordable, preserving exact CashLedger balance."""
        unit = self.unit_for(person_id)
        if unit is None or len(unit.installed_decor) >= unit.template.max_decor_slots:
            return wallet_cash, None

        affordable = [
            d
            for d in DECOR_CATALOG.values()
            if unit.can_install_decor(d.decor_id) and d.price <= wallet_cash - 60
        ]
        if not affordable:
            return wallet_cash, None

        picked = max(
            affordable,
            key=lambda d: len(set(d.related_interests) & interests) * 6 + d.coziness_bonus + d.ambience_bonus,
        )
        unit.install_decor(picked.decor_id)
        ledger.record_outflow("garment_purchases", picked.price)
        return wallet_cash - picked.price, picked.decor_id

    def resolve_home_evening(
        self,
        slot_index: int,
        host_id: str,
        host_cash: int,
        host_interests: Set[InterestTag],
        host_charm: int,
        guest_id: str,
        guest_interests: Set[InterestTag],
        guest_icks: Set[DealbreakerIck],
        guest_love_language: LoveLanguage,
        ledger: CashLedger,
        rng: random.Random,
    ) -> Tuple[Optional[HomeEveningOutcome], int]:
        """Host an intimate home-cooked / vinyl / boardgame evening at `host_id`'s apartment."""
        unit = self.unit_for(host_id)
        if unit is None:
            return None, host_cash

        choices = unit.unlocked_evening_kinds()
        chosen_kind = max(
            choices,
            key=lambda k: len(set(HOME_EVENING_SPECS[k].favored_interests) & (host_interests | guest_interests)),
        )
        spec = HOME_EVENING_SPECS[chosen_kind]
        cost = min(host_cash, spec.grocery_cost)
        new_cash = host_cash - cost
        if cost > 0:
            ledger.record_outflow("date_tabs", cost)

        clutter_ick = unit.tidiness < 42.0 and DealbreakerIck.UNDERDRESSED_SLOPPY in guest_icks
        roommate_awkward = unit.roommate_id is not None and unit.roommate_id != guest_id and rng.random() < 0.22

        decor_overlap = guest_interests & unit.matched_decor_interests()
        shared_activity_tags = (host_interests & guest_interests) & set(spec.favored_interests)
        ll_bonus = 1.4 if guest_love_language == spec.favored_love_language else 0.0

        cozy_factor = (unit.coziness_score() - 50.0) * 0.045
        culinary_factor = unit.culinary_score() * 0.025 if chosen_kind in {HomeEveningKind.COOK_DINNER_TOGETHER, HomeEveningKind.BAKING_EXPERIMENT} else 0.4

        raw_guest = (
            6.2
            + host_charm * 0.02
            + cozy_factor
            + culinary_factor
            + len(decor_overlap) * 0.55
            + len(shared_activity_tags) * 0.65
            + ll_bonus
            - (2.6 if clutter_ick else 0.0)
            - (0.9 if roommate_awkward else 0.0)
            + rng.uniform(-0.8, 0.8)
        )
        raw_host = (
            6.4
            + cozy_factor * 0.8
            + len(shared_activity_tags) * 0.65
            - (1.1 if roommate_awkward else 0.0)
            + rng.uniform(-0.8, 0.8)
        )

        unit.hosted_evenings_count += 1
        unit.tidiness = max(15.0, round(unit.tidiness - 6.0, 2))
        outcome = HomeEveningOutcome(
            slot_index=slot_index,
            host_id=host_id,
            guest_id=guest_id,
            evening_kind=chosen_kind,
            host_rating=round(max(1.0, min(10.0, raw_host)), 2),
            guest_rating=round(max(1.0, min(10.0, raw_guest)), 2),
            grocery_spent=cost,
            clutter_penalty_triggered=clutter_ick,
            roommate_interrupted=roommate_awkward,
            bonded_topics=tuple(sorted(t.value for t in (decor_overlap | shared_activity_tags))),
        )
        return outcome, new_cash
