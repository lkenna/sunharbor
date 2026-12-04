"""Venue menus, dietary preferences, remembered coffee/tea orders, and shared-dessert chemistry."""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Mapping, Optional, Sequence, Set, Tuple

from sunharbor.traits import LoveLanguage


class DietaryPreference(str, Enum):
    OMNIVORE = "omnivore"
    PESCATARIAN = "pescatarian"
    VEGETARIAN = "vegetarian"
    PLANT_BASED = "plant_based"
    GLUTEN_SENSITIVE = "gluten_sensitive"


ALL_DIETARY_PREFERENCES: Tuple[DietaryPreference, ...] = tuple(DietaryPreference)


class FlavorProfile(str, Enum):
    SPICED_WARM = "spiced_warm"
    CITRUS_BRIGHT = "citrus_bright"
    RICH_SAVORY = "rich_savory"
    BITTERSWEET_DARK = "bittersweet_dark"
    FLORAL_HERBAL = "floral_herbal"


ALL_FLAVOR_PROFILES: Tuple[FlavorProfile, ...] = tuple(FlavorProfile)


class CourseKind(str, Enum):
    MORNING_DRINK = "morning_drink"
    PASTRY_SNACK = "pastry_snack"
    SMALL_PLATE = "small_plate"
    MAIN_DISH = "main_dish"
    SHARED_DESSERT = "shared_dessert"
    EVENING_MOCKTAIL = "evening_mocktail"


@dataclass(frozen=True)
class MenuItemSpec:
    item_id: str
    name: str
    venue_id: str
    course: CourseKind
    price: int
    flavor: FlavorProfile
    compatible_diets: Tuple[DietaryPreference, ...]
    shareable: bool = False
    comfort_warmth: float = 3.0


MENU_CATALOG: Dict[str, MenuItemSpec] = {
    m.item_id: m
    for m in (
        # Driftwood Roastery
        MenuItemSpec(
            "oat_cardamom_cortado",
            "Oat Cardamom Sea-Salt Cortado",
            "driftwood_roastery",
            CourseKind.MORNING_DRINK,
            6,
            FlavorProfile.SPICED_WARM,
            ALL_DIETARY_PREFERENCES,
            comfort_warmth=4.5,
        ),
        MenuItemSpec(
            "honey_lavender_latte",
            "Iced Honey-Lavender Espresso",
            "driftwood_roastery",
            CourseKind.MORNING_DRINK,
            6,
            FlavorProfile.FLORAL_HERBAL,
            (DietaryPreference.OMNIVORE, DietaryPreference.PESCATARIAN, DietaryPreference.VEGETARIAN, DietaryPreference.GLUTEN_SENSITIVE),
            comfort_warmth=4.0,
        ),
        MenuItemSpec(
            "single_origin_pour_over",
            "Washed Yirgacheffe Pour-Over",
            "driftwood_roastery",
            CourseKind.MORNING_DRINK,
            7,
            FlavorProfile.CITRUS_BRIGHT,
            ALL_DIETARY_PREFERENCES,
            comfort_warmth=3.5,
        ),
        # Page & Press Bookshop
        MenuItemSpec(
            "bergamot_earl_grey_pot",
            "Pot of Bergamot Loose-Leaf Tea",
            "page_and_press",
            CourseKind.MORNING_DRINK,
            8,
            FlavorProfile.FLORAL_HERBAL,
            ALL_DIETARY_PREFERENCES,
            shareable=True,
            comfort_warmth=5.0,
        ),
        MenuItemSpec(
            "rosemary_shortbread_plate",
            "Lemon-Rosemary Shortbread Duo",
            "page_and_press",
            CourseKind.PASTRY_SNACK,
            7,
            FlavorProfile.CITRUS_BRIGHT,
            (DietaryPreference.OMNIVORE, DietaryPreference.PESCATARIAN, DietaryPreference.VEGETARIAN),
            shareable=True,
            comfort_warmth=4.0,
        ),
        # Hearthside Bakery
        MenuItemSpec(
            "almond_kouign_amann",
            "Caramelized Almond Kouign-Amann",
            "hearthside_bakery",
            CourseKind.PASTRY_SNACK,
            6,
            FlavorProfile.SPICED_WARM,
            (DietaryPreference.OMNIVORE, DietaryPreference.PESCATARIAN, DietaryPreference.VEGETARIAN),
            shareable=True,
            comfort_warmth=5.5,
        ),
        MenuItemSpec(
            "buckwheat_fig_galette",
            "Warm Buckwheat & Roasted Fig Galette",
            "hearthside_bakery",
            CourseKind.SHARED_DESSERT,
            11,
            FlavorProfile.SPICED_WARM,
            ALL_DIETARY_PREFERENCES,
            shareable=True,
            comfort_warmth=6.0,
        ),
        # Lantern Night Market
        MenuItemSpec(
            "crispy_scallion_pancakes",
            "Griddled Scallion & Sesame Pancakes",
            "lantern_night_market",
            CourseKind.SMALL_PLATE,
            10,
            FlavorProfile.RICH_SAVORY,
            (DietaryPreference.OMNIVORE, DietaryPreference.PESCATARIAN, DietaryPreference.VEGETARIAN, DietaryPreference.PLANT_BASED),
            shareable=True,
            comfort_warmth=5.0,
        ),
        MenuItemSpec(
            "charred_octopus_skewers",
            "Yuzu-Glazed Harbor Skewers",
            "lantern_night_market",
            CourseKind.MAIN_DISH,
            15,
            FlavorProfile.CITRUS_BRIGHT,
            (DietaryPreference.OMNIVORE, DietaryPreference.PESCATARIAN, DietaryPreference.GLUTEN_SENSITIVE),
            comfort_warmth=4.5,
        ),
        MenuItemSpec(
            "black_sesame_mochi_waffle",
            "Warm Black-Sesame Mochi Waffle",
            "lantern_night_market",
            CourseKind.SHARED_DESSERT,
            9,
            FlavorProfile.BITTERSWEET_DARK,
            ALL_DIETARY_PREFERENCES,
            shareable=True,
            comfort_warmth=5.5,
        ),
        # Vela Rooftop Bistro
        MenuItemSpec(
            "seared_bay_scallops",
            "Pan-Seared Bay Scallops & Fennel",
            "vela_rooftop_bistro",
            CourseKind.MAIN_DISH,
            34,
            FlavorProfile.CITRUS_BRIGHT,
            (DietaryPreference.OMNIVORE, DietaryPreference.PESCATARIAN, DietaryPreference.GLUTEN_SENSITIVE),
            comfort_warmth=6.0,
        ),
        MenuItemSpec(
            "wild_mushroom_risotto",
            "Chanterelle & Thyme Arborio Risotto",
            "vela_rooftop_bistro",
            CourseKind.MAIN_DISH,
            29,
            FlavorProfile.RICH_SAVORY,
            ALL_DIETARY_PREFERENCES,
            comfort_warmth=6.5,
        ),
        MenuItemSpec(
            "dark_chocolate_sea_torte",
            "70% Valrhona & Sea-Salt Olive Torte",
            "vela_rooftop_bistro",
            CourseKind.SHARED_DESSERT,
            16,
            FlavorProfile.BITTERSWEET_DARK,
            ALL_DIETARY_PREFERENCES,
            shareable=True,
            comfort_warmth=7.5,
        ),
        # Blue Note Lounge & Sunset Pier & Arcade
        MenuItemSpec(
            "smoked_cherry_spritz",
            "Zero-Proof Smoked Tart-Cherry Spritz",
            "blue_note_lounge",
            CourseKind.EVENING_MOCKTAIL,
            12,
            FlavorProfile.BITTERSWEET_DARK,
            ALL_DIETARY_PREFERENCES,
            comfort_warmth=5.0,
        ),
        MenuItemSpec(
            "blood_orange_gelato_cup",
            "Two-Spoon Blood Orange & Pistachio Gelato",
            "sunset_pier",
            CourseKind.SHARED_DESSERT,
            8,
            FlavorProfile.CITRUS_BRIGHT,
            ALL_DIETARY_PREFERENCES,
            shareable=True,
            comfort_warmth=6.5,
        ),
        MenuItemSpec(
            "ginger_lime_craft_soda",
            "Crushed-Ice Ginger Lime Fizz",
            "pixel_cove_arcade",
            CourseKind.EVENING_MOCKTAIL,
            6,
            FlavorProfile.CITRUS_BRIGHT,
            ALL_DIETARY_PREFERENCES,
            comfort_warmth=3.5,
        ),
    )
}

MENUS_BY_VENUE: Dict[str, List[MenuItemSpec]] = {}
for _item in MENU_CATALOG.values():
    MENUS_BY_VENUE.setdefault(_item.venue_id, []).append(_item)


@dataclass
class PalateProfile:
    """One resident's dietary rule, favorite flavor profile, go-to coffee order, and remembered crush orders."""

    diet: DietaryPreference
    favorite_flavor: FlavorProfile
    signature_coffee_id: str
    remembered_orders_by_person: Dict[str, str] = field(default_factory=dict)

    @classmethod
    def sample(cls, rng: random.Random) -> PalateProfile:
        diet = rng.choices(
            ALL_DIETARY_PREFERENCES,
            weights=(0.46, 0.18, 0.16, 0.10, 0.10),
            k=1,
        )[0]
        flavor = rng.choice(ALL_FLAVOR_PROFILES)
        coffee_choices = ("oat_cardamom_cortado", "honey_lavender_latte", "single_origin_pour_over")
        compatible_coffees = [
            cid for cid in coffee_choices if diet in MENU_CATALOG[cid].compatible_diets
        ]
        coffee = rng.choice(compatible_coffees or ["oat_cardamom_cortado"])
        return cls(diet=diet, favorite_flavor=flavor, signature_coffee_id=coffee)

    def can_eat(self, item: MenuItemSpec) -> bool:
        return self.diet in item.compatible_diets

    def choose_order_at_venue(self, venue_id: str, rng: random.Random) -> Optional[MenuItemSpec]:
        options = [m for m in MENUS_BY_VENUE.get(venue_id, []) if self.can_eat(m)]
        if not options:
            return None
        scored = [
            (
                (3.0 if m.flavor == self.favorite_flavor else 0.0)
                + m.comfort_warmth * 0.4
                + rng.uniform(0.0, 1.2),
                m,
            )
            for m in options
        ]
        scored.sort(key=lambda pair: pair[0], reverse=True)
        return scored[0][1]

    def remember_partner_order(self, partner_id: str, item_id: str) -> None:
        if item_id in MENU_CATALOG:
            self.remembered_orders_by_person[partner_id] = item_id

    def knows_order_for(self, partner_id: str) -> bool:
        return partner_id in self.remembered_orders_by_person


@dataclass(frozen=True)
class TableOrderSummary:
    venue_id: str
    item_proposer: Optional[str]
    item_invitee: Optional[str]
    shared_dessert_id: Optional[str]
    remembered_favorite_surprise: bool
    dietary_mismatch_blunder: bool
    chemistry_bonus_proposer: float
    chemistry_bonus_invitee: float


def resolve_table_culinary_moment(
    venue_id: str,
    proposer_id: str,
    palate_proposer: PalateProfile,
    invitee_id: str,
    palate_invitee: PalateProfile,
    invitee_love_language: LoveLanguage,
    dates_together_before: int,
    rng: random.Random,
) -> TableOrderSummary:
    """Simulate ordering drinks/plates, remembering a crush's usual order, and splitting dessert."""
    venue_items = MENUS_BY_VENUE.get(venue_id, [])
    if not venue_items:
        return TableOrderSummary(venue_id, None, None, None, False, False, 0.0, 0.0)

    order_p = palate_proposer.choose_order_at_venue(venue_id, rng)
    order_i = palate_invitee.choose_order_at_venue(venue_id, rng)

    bonus_p = 0.25 if order_p is not None else 0.0
    bonus_i = 0.25 if order_i is not None else 0.0
    surprise_hit = False
    diet_blunder = False

    # If proposer already learned invitee's order from a past hangout/date, surprising them with it delights!
    remembered_id = palate_proposer.remembered_orders_by_person.get(invitee_id)
    if remembered_id is not None and dates_together_before >= 1 and rng.random() < 0.65:
        surprise_hit = True
        ll_scale = 1.45 if invitee_love_language == LoveLanguage.ACTS_OF_SERVICE else 1.0
        bonus_i += 0.95 * ll_scale
        bonus_p += 0.35
    elif dates_together_before == 0 and rng.random() < 0.08:
        # Occasional clumsy pre-ordering without asking dietary restriction first
        raw_pick = rng.choice(venue_items)
        if not palate_invitee.can_eat(raw_pick):
            diet_blunder = True
            bonus_i -= 1.15

    # Learn each other's order for next time
    if order_i is not None:
        palate_proposer.remember_partner_order(invitee_id, order_i.item_id)
    if order_p is not None:
        palate_invitee.remember_partner_order(proposer_id, order_p.item_id)

    # Check if both can share a dessert / teapot at the table
    shareables = [
        m
        for m in venue_items
        if m.shareable and palate_proposer.can_eat(m) and palate_invitee.can_eat(m)
    ]
    shared_id: Optional[str] = None
    if shareables and rng.random() < 0.58:
        chosen_share = max(
            shareables,
            key=lambda m: (
                (1.5 if m.flavor == palate_proposer.favorite_flavor else 0.0)
                + (1.5 if m.flavor == palate_invitee.favorite_flavor else 0.0)
                + m.comfort_warmth * 0.2
            ),
        )
        shared_id = chosen_share.item_id
        bonus_p += 0.45
        bonus_i += 0.45

    return TableOrderSummary(
        venue_id=venue_id,
        item_proposer=order_p.item_id if order_p else None,
        item_invitee=order_i.item_id if order_i else None,
        shared_dessert_id=shared_id,
        remembered_favorite_surprise=surprise_hit,
        dietary_mismatch_blunder=diet_blunder,
        chemistry_bonus_proposer=round(bonus_p, 2),
        chemistry_bonus_invitee=round(bonus_i, 2),
    )
