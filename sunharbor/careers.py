"""Adult professions, work-shift schedules, weekly paychecks, personal savings, and CashLedger conservation."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, Mapping, Optional, Tuple

from sunharbor.calendar import DayOfWeek, TimeSlot
from sunharbor.traits import InterestTag, StatName
from sunharbor.venues import DistrictId


@dataclass(frozen=True)
class JobSpec:
    job_id: str
    title: str
    workplace_district: DistrictId
    weekly_pay: int
    weekly_living_cost: int
    weekday_work_slots: Tuple[TimeSlot, ...]
    weekend_work_slots: Tuple[TimeSlot, ...]
    trained_stat: StatName
    related_interests: Tuple[InterestTag, ...]


JOB_CATALOG: Dict[str, JobSpec] = {
    j.job_id: j
    for j in (
        JobSpec(
            "marine_biologist",
            "Marine Ecologist",
            DistrictId.BOTANICAL_HILL,
            460,
            210,
            (TimeSlot.MORNING, TimeSlot.AFTERNOON),
            (),
            StatName.EMPATHY,
            (InterestTag.TIDEPOOL_ECOLOGY, InterestTag.SAILING, InterestTag.BOTANY),
        ),
        JobSpec(
            "coastal_architect",
            "Coastal Architect",
            DistrictId.HARBORFRONT,
            540,
            245,
            (TimeSlot.MORNING, TimeSlot.AFTERNOON),
            (),
            StatName.STYLE,
            (InterestTag.ARCHITECTURE, InterestTag.WATERCOLOR_ART),
        ),
        JobSpec(
            "bookshop_curator",
            "Indie Bookshop Curator",
            DistrictId.OLD_TOWN_ARTS,
            350,
            175,
            (TimeSlot.MORNING, TimeSlot.AFTERNOON),
            (TimeSlot.MORNING,),
            StatName.WIT,
            (InterestTag.INDIE_FICTION, InterestTag.POETRY),
        ),
        JobSpec(
            "artisan_baker",
            "Sourdough & Pastry Baker",
            DistrictId.MAPLE_COMMONS,
            390,
            185,
            (TimeSlot.MORNING,),
            (TimeSlot.MORNING,),
            StatName.CHARM,
            (InterestTag.BAKING, InterestTag.ESPRESSO_CRAFT),
        ),
        JobSpec(
            "editorial_illustrator",
            "Freelance Illustrator",
            DistrictId.OLD_TOWN_ARTS,
            420,
            195,
            (TimeSlot.AFTERNOON,),
            (),
            StatName.STYLE,
            (InterestTag.WATERCOLOR_ART, InterestTag.FILM_PHOTOGRAPHY, InterestTag.THRIFT_VINTAGE),
        ),
        JobSpec(
            "physical_therapist",
            "Sports Physical Therapist",
            DistrictId.MAPLE_COMMONS,
            510,
            230,
            (TimeSlot.MORNING, TimeSlot.AFTERNOON),
            (),
            StatName.EMPATHY,
            (InterestTag.BOULDERING, InterestTag.TRAIL_RUNNING),
        ),
        JobSpec(
            "ferry_captain",
            "Harbor Ferry Pilot",
            DistrictId.HARBORFRONT,
            480,
            215,
            (TimeSlot.MORNING, TimeSlot.AFTERNOON),
            (),
            StatName.COMPOSURE,
            (InterestTag.SAILING, InterestTag.STARGAZING),
        ),
        JobSpec(
            "ceramics_instructor",
            "Studio Ceramics Teacher",
            DistrictId.OLD_TOWN_ARTS,
            370,
            180,
            (TimeSlot.AFTERNOON,),
            (TimeSlot.AFTERNOON,),
            StatName.CHARM,
            (InterestTag.CERAMICS, InterestTag.WATERCOLOR_ART),
        ),
        JobSpec(
            "jazz_pianist",
            "Session Jazz Musician",
            DistrictId.HARBORFRONT,
            380,
            180,
            (TimeSlot.LATE_NIGHT,),
            (TimeSlot.LATE_NIGHT,),
            StatName.CHARM,
            (InterestTag.LIVE_JAZZ, InterestTag.VINYL_RECORDS),
        ),
        JobSpec(
            "botanical_conservator",
            "Glasshouse Botanist",
            DistrictId.BOTANICAL_HILL,
            430,
            195,
            (TimeSlot.MORNING, TimeSlot.AFTERNOON),
            (),
            StatName.COMPOSURE,
            (InterestTag.BOTANY, InterestTag.TIDEPOOL_ECOLOGY),
        ),
        JobSpec(
            "roastery_head",
            "Head Coffee Roaster",
            DistrictId.OLD_TOWN_ARTS,
            400,
            185,
            (TimeSlot.MORNING,),
            (TimeSlot.MORNING,),
            StatName.WIT,
            (InterestTag.ESPRESSO_CRAFT, InterestTag.STREET_FOOD),
        ),
        JobSpec(
            "software_designer",
            "Remote Product Designer",
            DistrictId.MARKET_SQUARE,
            560,
            250,
            (TimeSlot.MORNING, TimeSlot.AFTERNOON),
            (),
            StatName.WIT,
            (InterestTag.RETRO_GAMES, InterestTag.BOARD_GAMES, InterestTag.ARCHITECTURE),
        ),
        JobSpec(
            "clinic_physician",
            "Harbor Clinic Physician",
            DistrictId.MARKET_SQUARE,
            610,
            270,
            (TimeSlot.MORNING, TimeSlot.AFTERNOON),
            (),
            StatName.COMPOSURE,
            (InterestTag.TRAIL_RUNNING, InterestTag.INDIE_FICTION),
        ),
        JobSpec(
            "vintage_restorer",
            "Audio & Vinyl Restorer",
            DistrictId.MARKET_SQUARE,
            385,
            180,
            (TimeSlot.AFTERNOON,),
            (TimeSlot.MORNING,),
            StatName.STYLE,
            (InterestTag.VINYL_RECORDS, InterestTag.THRIFT_VINTAGE, InterestTag.RETRO_GAMES),
        ),
    )
}

ALL_JOBS: Tuple[JobSpec, ...] = tuple(JOB_CATALOG.values())


def is_working_shift(job: JobSpec, day_of_week: DayOfWeek, slot: TimeSlot) -> bool:
    if day_of_week in {DayOfWeek.SATURDAY, DayOfWeek.SUNDAY}:
        return slot in job.weekend_work_slots
    return slot in job.weekday_work_slots


@dataclass
class CashLedger:
    """Conservation-checked accounting of every dollar minted or spent across Sunharbor."""

    inflows: Dict[str, int] = field(
        default_factory=lambda: {
            "initial_savings": 0,
            "weekly_paychecks": 0,
        }
    )
    outflows: Dict[str, int] = field(
        default_factory=lambda: {
            "date_tabs": 0,
            "hangout_tabs": 0,
            "garment_purchases": 0,
            "gift_purchases": 0,
            "festival_tickets": 0,
            "living_expenses": 0,
        }
    )

    def record_inflow(self, category: str, amount: int) -> None:
        if amount < 0:
            raise ValueError(f"Negative inflow not allowed: {amount}")
        self.inflows[category] = self.inflows.get(category, 0) + int(amount)

    def record_outflow(self, category: str, amount: int) -> None:
        if amount < 0:
            raise ValueError(f"Negative outflow not allowed: {amount}")
        self.outflows[category] = self.outflows.get(category, 0) + int(amount)

    def total_inflows(self) -> int:
        return sum(self.inflows.values())

    def total_outflows(self) -> int:
        return sum(self.outflows.values())

    def expected_circulating_cash(self) -> int:
        return self.total_inflows() - self.total_outflows()

    def discrepancy(self, actual_total_cash: int) -> int:
        return int(actual_total_cash) - self.expected_circulating_cash()

    def is_conserved(self, actual_total_cash: int) -> bool:
        return self.discrepancy(actual_total_cash) == 0

    def as_dict(self) -> Dict[str, object]:
        return {
            "inflows": dict(self.inflows),
            "outflows": dict(self.outflows),
            "total_inflows": self.total_inflows(),
            "total_outflows": self.total_outflows(),
            "expected_circulating": self.expected_circulating_cash(),
        }


class SavingsBank:
    """Personal date/wardrobe rainy-day savings accounts for Sunharbor residents."""

    def __init__(self) -> None:
        self.balances: Dict[str, int] = {}

    def balance_of(self, person_id: str) -> int:
        return int(self.balances.get(person_id, 0))

    def deposit(self, person_id: str, wallet_cash: int, amount: int) -> Tuple[int, int]:
        moved = min(max(0, int(wallet_cash)), max(0, int(amount)))
        if moved <= 0:
            return wallet_cash, 0
        self.balances[person_id] = self.balance_of(person_id) + moved
        return wallet_cash - moved, moved

    def withdraw(self, person_id: str, wallet_cash: int, amount: int) -> Tuple[int, int]:
        bal = self.balance_of(person_id)
        moved = min(bal, max(0, int(amount)))
        if moved <= 0:
            return wallet_cash, 0
        self.balances[person_id] = bal - moved
        return wallet_cash + moved, moved

    def total_saved_cash(self) -> int:
        return sum(self.balances.values())
