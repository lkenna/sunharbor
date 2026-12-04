"""Wardrobe garments, outfit weather/venue styling, outfit repetition memory, and thoughtful gifts."""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, Iterable, List, Mapping, Optional, Sequence, Set, Tuple

from sunharbor.calendar import Season, TimeSlot, WeatherKind, required_warmth_for_weather
from sunharbor.traits import InterestTag, LoveLanguage


class OutfitSlot(str, Enum):
    TOP = "top"
    BOTTOM = "bottom"
    OUTERWEAR = "outerwear"
    SHOES = "shoes"
    ACCESSORY = "accessory"


CORE_OUTFIT_SLOTS: Tuple[OutfitSlot, ...] = (
    OutfitSlot.TOP,
    OutfitSlot.BOTTOM,
    OutfitSlot.SHOES,
)


class StyleAesthetic(str, Enum):
    COZY_KNIT = "cozy_knit"
    SMART_CASUAL = "smart_casual"
    ARTSY_VINTAGE = "artsy_vintage"
    ATHLEISURE = "athleisure"
    EVENING_CHIC = "evening_chic"
    COASTAL_BREEZY = "coastal_breezy"


ALL_AESTHETICS: Tuple[StyleAesthetic, ...] = tuple(StyleAesthetic)


@dataclass(frozen=True)
class GarmentDef:
    garment_id: str
    name: str
    slot: OutfitSlot
    aesthetic: StyleAesthetic
    price: int
    formality: int       # 1 (casual/gym) .. 4 (upscale evening)
    warmth: int          # 0 .. 3
    rain_ready: bool = False
    charm_bonus: int = 2
    style_bonus: int = 3


GARMENT_CATALOG: Dict[str, GarmentDef] = {
    g.garment_id: g
    for g in (
        # Tops
        GarmentDef("linen_camp_shirt", "Sea-Glass Linen Shirt", OutfitSlot.TOP, StyleAesthetic.COASTAL_BREEZY, 38, 2, 0, charm_bonus=3, style_bonus=4),
        GarmentDef("cable_knit_sweater", "Oatmeal Cable-Knit Sweater", OutfitSlot.TOP, StyleAesthetic.COZY_KNIT, 52, 2, 2, charm_bonus=4, style_bonus=4),
        GarmentDef("crisp_oxford", "Tailored Oxford Button-Down", OutfitSlot.TOP, StyleAesthetic.SMART_CASUAL, 58, 3, 1, charm_bonus=4, style_bonus=5),
        GarmentDef("vintage_band_tee", "Faded Jazz Festival Tee", OutfitSlot.TOP, StyleAesthetic.ARTSY_VINTAGE, 28, 1, 0, charm_bonus=3, style_bonus=3),
        GarmentDef("merino_mockneck", "Charcoal Merino Mockneck", OutfitSlot.TOP, StyleAesthetic.EVENING_CHIC, 76, 4, 2, charm_bonus=6, style_bonus=7),
        GarmentDef("breathable_climb_tank", "Chalkline Athletic Pullover", OutfitSlot.TOP, StyleAesthetic.ATHLEISURE, 34, 1, 1, charm_bonus=2, style_bonus=2),
        GarmentDef("silk_camisole_blouse", "Midnight Silk Blouse", OutfitSlot.TOP, StyleAesthetic.EVENING_CHIC, 88, 4, 1, charm_bonus=7, style_bonus=8),
        GarmentDef("paint_speckled_henley", "Indigo Studio Henley", OutfitSlot.TOP, StyleAesthetic.ARTSY_VINTAGE, 36, 2, 1, charm_bonus=3, style_bonus=4),
        # Bottoms
        GarmentDef("tailored_chinos", "Harbor Navy Chinos", OutfitSlot.BOTTOM, StyleAesthetic.SMART_CASUAL, 54, 3, 1, charm_bonus=3, style_bonus=4),
        GarmentDef("wide_leg_corduroys", "Rust Corduroy Trousers", OutfitSlot.BOTTOM, StyleAesthetic.ARTSY_VINTAGE, 56, 2, 2, charm_bonus=4, style_bonus=5),
        GarmentDef("pleated_evening_slacks", "Pleated Charcoal Slacks", OutfitSlot.BOTTOM, StyleAesthetic.EVENING_CHIC, 82, 4, 1, charm_bonus=5, style_bonus=7),
        GarmentDef("relaxed_denim", "Sunwashed Straight Denim", OutfitSlot.BOTTOM, StyleAesthetic.COZY_KNIT, 48, 2, 1, charm_bonus=3, style_bonus=3),
        GarmentDef("breezy_midi_skirt", "Terracotta Linen Midi Skirt", OutfitSlot.BOTTOM, StyleAesthetic.COASTAL_BREEZY, 50, 2, 0, charm_bonus=4, style_bonus=5),
        GarmentDef("stretch_boulder_pants", "Ripstop Climbing Pants", OutfitSlot.BOTTOM, StyleAesthetic.ATHLEISURE, 46, 1, 1, charm_bonus=2, style_bonus=2),
        # Outerwear
        GarmentDef("waxed_harbor_raincoat", "Waxed Canvas Rain Slicker", OutfitSlot.OUTERWEAR, StyleAesthetic.COASTAL_BREEZY, 92, 2, 2, rain_ready=True, charm_bonus=3, style_bonus=5),
        GarmentDef("wool_peacoat", "Double-Breasted Mariner Peacoat", OutfitSlot.OUTERWEAR, StyleAesthetic.EVENING_CHIC, 135, 4, 3, rain_ready=True, charm_bonus=6, style_bonus=8),
        GarmentDef("oversized_cardigan", "Chunky Waffle Cardigan", OutfitSlot.OUTERWEAR, StyleAesthetic.COZY_KNIT, 64, 2, 2, charm_bonus=4, style_bonus=4),
        GarmentDef("corduroy_chore_coat", "Olive Chore Jacket", OutfitSlot.OUTERWEAR, StyleAesthetic.ARTSY_VINTAGE, 78, 2, 2, charm_bonus=4, style_bonus=6),
        GarmentDef("structured_blazer", "Herringbone Unlined Blazer", OutfitSlot.OUTERWEAR, StyleAesthetic.SMART_CASUAL, 110, 3, 2, charm_bonus=5, style_bonus=7),
        GarmentDef("windbreaker_shell", "Alpine Packable Shell", OutfitSlot.OUTERWEAR, StyleAesthetic.ATHLEISURE, 68, 1, 1, rain_ready=True, charm_bonus=2, style_bonus=3),
        # Shoes
        GarmentDef("leather_chelsea_boots", "Burnished Chelsea Boots", OutfitSlot.SHOES, StyleAesthetic.EVENING_CHIC, 115, 4, 1, rain_ready=True, charm_bonus=5, style_bonus=6),
        GarmentDef("canvas_low_tops", "Clean Cream Low-Tops", OutfitSlot.SHOES, StyleAesthetic.COASTAL_BREEZY, 52, 2, 0, charm_bonus=3, style_bonus=4),
        GarmentDef("suede_loafers", "penny Suede Loafers", OutfitSlot.SHOES, StyleAesthetic.SMART_CASUAL, 86, 3, 1, charm_bonus=4, style_bonus=5),
        GarmentDef("trail_runners", "GripSole Trail Sneakers", OutfitSlot.SHOES, StyleAesthetic.ATHLEISURE, 68, 1, 1, rain_ready=True, charm_bonus=2, style_bonus=2),
        GarmentDef("vintage_doc_oxfords", "Stitched Leather Derbies", OutfitSlot.SHOES, StyleAesthetic.ARTSY_VINTAGE, 84, 3, 1, rain_ready=True, charm_bonus=4, style_bonus=5),
        # Accessories
        GarmentDef("silver_sea_pendant", "Hammered Silver Wave Pendant", OutfitSlot.ACCESSORY, StyleAesthetic.COASTAL_BREEZY, 44, 2, 0, charm_bonus=3, style_bonus=4),
        GarmentDef("cashmere_scarf", " Heather Cashmere Scarf", OutfitSlot.ACCESSORY, StyleAesthetic.COZY_KNIT, 58, 3, 2, charm_bonus=4, style_bonus=5),
        GarmentDef("vintage_brass_watch", "Mechanical Brass Field Watch", OutfitSlot.ACCESSORY, StyleAesthetic.SMART_CASUAL, 95, 3, 0, charm_bonus=4, style_bonus=6),
        GarmentDef("canvas_sketch_tote", "Embroidered Bookshop Tote", OutfitSlot.ACCESSORY, StyleAesthetic.ARTSY_VINTAGE, 26, 1, 0, charm_bonus=3, style_bonus=3),
        GarmentDef("compact_umbrella_pin", "Tortoiseshell Hairpin & Umbrella", OutfitSlot.ACCESSORY, StyleAesthetic.EVENING_CHIC, 42, 3, 0, rain_ready=True, charm_bonus=4, style_bonus=5),
    )
}


@dataclass(frozen=True)
class GiftDef:
    gift_id: str
    name: str
    price: int
    matched_interests: Tuple[InterestTag, ...]
    matched_love_language: LoveLanguage
    base_delight: float
    is_cliche_generic: bool = False


GIFT_CATALOG: Dict[str, GiftDef] = {
    gf.gift_id: gf
    for gf in (
        GiftDef(
            "single_origin_beans",
            "Small-Batch Ethiopian Roast Beans",
            22,
            (InterestTag.ESPRESSO_CRAFT, InterestTag.BAKING),
            LoveLanguage.THOUGHTFUL_GIFTS,
            11.0,
        ),
        GiftDef(
            "annotated_poetry_chapbook",
            "Signed Coastal Poetry Chapbook",
            24,
            (InterestTag.POETRY, InterestTag.INDIE_FICTION),
            LoveLanguage.WORDS_OF_AFFIRMATION,
            12.5,
        ),
        GiftDef(
            "pressed_tidepool_botanical",
            "Framed Pressed Sea-Lavender Print",
            32,
            (InterestTag.BOTANY, InterestTag.TIDEPOOL_ECOLOGY, InterestTag.WATERCOLOR_ART),
            LoveLanguage.THOUGHTFUL_GIFTS,
            13.0,
        ),
        GiftDef(
            "first_pressing_jazz_lp",
            "1964 Harbor Quartet Vinyl LP",
            38,
            (InterestTag.LIVE_JAZZ, InterestTag.VINYL_RECORDS),
            LoveLanguage.THOUGHTFUL_GIFTS,
            14.0,
        ),
        GiftDef(
            "hand_thrown_mug",
            "Seafoam Glazed Stoneware Mug",
            28,
            (InterestTag.CERAMICS, InterestTag.ESPRESSO_CRAFT),
            LoveLanguage.ACTS_OF_SERVICE,
            12.0,
        ),
        GiftDef(
            "watercolor_travel_tin",
            "Pocket Brass Watercolor Palette",
            36,
            (InterestTag.WATERCOLOR_ART, InterestTag.ARCHITECTURE),
            LoveLanguage.THOUGHTFUL_GIFTS,
            13.5,
        ),
        GiftDef(
            "chalk_bag_and_tape",
            "Corduroy Climbing Chalk Bag",
            26,
            (InterestTag.BOULDERING, InterestTag.TRAIL_RUNNING),
            LoveLanguage.SHARED_ADVENTURE,
            11.5,
        ),
        GiftDef(
            "film_roll_3pack",
            "35mm Warm-Tone Film 3-Pack",
            30,
            (InterestTag.FILM_PHOTOGRAPHY, InterestTag.THRIFT_VINTAGE),
            LoveLanguage.SHARED_ADVENTURE,
            12.5,
        ),
        GiftDef(
            "star_chart_planisphere",
            "Brass Night-Sky Planisphere",
            29,
            (InterestTag.STARGAZING, InterestTag.SAILING),
            LoveLanguage.QUALITY_TIME,
            13.0,
        ),
        GiftDef(
            "two_person_boardgame",
            "Cozy Two-Player Tile Strategy Game",
            34,
            (InterestTag.BOARD_GAMES, InterestTag.RETRO_GAMES),
            LoveLanguage.QUALITY_TIME,
            12.5,
        ),
        GiftDef(
            "pastry_care_box",
            "Ribboned Cardamom Bun & Jam Box",
            20,
            (InterestTag.BAKING, InterestTag.STREET_FOOD),
            LoveLanguage.ACTS_OF_SERVICE,
            11.0,
        ),
        # Cliché low-effort gifts that picky crushes side-eye!
        GiftDef(
            "wilted_supermarket_roses",
            "Plastic-Wrapped Supermarket Bouquet",
            14,
            (),
            LoveLanguage.THOUGHTFUL_GIFTS,
            3.5,
            is_cliche_generic=True,
        ),
        GiftDef(
            "generic_pharmacy_chocolates",
            "Heart-Shaped Drugstore Assortment",
            12,
            (),
            LoveLanguage.THOUGHTFUL_GIFTS,
            3.0,
            is_cliche_generic=True,
        ),
    )
}


@dataclass(frozen=True)
class OutfitEnsemble:
    garment_ids: Tuple[str, ...]
    dominant_aesthetic: StyleAesthetic
    formality: int
    warmth: int
    rain_ready: bool
    charm_bonus: int
    style_bonus: int

    @property
    def signature_key(self) -> str:
        return "|".join(sorted(self.garment_ids))


def assemble_ensemble(garment_ids: Sequence[str]) -> OutfitEnsemble:
    defs = [GARMENT_CATALOG[gid] for gid in garment_ids if gid in GARMENT_CATALOG]
    if not defs:
        return OutfitEnsemble((), StyleAesthetic.COZY_KNIT, 2, 1, False, 0, 0)

    aesthetic_counts: Dict[StyleAesthetic, int] = {}
    for d in defs:
        aesthetic_counts[d.aesthetic] = aesthetic_counts.get(d.aesthetic, 0) + 1
    dom = max(aesthetic_counts.items(), key=lambda kv: kv[1])[0]

    core_defs = [d for d in defs if d.slot in CORE_OUTFIT_SLOTS]
    avg_formality = round(sum(d.formality for d in (core_defs or defs)) / float(len(core_defs or defs)))
    warmth = sum(d.warmth for d in defs)
    rain_ok = any(d.rain_ready for d in defs)
    charm_b = sum(d.charm_bonus for d in defs)
    style_b = sum(d.style_bonus for d in defs)
    return OutfitEnsemble(
        garment_ids=tuple(d.garment_id for d in defs),
        dominant_aesthetic=dom,
        formality=max(1, min(4, int(avg_formality))),
        warmth=warmth,
        rain_ready=rain_ok,
        charm_bonus=charm_b,
        style_bonus=style_b,
    )


def evaluate_outfit_for_date(
    ensemble: OutfitEnsemble,
    venue_dress_code: int,
    is_outdoor_venue: bool,
    season: Season,
    weather: WeatherKind,
    slot: TimeSlot,
    already_worn_count_with_date: int = 0,
) -> Tuple[float, List[str]]:
    """Score how well `ensemble` fits the venue dress code, weather, and freshness.

    Returns `(score_delta_in_-12..+10, notes)`.
    """
    notes: List[str] = []
    score = 0.0

    # 1. Dress-code fit
    gap = ensemble.formality - venue_dress_code
    if gap == 0:
        score += 4.5
        notes.append("spot_on_dress_code")
    elif gap == 1:
        score += 2.5
        notes.append("dressed_to_impress")
    elif gap <= -2:
        score -= 6.5
        notes.append("severely_underdressed")
    elif gap == -1:
        score -= 1.5
    elif gap >= 2:
        score -= 2.0
        notes.append("slightly_overdressed")

    # 2. Weather & warmth check
    needed_warmth = required_warmth_for_weather(season, weather, slot)
    if ensemble.warmth + 1 < needed_warmth:
        score -= 3.5 if is_outdoor_venue else 1.5
        notes.append("shivering_underdressed_for_cold")
    elif ensemble.warmth >= needed_warmth:
        score += 1.5

    if weather == WeatherKind.RAIN_SHOWER and is_outdoor_venue and not ensemble.rain_ready:
        score -= 5.0
        notes.append("soaked_in_rain")

    # 3. Outfit repetition check (wearing exact same fit >= 2 prior dates with same crush)
    if already_worn_count_with_date >= 2:
        score -= 2.5
        notes.append("repeated_same_outfit")
    elif already_worn_count_with_date == 0:
        score += 1.5

    score += min(3.0, ensemble.style_bonus * 0.14)
    return round(max(-12.0, min(10.0, score)), 2), notes


class WardrobeCloset:
    """Resident's owned clothing pieces, currently worn outfit, and purchased gifts."""

    def __init__(self, preferred_aesthetic: StyleAesthetic = StyleAesthetic.SMART_CASUAL) -> None:
        self.preferred_aesthetic = preferred_aesthetic
        self.owned_garments: Set[str] = set()
        self.gift_inventory: Dict[str, int] = {}
        self.current_ensemble: OutfitEnsemble = OutfitEnsemble(
            (), preferred_aesthetic, 2, 2, False, 0, 0
        )

    def add_garment(self, garment_id: str) -> bool:
        if garment_id not in GARMENT_CATALOG:
            return False
        self.owned_garments.add(garment_id)
        return True

    def add_gift(self, gift_id: str, qty: int = 1) -> bool:
        if gift_id not in GIFT_CATALOG or qty <= 0:
            return False
        self.gift_inventory[gift_id] = self.gift_inventory.get(gift_id, 0) + int(qty)
        return True

    def consume_gift(self, gift_id: str) -> bool:
        cur = self.gift_inventory.get(gift_id, 0)
        if cur <= 0:
            return False
        if cur == 1:
            del self.gift_inventory[gift_id]
        else:
            self.gift_inventory[gift_id] = cur - 1
        return True

    def populate_starter_closet(self, fashion_sense: float, rng: random.Random) -> None:
        for slot in (OutfitSlot.TOP, OutfitSlot.BOTTOM, OutfitSlot.SHOES, OutfitSlot.OUTERWEAR, OutfitSlot.ACCESSORY):
            slot_items = [g for g in GARMENT_CATALOG.values() if g.slot == slot]
            preferred = [g for g in slot_items if g.aesthetic == self.preferred_aesthetic]
            if preferred:
                self.owned_garments.add(rng.choice(preferred).garment_id)
            else:
                self.owned_garments.add(rng.choice(slot_items).garment_id)

            # Stylish residents own extra versatile pieces across tiers
            extra_count = 2 if fashion_sense >= 0.55 else 1
            for _ in range(extra_count):
                self.owned_garments.add(rng.choice(slot_items).garment_id)

        self.dress_for_conditions(
            target_formality=2,
            is_outdoor=False,
            season=Season.SPRING,
            weather=WeatherKind.SUNNY,
            slot=TimeSlot.MORNING,
        )

    def dress_for_conditions(
        self,
        target_formality: int,
        is_outdoor: bool,
        season: Season,
        weather: WeatherKind,
        slot: TimeSlot,
        recent_signatures_with_date: Sequence[str] = (),
    ) -> OutfitEnsemble:
        by_slot: Dict[OutfitSlot, List[GarmentDef]] = {}
        for gid in self.owned_garments:
            d = GARMENT_CATALOG[gid]
            by_slot.setdefault(d.slot, []).append(d)

        needed_warmth = required_warmth_for_weather(season, weather, slot)
        candidates: List[OutfitEnsemble] = []

        tops = by_slot.get(OutfitSlot.TOP, [])
        bottoms = by_slot.get(OutfitSlot.BOTTOM, [])
        shoes = by_slot.get(OutfitSlot.SHOES, [])
        outers: List[Optional[GarmentDef]] = [None] + list(by_slot.get(OutfitSlot.OUTERWEAR, []))
        accs: List[Optional[GarmentDef]] = [None] + list(by_slot.get(OutfitSlot.ACCESSORY, []))

        for top in tops[:4]:
            for bot in bottoms[:3]:
                for sh in shoes[:3]:
                    for out in outers[:3]:
                        ids = [top.garment_id, bot.garment_id, sh.garment_id]
                        if out is not None and (needed_warmth >= 3 or weather == WeatherKind.RAIN_SHOWER or target_formality >= 3):
                            ids.append(out.garment_id)
                        if accs and accs[-1] is not None:
                            ids.append(accs[-1].garment_id)
                        candidates.append(assemble_ensemble(ids))

        if not candidates:
            return self.current_ensemble

        recent_counts: Dict[str, int] = {}
        for sig in recent_signatures_with_date:
            recent_counts[sig] = recent_counts.get(sig, 0) + 1

        best = max(
            candidates,
            key=lambda ens: evaluate_outfit_for_date(
                ens,
                venue_dress_code=target_formality,
                is_outdoor_venue=is_outdoor,
                season=season,
                weather=weather,
                slot=slot,
                already_worn_count_with_date=recent_counts.get(ens.signature_key, 0),
            )[0]
            + (1.2 if ens.dominant_aesthetic == self.preferred_aesthetic else 0.0),
        )
        self.current_ensemble = best
        return best

    def choose_best_gift_for_known_tastes(
        self,
        known_interests: Set[InterestTag],
        known_love_language: Optional[LoveLanguage],
    ) -> Optional[str]:
        if not self.gift_inventory:
            return None
        available = [GIFT_CATALOG[gid] for gid, q in self.gift_inventory.items() if q > 0 and gid in GIFT_CATALOG]
        if not available:
            return None

        def score(gf: GiftDef) -> float:
            overlap = len(set(gf.matched_interests) & known_interests)
            ll_match = 4.0 if (known_love_language is not None and gf.matched_love_language == known_love_language) else 0.0
            cliche_pen = -6.0 if gf.is_cliche_generic else 0.0
            return gf.base_delight + overlap * 7.5 + ll_match + cliche_pen

        return max(available, key=score).gift_id
