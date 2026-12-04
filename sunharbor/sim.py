"""Top-level Sunharbor town simulation coordinator, weekly paydays, date execution, and human hooks."""

from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Dict, List, Optional, Sequence, Set, Tuple

from sunharbor.activities import (
    ResidentSlotPlan,
    choose_slot_plan_for_resident,
    interact_within_viewport,
    place_resident_at_venue,
    select_mingling_venue,
    step_boutique_shopping,
    step_solo_recharge,
    step_work_shift,
)
from sunharbor.apartments import ApartmentRegistry, HomeEveningOutcome
from sunharbor.calendar import DAYS_PER_WEEK, SLOTS_PER_DAY, Season, TimeSlot, WorldClock
from sunharbor.careers import CashLedger, SavingsBank
from sunharbor.dates import (
    DateOutcome,
    MeetCuteEvent,
    ScheduledDate,
    resolve_scheduled_date,
    try_propose_date,
)
from sunharbor.memories import MemoryCategory, MemoryTone
from sunharbor.person import Resident, generate_resident
from sunharbor.social import SocialGraph, seed_platonic_circle_warmth
from sunharbor.store import TownDatabase
from sunharbor.town_events import CommunityBulletinBoard
from sunharbor.traits import AttachmentStyle, LoveLanguage, MIN_ADULT_AGE
from sunharbor.venues import (
    VENUE_CATALOG,
    TownMap,
    VisibleResident,
    mood_to_visible_band,
)


@dataclass(frozen=True)
class TownConfig:
    seed: int = 42
    population_size: int = 42
    start_season: Season = Season.SPRING
    db_path: str = ":memory:"


class TownSimulation:
    """Deterministic coastal-town dating & social life simulation."""

    def __init__(self, config: Optional[TownConfig] = None) -> None:
        self.config = config or TownConfig()
        self.rng = random.Random(self.config.seed)
        self.clock = WorldClock(self.rng, start_season=self.config.start_season)
        self.town_map = TownMap()
        self.db = TownDatabase(self.config.db_path)
        self.ledger = CashLedger()
        self.bank = SavingsBank()
        self.social = SocialGraph()
        self.apartments = ApartmentRegistry()
        self.bulletin = CommunityBulletinBoard()

        self.residents: List[Resident] = []
        self.residents_by_id: Dict[str, Resident] = {}
        self.scheduled_dates: List[ScheduledDate] = []
        self.completed_dates: List[DateOutcome] = []
        self.home_evenings: List[HomeEveningOutcome] = []
        self._date_seq: int = 1

        self._bootstrap_town()

    def _next_date_id(self) -> str:
        did = f"date_{self._date_seq:04d}"
        self._date_seq += 1
        return did

    def _bootstrap_town(self) -> None:
        circle_ids = list(self.social.circles.keys())
        for idx in range(self.config.population_size):
            res = generate_resident(idx, self.rng)
            self._register_resident(res)
            primary_circle = circle_ids[idx % len(circle_ids)]
            self.social.enroll_in_circle(primary_circle, res.person_id)
            if res.traits.extroversion >= 0.58:
                secondary_circle = circle_ids[(idx + 2) % len(circle_ids)]
                self.social.enroll_in_circle(secondary_circle, res.person_id)

        ledgers = {r.person_id: r.feelings for r in self.residents}
        seed_platonic_circle_warmth(self.social, ledgers, self.rng)
        self.db.sync_residents(self.residents)

    def _register_resident(self, resident: Resident) -> None:
        self.residents.append(resident)
        self.residents_by_id[resident.person_id] = resident
        self.apartments.assign_home_for_resident(
            resident.person_id,
            resident.home_district,
            resident.traits,
            resident.interests,
            self.rng,
        )
        roommate_id = self.apartments.roommate_of(resident.person_id)
        if roommate_id is not None and roommate_id in self.residents_by_id:
            rm = self.residents_by_id[roommate_id]
            b1 = resident.feelings.bond_toward(roommate_id)
            b2 = rm.feelings.bond_toward(resident.person_id)
            b1.comfort, b1.trust, b1.interactions_count = 52.0, 54.0, 5
            b2.comfort, b2.trust, b2.interactions_count = 52.0, 54.0, 5
        if resident.cash > 0:
            self.ledger.record_inflow("initial_savings", resident.cash)

    def spawn_human_resident(
        self,
        full_name: str,
        age: int = 27,
        pronouns: str = "they/them",
        attachment_style: AttachmentStyle = AttachmentStyle.SECURE,
        love_language: LoveLanguage = LoveLanguage.QUALITY_TIME,
    ) -> Resident:
        """Create a player-controlled adult resident that autonomous schedulers will NEVER touch."""
        clamped_age = max(MIN_ADULT_AGE, int(age))
        res = generate_resident(len(self.residents) + 100, self.rng)
        res.person_id = f"human_{len(self.residents):03d}"
        res.full_name = full_name
        res.age = clamped_age
        res.pronouns = pronouns
        res.attachment_style = attachment_style
        res.love_language = love_language
        res.feelings.owner_id = res.person_id
        res.is_human_controlled = True
        self._register_resident(res)
        self.db.sync_residents([res])
        return res

    def human_visit_venue(self, human_id: str, venue_id: str) -> bool:
        res = self.residents_by_id.get(human_id)
        if res is None or not res.is_human_controlled or venue_id not in VENUE_CATALOG:
            return False
        res.pos = self.town_map.interior_spot_for_venue(venue_id, 0)
        res.current_activity = f"at_venue:{venue_id}"
        return True

    def human_ask_out(
        self,
        human_id: str,
        invitee_id: str,
        days_ahead: int = 1,
    ) -> Optional[ScheduledDate]:
        proposer = self.residents_by_id.get(human_id)
        invitee = self.residents_by_id.get(invitee_id)
        if proposer is None or invitee is None or not proposer.is_human_controlled:
            return None
        current_in_day = self.clock.slot_index % SLOTS_PER_DAY
        planned_slot = (self.clock.slot_index - current_in_day) + max(1, int(days_ahead)) * SLOTS_PER_DAY + 2
        if self.has_date_at_slot(human_id, planned_slot) or self.has_date_at_slot(invitee_id, planned_slot):
            return None
        reactions: List[int] = []
        sched = try_propose_date(
            date_seq_id=self._next_date_id(),
            proposer=proposer,
            invitee=invitee,
            social=self.social,
            current_slot_index=self.clock.slot_index,
            planned_slot_index=planned_slot,
            planned_time_slot=TimeSlot.EVENING,
            weather_hint=self.clock.weather,
            rng=self.rng,
            reaction_sink_ms=reactions,
        )
        if sched is not None:
            self.scheduled_dates.append(sched)
        return sched

    def has_date_at_slot(self, person_id: str, slot_index: int) -> bool:
        for d in self.scheduled_dates:
            if not d.completed and not d.cancelled and d.scheduled_slot_index == slot_index:
                if d.proposer_id == person_id or d.invitee_id == person_id:
                    return True
        return False

    def _process_weekly_payday_and_expenses(self) -> None:
        for res in self.residents:
            if res.is_human_controlled:
                continue
            pay = res.job.weekly_pay
            res.cash += pay
            self.ledger.record_inflow("weekly_paychecks", pay)

            living = min(res.cash, res.job.weekly_living_cost)
            if living > 0:
                res.cash -= living
                self.ledger.record_outflow("living_expenses", living)

            if res.traits.thrift >= 0.55 and res.cash > 420:
                save_amt = (res.cash - 350) // 3
                res.cash, _ = self.bank.deposit(res.person_id, res.cash, save_amt)

    def step_slot(self) -> List[DateOutcome]:
        """Advance Sunharbor by one time-of-day slot (Morning / Afternoon / Evening / Late Night)."""
        slot_idx = self.clock.slot_index
        if slot_idx > 0 and slot_idx % (DAYS_PER_WEEK * SLOTS_PER_DAY) == 0:
            self._process_weekly_payday_and_expenses()

        festival = self.clock.active_festival()
        reactions_batch: List[int] = []
        dialogues_batch: List[Tuple[int, str, str, str, str, int]] = []
        meet_cutes_batch: List[MeetCuteEvent] = []
        date_outcomes_batch: List[DateOutcome] = []

        # 1. Cool lingering awkwardness / anxious silence doubts gently
        for res in self.residents:
            if not res.is_human_controlled:
                res.feelings.decay_all(slot_idx, res.attachment_style)
                res.appearing_with_id = None

        # 2. Identify & execute scheduled dates occurring in `slot_idx`
        busy_on_date_ids: Set[str] = set()
        due_dates = [
            d
            for d in self.scheduled_dates
            if not d.completed and not d.cancelled and d.scheduled_slot_index == slot_idx
        ]
        for seat_i, sched in enumerate(due_dates):
            prop = self.residents_by_id.get(sched.proposer_id)
            inv = self.residents_by_id.get(sched.invitee_id)
            if prop is None or inv is None:
                sched.cancelled = True
                continue
            busy_on_date_ids.add(prop.person_id)
            busy_on_date_ids.add(inv.person_id)

            spot = self.town_map.interior_spot_for_venue(sched.venue_id, seat_i * 2)
            prop.pos = spot
            inv.pos = spot
            prop.appearing_with_id = inv.person_id
            inv.appearing_with_id = prop.person_id
            prop.current_activity = f"on_date:{sched.venue_id}"
            inv.current_activity = f"on_date:{sched.venue_id}"

            outcome = resolve_scheduled_date(
                sched=sched,
                proposer=prop,
                invitee=inv,
                season=self.clock.season,
                slot=self.clock.current_slot,
                weather=self.clock.weather,
                social=self.social,
                ledger=self.ledger,
                rng=self.rng,
                reaction_sink_ms=reactions_batch,
                dialogue_sink=dialogues_batch,
                festival=festival,
            )
            self.completed_dates.append(outcome)
            date_outcomes_batch.append(outcome)

        # Daily apartment clutter drift at start of each morning
        if self.clock.current_slot == TimeSlot.MORNING and slot_idx > 0:
            for unit in self.apartments.units_by_id.values():
                owner = self.residents_by_id.get(unit.primary_resident_id)
                rm = self.residents_by_id.get(unit.roommate_id) if unit.roommate_id else None
                if owner is not None:
                    unit.step_daily_clutter(
                        owner.traits.punctuality,
                        rm.traits.punctuality if rm is not None else None,
                    )

        # Exclusive couples occasionally host a cozy home evening on Late Night slots
        if self.clock.current_slot == TimeSlot.LATE_NIGHT:
            for couple in self.social.active_couples():
                ra = self.residents_by_id.get(couple.partner_a)
                rb = self.residents_by_id.get(couple.partner_b)
                if (
                    ra is None
                    or rb is None
                    or ra.is_human_controlled
                    or rb.is_human_controlled
                    or ra.person_id in busy_on_date_ids
                    or rb.person_id in busy_on_date_ids
                ):
                    continue
                if self.rng.random() < 0.25:
                    busy_on_date_ids.add(ra.person_id)
                    busy_on_date_ids.add(rb.person_id)
                    ra.pos = ra.home_pos
                    rb.pos = ra.home_pos
                    ra.appearing_with_id = rb.person_id
                    rb.appearing_with_id = ra.person_id
                    ra.current_activity = "home_evening"
                    rb.current_activity = "home_evening"
                    he_out, new_cash = self.apartments.resolve_home_evening(
                        slot_index=slot_idx,
                        host_id=ra.person_id,
                        host_cash=ra.cash,
                        host_interests=ra.interests,
                        host_charm=ra.stats.charm,
                        guest_id=rb.person_id,
                        guest_interests=rb.interests,
                        guest_icks=rb.icks,
                        guest_love_language=rb.love_language,
                        ledger=self.ledger,
                        rng=self.rng,
                    )
                    ra.cash = new_cash
                    if he_out is not None:
                        ra.home_evenings_hosted += 1
                        self.home_evenings.append(he_out)
                        if ra.scrapbook is not None:
                            ra.scrapbook.record_memory(
                                slot_idx, MemoryCategory.HOME_EVENING, MemoryTone.WARM_COZY,
                                rb.person_id, "apartment", f"Cozy {he_out.evening_kind.value} at home", vividness=74.0,
                            )

        # 3. Assign slot plans & positions for all non-date autonomous residents
        mingling_residents: List[Resident] = []
        venue_seat_counters: Dict[str, int] = {}

        for res in self.residents:
            if res.is_human_controlled or res.person_id in busy_on_date_ids:
                continue
            plan = choose_slot_plan_for_resident(res, self.clock, has_date_this_slot=False, rng=self.rng)
            if plan == ResidentSlotPlan.WORK_SHIFT:
                step_work_shift(res)
            elif plan == ResidentSlotPlan.SOLO_RECHARGE:
                step_solo_recharge(res, self.apartments, self.ledger, slot_idx, self.rng)
            elif plan == ResidentSlotPlan.BOUTIQUE_SHOPPING:
                step_boutique_shopping(res, self.town_map, self.apartments, self.ledger, self.bank, self.rng)
            elif plan == ResidentSlotPlan.FRIEND_HANGOUT:
                # Pick favorite circle venue if open, otherwise mingle venue
                cids = self.social.person_circles.get(res.person_id, [])
                fav_vid = self.social.circles[cids[0]].favorite_venue_id if cids else "driftwood_roastery"
                v_spec = VENUE_CATALOG[fav_vid]
                if self.clock.current_slot not in v_spec.open_slots:
                    v_spec = select_mingling_venue(res, self.clock, self.rng)
                seat = venue_seat_counters.get(v_spec.venue_id, 0)
                venue_seat_counters[v_spec.venue_id] = seat + 1
                place_resident_at_venue(res, v_spec, self.town_map, self.clock, seat)
                mingling_residents.append(res)
            else:
                v_spec = select_mingling_venue(res, self.clock, self.rng)
                seat = venue_seat_counters.get(v_spec.venue_id, 0)
                venue_seat_counters[v_spec.venue_id] = seat + 1
                place_resident_at_venue(res, v_spec, self.town_map, self.clock, seat)
                mingling_residents.append(res)

        # 4. Build outward public appearances & step epistemic viewport interactions
        public_appearances: List[VisibleResident] = []
        for res in self.residents:
            if res.current_activity.startswith("at_venue:") or res.current_activity.startswith("on_date:"):
                vid = self.town_map.venue_at(res.pos)
                public_appearances.append(
                    VisibleResident(
                        person_id=res.person_id,
                        full_name=res.full_name,
                        age=res.age,
                        pos=res.pos,
                        venue_id=vid,
                        outfit_aesthetic=res.closet.current_ensemble.dominant_aesthetic.value,
                        outfit_formality=res.closet.current_ensemble.formality,
                        mood_band=mood_to_visible_band(res.mood, res.voice.is_low()),
                        activity_tag=res.current_activity,
                        appearing_with_id=res.appearing_with_id,
                    )
                )

        chatted_this_slot: Set[str] = set()
        new_scheduled: List[ScheduledDate] = []

        for res in mingling_residents:
            viewport = self.town_map.capture_viewport(
                slot_index=slot_idx,
                observer_id=res.person_id,
                observer_pos=res.pos,
                all_public_appearances=public_appearances,
            )
            interact_within_viewport(
                resident=res,
                viewport=viewport,
                clock=self.clock,
                social=self.social,
                bulletin=self.bulletin,
                ledger=self.ledger,
                lookup_visible_peer=self.residents_by_id.get,
                has_conflict_at_slot=self.has_date_at_slot,
                next_date_id_fn=self._next_date_id,
                scheduled_dates_sink=new_scheduled,
                meet_cutes_sink=meet_cutes_batch,
                reaction_sink_ms=reactions_batch,
                dialogue_sink=dialogues_batch,
                already_chatted_this_slot=chatted_this_slot,
                rng=self.rng,
            )

        self.scheduled_dates.extend(new_scheduled)

        # 5. Record slot telemetry & advance world clock
        self.db.record_slot_telemetry(
            slot_index=slot_idx,
            day_of_week=self.clock.day_of_week.value,
            time_slot=self.clock.current_slot.value,
            is_weekend=self.clock.is_weekend,
            is_prime_evening=self.clock.is_prime_date_night,
            mingling_count=len(mingling_residents),
            date_outcomes=date_outcomes_batch,
            meet_cutes=meet_cutes_batch,
            reactions_ms=reactions_batch,
            dialogues=dialogues_batch,
        )
        self.clock.advance_slot(self.rng)
        return date_outcomes_batch

    def run_slots(self, count: int) -> None:
        for _ in range(max(0, int(count))):
            self.step_slot()
        self.db.sync_residents(self.residents)

    def run_days(self, days: int) -> None:
        self.run_slots(max(0, int(days)) * SLOTS_PER_DAY)

    def run_weeks(self, weeks: int) -> None:
        self.run_days(max(0, int(weeks)) * DAYS_PER_WEEK)

    def total_circulating_cash(self) -> int:
        wallets = sum(r.cash for r in self.residents)
        saved = self.bank.total_saved_cash()
        return wallets + saved

    def summary(self) -> Dict[str, object]:
        total_cash = self.total_circulating_cash()
        pending_dates = sum(1 for d in self.scheduled_dates if not d.completed and not d.cancelled)
        return {
            "seed": self.config.seed,
            "slot_index": self.clock.slot_index,
            "days_elapsed": self.clock.total_days_elapsed,
            "season": self.clock.season.value,
            "residents_total": len(self.residents),
            "exclusive_couples": len(self.social.active_couples()),
            "breakups_total": len(self.social.breakup_history),
            "dates_completed": len(self.completed_dates),
            "dates_upcoming": pending_dates,
            "meet_cutes_total": sum(r.meet_cutes_had for r in self.residents) // 2,
            "gifts_exchanged": sum(r.gifts_given for r in self.residents),
            "circulating_cash": total_cash,
            "cash_conserved": self.ledger.is_conserved(total_cash),
            "rhythm_stats": self.db.query_social_rhythm_stats(),
            "date_stats": self.db.query_date_asymmetry_and_ick_stats(),
            "reaction_stats": self.db.query_reaction_stats(),
        }
