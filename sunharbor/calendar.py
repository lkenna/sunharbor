"""World calendar, time-of-day slots, seasonal coastal weather, and town festivals."""

from __future__ import annotations

import random
from dataclasses import dataclass
from enum import Enum
from typing import Dict, List, Optional, Tuple

from sunharbor.traits import ConversationVibe, InterestTag


class Season(str, Enum):
    SPRING = "spring"
    SUMMER = "summer"
    AUTUMN = "autumn"
    WINTER = "winter"


SEASONS_ORDER: Tuple[Season, ...] = (
    Season.SPRING,
    Season.SUMMER,
    Season.AUTUMN,
    Season.WINTER,
)

DAYS_PER_WEEK = 7
WEEKS_PER_SEASON = 4
DAYS_PER_SEASON = DAYS_PER_WEEK * WEEKS_PER_SEASON  # 28 days per season


class DayOfWeek(str, Enum):
    MONDAY = "monday"
    TUESDAY = "tuesday"
    WEDNESDAY = "wednesday"
    THURSDAY = "thursday"
    FRIDAY = "friday"
    SATURDAY = "saturday"
    SUNDAY = "sunday"


DAYS_ORDER: Tuple[DayOfWeek, ...] = (
    DayOfWeek.MONDAY,
    DayOfWeek.TUESDAY,
    DayOfWeek.WEDNESDAY,
    DayOfWeek.THURSDAY,
    DayOfWeek.FRIDAY,
    DayOfWeek.SATURDAY,
    DayOfWeek.SUNDAY,
)

WEEKEND_DAYS: frozenset[DayOfWeek] = frozenset({DayOfWeek.SATURDAY, DayOfWeek.SUNDAY})
PRIME_DATE_NIGHT_DAYS: frozenset[DayOfWeek] = frozenset(
    {DayOfWeek.FRIDAY, DayOfWeek.SATURDAY, DayOfWeek.SUNDAY}
)


class TimeSlot(str, Enum):
    MORNING = "morning"
    AFTERNOON = "afternoon"
    EVENING = "evening"
    LATE_NIGHT = "late_night"


SLOTS_ORDER: Tuple[TimeSlot, ...] = (
    TimeSlot.MORNING,
    TimeSlot.AFTERNOON,
    TimeSlot.EVENING,
    TimeSlot.LATE_NIGHT,
)

SLOTS_PER_DAY = len(SLOTS_ORDER)


class WeatherKind(str, Enum):
    SUNNY = "sunny"
    COASTAL_BREEZE = "coastal_breeze"
    OVERCAST = "overcast"
    RAIN_SHOWER = "rain_shower"
    STARRY_CLEAR = "starry_clear"
    HARBOR_FOG = "harbor_fog"
    CRISP_FROST = "crisp_frost"


OUTDOOR_UNFRIENDLY_WEATHER: frozenset[WeatherKind] = frozenset(
    {WeatherKind.RAIN_SHOWER, WeatherKind.CRISP_FROST}
)

COZY_ROMANTIC_WEATHER: frozenset[WeatherKind] = frozenset(
    {WeatherKind.STARRY_CLEAR, WeatherKind.COASTAL_BREEZE, WeatherKind.SUNNY}
)

SEASONAL_WEATHER_WEIGHTS: Dict[Season, Tuple[Tuple[WeatherKind, float], ...]] = {
    Season.SPRING: (
        (WeatherKind.SUNNY, 0.30),
        (WeatherKind.COASTAL_BREEZE, 0.26),
        (WeatherKind.OVERCAST, 0.16),
        (WeatherKind.RAIN_SHOWER, 0.16),
        (WeatherKind.STARRY_CLEAR, 0.08),
        (WeatherKind.HARBOR_FOG, 0.04),
    ),
    Season.SUMMER: (
        (WeatherKind.SUNNY, 0.44),
        (WeatherKind.COASTAL_BREEZE, 0.28),
        (WeatherKind.STARRY_CLEAR, 0.14),
        (WeatherKind.OVERCAST, 0.08),
        (WeatherKind.RAIN_SHOWER, 0.04),
        (WeatherKind.HARBOR_FOG, 0.02),
    ),
    Season.AUTUMN: (
        (WeatherKind.COASTAL_BREEZE, 0.26),
        (WeatherKind.OVERCAST, 0.24),
        (WeatherKind.SUNNY, 0.18),
        (WeatherKind.HARBOR_FOG, 0.14),
        (WeatherKind.RAIN_SHOWER, 0.12),
        (WeatherKind.STARRY_CLEAR, 0.06),
    ),
    Season.WINTER: (
        (WeatherKind.CRISP_FROST, 0.28),
        (WeatherKind.OVERCAST, 0.26),
        (WeatherKind.RAIN_SHOWER, 0.18),
        (WeatherKind.HARBOR_FOG, 0.12),
        (WeatherKind.SUNNY, 0.10),
        (WeatherKind.STARRY_CLEAR, 0.06),
    ),
}


@dataclass(frozen=True)
class TownFestivalSpec:
    festival_id: str
    name: str
    season: Season
    day_of_season: int  # 1..28
    slot: TimeSlot
    host_venue_id: str
    featured_interests: Tuple[InterestTag, ...]
    featured_vibe: ConversationVibe
    romance_spark_bonus: float
    ticket_cost: int


FESTIVAL_CATALOG: Dict[str, TownFestivalSpec] = {
    f.festival_id: f
    for f in (
        TownFestivalSpec(
            festival_id="blossom_pier_stroll",
            name="Cherry Blossom Pier Stroll",
            season=Season.SPRING,
            day_of_season=6,
            slot=TimeSlot.AFTERNOON,
            host_venue_id="sunset_pier",
            featured_interests=(InterestTag.BOTANY, InterestTag.FILM_PHOTOGRAPHY),
            featured_vibe=ConversationVibe.COZY_SMALLTALK,
            romance_spark_bonus=4.5,
            ticket_cost=0,
        ),
        TownFestivalSpec(
            festival_id="indie_book_fair",
            name="Old Town Indie Book & Zine Fair",
            season=Season.SPRING,
            day_of_season=20,
            slot=TimeSlot.AFTERNOON,
            host_venue_id="page_and_press",
            featured_interests=(InterestTag.INDIE_FICTION, InterestTag.POETRY, InterestTag.WATERCOLOR_ART),
            featured_vibe=ConversationVibe.HOBBY_GEEKOUT,
            romance_spark_bonus=4.0,
            ticket_cost=8,
        ),
        TownFestivalSpec(
            festival_id="lantern_regatta",
            name="Midsummer Harbor Lantern Regatta",
            season=Season.SUMMER,
            day_of_season=13,
            slot=TimeSlot.EVENING,
            host_venue_id="sunset_pier",
            featured_interests=(InterestTag.SAILING, InterestTag.STARGAZING),
            featured_vibe=ConversationVibe.AMBITIOUS_DREAMS,
            romance_spark_bonus=6.5,
            ticket_cost=12,
        ),
        TownFestivalSpec(
            festival_id="harbor_jazz_weekender",
            name="Saltwater Jazz Weekender",
            season=Season.SUMMER,
            day_of_season=27,
            slot=TimeSlot.EVENING,
            host_venue_id="blue_note_lounge",
            featured_interests=(InterestTag.LIVE_JAZZ, InterestTag.VINYL_RECORDS),
            featured_vibe=ConversationVibe.PLAYFUL_BANTER,
            romance_spark_bonus=5.5,
            ticket_cost=22,
        ),
        TownFestivalSpec(
            festival_id="harvest_night_bazaar",
            name="Spiced Cider & Street-Food Night Bazaar",
            season=Season.AUTUMN,
            day_of_season=13,
            slot=TimeSlot.EVENING,
            host_venue_id="lantern_night_market",
            featured_interests=(InterestTag.STREET_FOOD, InterestTag.BAKING, InterestTag.CERAMICS),
            featured_vibe=ConversationVibe.PLAYFUL_BANTER,
            romance_spark_bonus=5.0,
            ticket_cost=10,
        ),
        TownFestivalSpec(
            festival_id="autumn_gallery_gala",
            name="Candlelight Gallery Retrospective",
            season=Season.AUTUMN,
            day_of_season=26,
            slot=TimeSlot.EVENING,
            host_venue_id="saltlight_gallery",
            featured_interests=(InterestTag.WATERCOLOR_ART, InterestTag.ARCHITECTURE, InterestTag.POETRY),
            featured_vibe=ConversationVibe.DEEP_QUESTIONS,
            romance_spark_bonus=5.5,
            ticket_cost=25,
        ),
        TownFestivalSpec(
            festival_id="winter_hearth_market",
            name="Hearthlight Cocoa & Craft Market",
            season=Season.WINTER,
            day_of_season=12,
            slot=TimeSlot.EVENING,
            host_venue_id="hearthside_bakery",
            featured_interests=(InterestTag.BAKING, InterestTag.ESPRESSO_CRAFT, InterestTag.THRIFT_VINTAGE),
            featured_vibe=ConversationVibe.COZY_SMALLTALK,
            romance_spark_bonus=5.0,
            ticket_cost=6,
        ),
        TownFestivalSpec(
            festival_id="solstice_stargaze",
            name="Winter Solstice Botanical Stargaze",
            season=Season.WINTER,
            day_of_season=26,
            slot=TimeSlot.LATE_NIGHT,
            host_venue_id="tidepool_park",
            featured_interests=(InterestTag.STARGAZING, InterestTag.POETRY),
            featured_vibe=ConversationVibe.DEEP_QUESTIONS,
            romance_spark_bonus=7.0,
            ticket_cost=0,
        ),
    )
}


def sample_weather_for_season(
    season: Season,
    slot: TimeSlot,
    rng: random.Random,
    previous: Optional[WeatherKind] = None,
) -> WeatherKind:
    """Sample weather with mild slot-to-slot persistence and nighttime starry bias."""
    if previous is not None and rng.random() < 0.52:
        if slot in {TimeSlot.EVENING, TimeSlot.LATE_NIGHT} and previous == WeatherKind.SUNNY:
            return WeatherKind.STARRY_CLEAR
        return previous

    table = SEASONAL_WEATHER_WEIGHTS[season]
    total_w = sum(w for _, w in table)
    pick_r = rng.uniform(0.0, total_w)
    acc = 0.0
    chosen = table[0][0]
    for wk, w in table:
        acc += w
        if pick_r <= acc:
            chosen = wk
            break

    if slot in {TimeSlot.EVENING, TimeSlot.LATE_NIGHT} and chosen == WeatherKind.SUNNY:
        return WeatherKind.STARRY_CLEAR
    return chosen


def required_warmth_for_weather(season: Season, weather: WeatherKind, slot: TimeSlot) -> int:
    base = {
        Season.SUMMER: 1,
        Season.SPRING: 2,
        Season.AUTUMN: 3,
        Season.WINTER: 5,
    }[season]
    if weather in {WeatherKind.CRISP_FROST, WeatherKind.RAIN_SHOWER, WeatherKind.HARBOR_FOG}:
        base += 1
    if slot == TimeSlot.LATE_NIGHT:
        base += 1
    return min(7, base)


class WorldClock:
    """Deterministic slot-based calendar tracking days, weeks, seasons, weather, and festivals."""

    def __init__(self, rng: random.Random, start_season: Season = Season.SPRING) -> None:
        self.slot_index: int = 0
        self._season_offset: int = SEASONS_ORDER.index(start_season) * DAYS_PER_SEASON
        self.weather: WeatherKind = sample_weather_for_season(start_season, TimeSlot.MORNING, rng)

    @property
    def total_days_elapsed(self) -> int:
        return self.slot_index // SLOTS_PER_DAY

    @property
    def current_slot(self) -> TimeSlot:
        return SLOTS_ORDER[self.slot_index % SLOTS_PER_DAY]

    @property
    def day_of_week(self) -> DayOfWeek:
        return DAYS_ORDER[self.total_days_elapsed % DAYS_PER_WEEK]

    @property
    def is_weekend(self) -> bool:
        return self.day_of_week in WEEKEND_DAYS

    @property
    def is_prime_date_night(self) -> bool:
        return (
            self.day_of_week in PRIME_DATE_NIGHT_DAYS
            and self.current_slot in {TimeSlot.EVENING, TimeSlot.LATE_NIGHT}
        )

    @property
    def week_number(self) -> int:
        return (self.total_days_elapsed // DAYS_PER_WEEK) + 1

    @property
    def season(self) -> Season:
        abs_day = self._season_offset + self.total_days_elapsed
        season_idx = (abs_day // DAYS_PER_SEASON) % len(SEASONS_ORDER)
        return SEASONS_ORDER[season_idx]

    @property
    def day_of_season(self) -> int:
        abs_day = self._season_offset + self.total_days_elapsed
        return (abs_day % DAYS_PER_SEASON) + 1

    def active_festival(self) -> Optional[TownFestivalSpec]:
        s = self.season
        d = self.day_of_season
        sl = self.current_slot
        for fest in FESTIVAL_CATALOG.values():
            if fest.season == s and fest.day_of_season == d and fest.slot == sl:
                return fest
        return None

    def upcoming_festivals(self, within_days: int = 7) -> List[TownFestivalSpec]:
        out: List[TownFestivalSpec] = []
        for offset in range(0, max(1, int(within_days)) + 1):
            abs_day = self._season_offset + self.total_days_elapsed + offset
            s = SEASONS_ORDER[(abs_day // DAYS_PER_SEASON) % len(SEASONS_ORDER)]
            d = (abs_day % DAYS_PER_SEASON) + 1
            for fest in FESTIVAL_CATALOG.values():
                if fest.season == s and fest.day_of_season == d:
                    out.append(fest)
        return out

    def advance_slot(self, rng: random.Random) -> Tuple[int, TimeSlot, WeatherKind]:
        self.slot_index += 1
        self.weather = sample_weather_for_season(
            self.season,
            self.current_slot,
            rng,
            previous=self.weather,
        )
        return self.slot_index, self.current_slot, self.weather

    def label(self) -> str:
        return (
            f"Wk {self.week_number} {self.season.value.title()} D{self.day_of_season} "
            f"({self.day_of_week.value.title()} {self.current_slot.value}, {self.weather.value})"
        )

    def as_dict(self) -> Dict[str, object]:
        fest = self.active_festival()
        return {
            "slot_index": self.slot_index,
            "week": self.week_number,
            "season": self.season.value,
            "day_of_season": self.day_of_season,
            "day_of_week": self.day_of_week.value,
            "time_slot": self.current_slot.value,
            "weather": self.weather.value,
            "is_weekend": self.is_weekend,
            "active_festival": fest.festival_id if fest is not None else None,
        }
