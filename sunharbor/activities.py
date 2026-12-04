"""Autonomous slot-by-slot resident routines acting strictly via ViewportSnapshot and SubjectiveBond."""

from __future__ import annotations

import random
from enum import Enum
from typing import Callable, Dict, List, Mapping, Optional, Sequence, Tuple

from sunharbor.apartments import ApartmentRegistry
from sunharbor.calendar import (
    OUTDOOR_UNFRIENDLY_WEATHER,
    PRIME_DATE_NIGHT_DAYS,
    SLOTS_PER_DAY,
    TimeSlot,
    WeatherKind,
    WorldClock,
)
from sunharbor.careers import CashLedger, SavingsBank
from sunharbor.dates import (
    MeetCuteEvent,
    ScheduledDate,
    resolve_casual_meet_cute,
    try_propose_date,
)
from sunharbor.memories import MemoryCategory, MemoryTone
from sunharbor.person import Resident
from sunharbor.social import SocialGraph
from sunharbor.town_events import (
    BulletinCategory,
    CommunityBulletinBoard,
    HappeningOutcomeTone,
    pick_eligible_happening,
    resolve_popup_happening,
)
from sunharbor.traits import StatName
from sunharbor.venues import (
    DATE_VENUES,
    DISTRICT_HOME_ANCHORS,
    VENUE_CATALOG,
    TownMap,
    VenueSpec,
    ViewportSnapshot,
)
from sunharbor.wardrobe import GARMENT_CATALOG, GIFT_CATALOG


class ResidentSlotPlan(str, Enum):
    WORK_SHIFT = "work_shift"
    SCHEDULED_DATE = "scheduled_date"
    SOLO_RECHARGE = "solo_recharge"
    BOUTIQUE_SHOPPING = "boutique_shopping"
    FRIEND_HANGOUT = "friend_hangout"
    VENUE_MINGLING = "venue_mingling"


def choose_slot_plan_for_resident(
    resident: Resident,
    clock: WorldClock,
    has_date_this_slot: bool,
    rng: random.Random,
) -> ResidentSlotPlan:
    """Decide how an autonomous resident spends the current time slot."""
    if has_date_this_slot:
        return ResidentSlotPlan.SCHEDULED_DATE

    if resident.is_busy_working(clock.day_of_week, clock.current_slot):
        return ResidentSlotPlan.WORK_SHIFT

    # Introverts and drained residents take solo recharge breaks
    if resident.voice.is_low():
        return ResidentSlotPlan.SOLO_RECHARGE
    if (
        resident.traits.extroversion < 0.42
        and clock.current_slot == TimeSlot.LATE_NIGHT
        and rng.random() < 0.72
    ):
        return ResidentSlotPlan.SOLO_RECHARGE

    # Shop for better date clothes or crush gifts during daytime when comfortable on cash
    if (
        clock.current_slot in {TimeSlot.MORNING, TimeSlot.AFTERNOON}
        and resident.cash >= 160
        and (len(resident.closet.owned_garments) < 10 or not resident.closet.gift_inventory)
        and rng.random() < (0.18 + resident.traits.fashion_sense * 0.16)
    ):
        return ResidentSlotPlan.BOUTIQUE_SHOPPING

    # Prime evening / weekend social surge (`B01` circadian + weekend rhythm)
    is_prime_evening = (
        clock.current_slot in {TimeSlot.EVENING, TimeSlot.LATE_NIGHT}
        and clock.day_of_week in PRIME_DATE_NIGHT_DAYS
    )
    festival = clock.active_festival()

    mingle_weight = 0.28 + resident.traits.extroversion * 0.30
    if is_prime_evening or clock.is_weekend:
        mingle_weight += 0.38
    if festival is not None:
        mingle_weight += 0.25
    if clock.current_slot == TimeSlot.MORNING and not clock.is_weekend:
        mingle_weight *= 0.45

    friend_weight = 0.18 + resident.traits.warmth * 0.18 + (0.20 if resident.mood < 0.48 else 0.0)
    solo_weight = 0.22 + (1.0 - resident.traits.extroversion) * 0.26

    roll = rng.uniform(0.0, mingle_weight + friend_weight + solo_weight)
    if roll <= mingle_weight:
        return ResidentSlotPlan.VENUE_MINGLING
    if roll <= mingle_weight + friend_weight:
        return ResidentSlotPlan.FRIEND_HANGOUT
    return ResidentSlotPlan.SOLO_RECHARGE


def select_mingling_venue(
    resident: Resident,
    clock: WorldClock,
    rng: random.Random,
) -> VenueSpec:
    festival = clock.active_festival()
    if festival is not None and festival.host_venue_id in VENUE_CATALOG:
        fv = VENUE_CATALOG[festival.host_venue_id]
        if fv.cost_per_person + festival.ticket_cost <= resident.cash:
            return fv

    open_venues = [v for v in DATE_VENUES if clock.current_slot in v.open_slots]
    if not open_venues:
        open_venues = list(DATE_VENUES)

    scored: List[Tuple[float, VenueSpec]] = []
    for v in open_venues:
        s = 0.0
        if v.cost_per_person > resident.cash:
            s -= 25.0
        elif v.cost_per_person > resident.cash * 0.25 and resident.traits.thrift > 0.60:
            s -= 8.0

        overlap = len(set(v.favored_interests) & resident.interests)
        s += overlap * 3.2
        if v.is_outdoor and clock.weather in OUTDOOR_UNFRIENDLY_WEATHER:
            s -= 8.5
        if resident.traits.extroversion < 0.35 and v.noise_level >= 4:
            s -= 5.5
        elif resident.traits.extroversion > 0.70 and v.noise_level >= 3:
            s += 2.5
        s += rng.uniform(-1.8, 1.8)
        scored.append((s, v))

    scored.sort(key=lambda item: item[0], reverse=True)
    return scored[0][1]


def step_work_shift(resident: Resident) -> None:
    work_anchor = DISTRICT_HOME_ANCHORS[resident.job.workplace_district]
    resident.pos = work_anchor
    resident.appearing_with_id = None
    resident.current_activity = f"working:{resident.job.job_id}"
    resident.work_shifts_completed += 1
    resident.stats.gain_practice(resident.job.trained_stat, 5)
    # Mild work drain offset by career satisfaction
    resident.voice.battery = max(12.0, round(resident.voice.battery - 6.5, 2))


def step_solo_recharge(
    resident: Resident,
    apartments: ApartmentRegistry,
    ledger: CashLedger,
    slot_index: int,
    rng: random.Random,
) -> None:
    resident.pos = resident.home_pos
    resident.appearing_with_id = None
    resident.current_activity = "solo_recharge"
    resident.solo_recharge_count += 1
    resident.voice.recharge_solo_slot(quiet_hobby=True)
    resident.adjust_mood(0.05)

    unit = apartments.unit_for(resident.person_id)
    if unit is not None and unit.tidiness < 68.0:
        unit.tidy_up_session(effort_points=18.0 + resident.traits.punctuality * 14.0)

    if resident.hobbies is not None:
        if resident.hobbies.active_project is None and resident.cash >= 60:
            spec = resident.hobbies.choose_next_project_spec(resident.interests, resident.cash // 3, rng)
            if spec is not None and resident.cash >= spec.supplies_cost:
                resident.cash -= spec.supplies_cost
                ledger.record_outflow("gift_purchases", spec.supplies_cost)
                resident.hobbies.start_project(spec, slot_index=slot_index)
        if resident.hobbies.active_project is not None:
            resident.hobbies.work_on_project(slot_index=slot_index, stats=resident.stats, rng=rng)
        else:
            practiced_stat = rng.choice((StatName.COMPOSURE, StatName.WIT, StatName.EMPATHY, StatName.STYLE))
            resident.stats.gain_practice(practiced_stat, 6)

    if resident.scrapbook is not None:
        recalled, mood_d, spark_nudge = resident.scrapbook.ruminate_during_solo_slot(resident.attachment_style, rng)
        if recalled is not None:
            resident.adjust_mood(mood_d)
            known = resident.feelings.known_bond(recalled.counterparty_id)
            if known is not None and spark_nudge != 0.0:
                known.spark = round(max(0.0, min(100.0, known.spark + spark_nudge)), 2)


def step_boutique_shopping(
    resident: Resident,
    town_map: TownMap,
    apartments: ApartmentRegistry,
    ledger: CashLedger,
    bank: SavingsBank,
    rng: random.Random,
) -> None:
    boutique = VENUE_CATALOG["harbor_boutique"]
    resident.pos = town_map.interior_spot_for_venue("harbor_boutique", rng.randint(0, 8))
    resident.appearing_with_id = None
    resident.current_activity = "shopping"

    # Pull small wardrobe allowance from savings if needed
    if resident.cash < 120 and bank.balance_of(resident.person_id) >= 80:
        resident.cash, _ = bank.deposit(resident.person_id, resident.cash, 0)
        resident.cash, _ = bank.withdraw(resident.person_id, resident.cash, 80)

    # 1. Buy an unowned garment (prioritizing rain coat or upscale evening attire)
    unowned = [
        g
        for g in GARMENT_CATALOG.values()
        if g.garment_id not in resident.closet.owned_garments and g.price <= resident.cash - 40
    ]
    if unowned:
        prioritized = sorted(
            unowned,
            key=lambda g: (
                g.rain_ready or g.formality >= 3,
                g.aesthetic == resident.closet.preferred_aesthetic,
                -g.price if resident.traits.thrift > 0.65 else g.style_bonus,
            ),
            reverse=True,
        )
        chosen_g = prioritized[0]
        resident.cash -= chosen_g.price
        ledger.record_outflow("garment_purchases", chosen_g.price)
        resident.closet.add_garment(chosen_g.garment_id)
        resident.stats.gain_practice(StatName.STYLE, 7)

    # 2. Pick up a gift matched to top crush's known hobbies (or occasional hasty cliché gift if impatient!)
    prospects = resident.feelings.top_romantic_prospects(min_spark=18.0, limit=1)
    if prospects and sum(resident.closet.gift_inventory.values()) < 2:
        crush_bond = prospects[0]
        affordable_gifts = [gf for gf in GIFT_CATALOG.values() if gf.price <= resident.cash - 30]
        if affordable_gifts:
            if resident.traits.punctuality < 0.28 and resident.traits.thrift > 0.68 and rng.random() < 0.35:
                cliches = [gf for gf in affordable_gifts if gf.is_cliche_generic]
                pick_gift = rng.choice(cliches) if cliches else rng.choice(affordable_gifts)
            else:
                pick_gift = max(
                    affordable_gifts,
                    key=lambda gf: (
                        len(set(gf.matched_interests) & crush_bond.known_interests) * 5
                        + (0 if gf.is_cliche_generic else 3)
                    ),
                )
            resident.cash -= pick_gift.price
            ledger.record_outflow("gift_purchases", pick_gift.price)
            resident.closet.add_gift(pick_gift.gift_id, 1)

    if resident.cash >= 190 and rng.random() < 0.40:
        resident.cash, _ = apartments.purchase_best_decor(
            resident.person_id, resident.cash, resident.interests, ledger
        )

    resident.voice.step_venue_exposure(boutique.noise_level, crowd_count=2)


def place_resident_at_venue(
    resident: Resident,
    venue: VenueSpec,
    town_map: TownMap,
    clock: WorldClock,
    seat_offset: int,
) -> None:
    resident.closet.dress_for_conditions(
        target_formality=venue.dress_code_tier,
        is_outdoor=venue.is_outdoor,
        season=clock.season,
        weather=clock.weather,
        slot=clock.current_slot,
    )
    resident.pos = town_map.interior_spot_for_venue(venue.venue_id, seat_offset)
    resident.appearing_with_id = None
    resident.current_activity = f"at_venue:{venue.venue_id}"


def interact_within_viewport(
    resident: Resident,
    viewport: ViewportSnapshot,
    clock: WorldClock,
    social: SocialGraph,
    bulletin: CommunityBulletinBoard,
    ledger: CashLedger,
    lookup_visible_peer: Callable[[str], Optional[Resident]],
    has_conflict_at_slot: Callable[[str, int], bool],
    next_date_id_fn: Callable[[], str],
    scheduled_dates_sink: List[ScheduledDate],
    meet_cutes_sink: List[MeetCuteEvent],
    reaction_sink_ms: List[int],
    dialogue_sink: List[Tuple[int, str, str, str, str, int]],
    already_chatted_this_slot: set[str],
    rng: random.Random,
) -> None:
    """Process epistemic social & romantic actions using ONLY `viewport` and personal `feelings`."""
    if resident.is_human_controlled or viewport.observer_venue_id is None:
        return

    venue = VENUE_CATALOG[viewport.observer_venue_id]
    # Pay casual coffee/entry tab when mingling if affordable
    casual_cost = max(0, venue.cost_per_person // 2)
    if casual_cost > 0 and resident.cash >= casual_cost:
        resident.cash -= casual_cost
        ledger.record_outflow("hangout_tabs", casual_cost)

    visible_unoccupied = [
        vr
        for vr in viewport.visible_residents
        if vr.appearing_with_id is None and vr.person_id not in already_chatted_this_slot
    ]
    resident.voice.step_venue_exposure(venue.noise_level, crowd_count=len(viewport.visible_residents))

    # 1. Platonic friend support if a circle-mate is visibly in the same venue
    circle_mates = social.circle_mates_of(resident.person_id)
    visible_friends = [vr for vr in visible_unoccupied if vr.person_id in circle_mates]
    if visible_friends and (resident.mood < 0.55 or rng.random() < 0.35):
        friend_vr = rng.choice(visible_friends)
        friend_res = lookup_visible_peer(friend_vr.person_id)
        if friend_res is not None:
            resident.adjust_mood(0.07)
            resident.adjust_confidence(0.04)
            friend_res.adjust_mood(0.05)
            resident.feelings.bond_toward(friend_res.person_id).comfort = min(
                100.0, resident.feelings.bond_toward(friend_res.person_id).comfort + 2.5
            )

    # 2. Strike up a meet-cute chat with an unpartnered visible person at the venue
    if not social.is_partnered(resident.person_id) and visible_unoccupied:
        approach_prob = 0.26 + resident.traits.extroversion * 0.38 + resident.confidence * 0.16
        if clock.is_prime_date_night or clock.active_festival() is not None:
            approach_prob += 0.18
        if rng.random() < min(0.88, approach_prob):
            cand_vr = rng.choice(visible_unoccupied)
            peer = lookup_visible_peer(cand_vr.person_id)
            if peer is not None and not peer.is_human_controlled and not social.is_partnered(peer.person_id):
                already_chatted_this_slot.add(resident.person_id)
                already_chatted_this_slot.add(peer.person_id)
                mc = resolve_casual_meet_cute(
                    slot_index=clock.slot_index,
                    venue=venue,
                    person_a=resident,
                    person_b=peer,
                    rng=rng,
                    reaction_sink_ms=reaction_sink_ms,
                    dialogue_sink=dialogue_sink,
                )
                meet_cutes_sink.append(mc)

                # Occasional spontaneous neighborhood pop-up happening during the encounter!
                if rng.random() < 0.28:
                    hap_spec = pick_eligible_happening(venue.category, clock.weather, clock.current_slot, rng)
                    if hap_spec is not None:
                        hap = resolve_popup_happening(
                            clock.slot_index,
                            venue.venue_id,
                            hap_spec,
                            resident.person_id,
                            resident.stats,
                            resident.interests,
                            peer.person_id,
                            peer.stats,
                            peer.interests,
                            rng,
                        )
                        resident.happenings_experienced += 1
                        peer.happenings_experienced += 1
                        resident.feelings.bond_toward(peer.person_id).spark = min(
                            100.0, round(resident.feelings.bond_toward(peer.person_id).spark + hap.spark_delta_a, 2)
                        )
                        peer.feelings.bond_toward(resident.person_id).spark = min(
                            100.0, round(peer.feelings.bond_toward(resident.person_id).spark + hap.spark_delta_b, 2)
                        )
                        if resident.scrapbook is not None:
                            tone = MemoryTone.HILARIOUS if hap.outcome_tone == HappeningOutcomeTone.SHARED_LAUGH else (
                                MemoryTone.BUTTERFLIES if hap.outcome_tone == HappeningOutcomeTone.CHARMING_SPARK else MemoryTone.CRINGE_AWKWARD
                            )
                            resident.scrapbook.record_memory(
                                clock.slot_index, MemoryCategory.TOWN_HAPPENING, tone,
                                peer.person_id, venue.venue_id, hap.summary, vividness=68.0,
                            )

    # Bulletin board check at cafe / market / bookshop
    if venue.venue_id in {"driftwood_roastery", "lantern_night_market", "page_and_press"}:
        claimed = bulletin.claim_matching_flyer(resident.person_id, resident.interests, clock.slot_index)
        if claimed is not None:
            author = lookup_visible_peer(claimed.author_id)
            if author is not None:
                resident.feelings.bond_toward(author.person_id).comfort = min(
                    100.0, round(resident.feelings.bond_toward(author.person_id).comfort + 5.0, 2)
                )
                resident.feelings.bond_toward(author.person_id).spark = min(
                    100.0, round(resident.feelings.bond_toward(author.person_id).spark + 4.5, 2)
                )
        elif resident.interests and rng.random() < 0.14:
            tag = rng.choice(sorted(resident.interests, key=lambda t: t.value))
            bulletin.post_flyer(
                resident.person_id, BulletinCategory.TRIVIA_PARTNER, venue.venue_id, tag, clock.slot_index
            )

    # 3. Ask out an existing crush (or exclusive partner) for an upcoming evening slot
    partner_id = social.partner_of(resident.person_id)
    target_ids_to_consider: List[str] = []
    if partner_id is not None:
        if rng.random() < 0.35:
            target_ids_to_consider.append(partner_id)
    else:
        for bond in resident.feelings.top_romantic_prospects(min_spark=17.0, limit=2):
            target_ids_to_consider.append(bond.target_id)

    for target_id in target_ids_to_consider:
        # Schedule for an upcoming EVENING slot within the next 1..3 days
        current_in_day = clock.slot_index % SLOTS_PER_DAY
        evening_idx = 2  # TimeSlot.EVENING
        days_ahead = rng.randint(1, 3)
        planned_slot = (clock.slot_index - current_in_day) + days_ahead * SLOTS_PER_DAY + evening_idx
        if has_conflict_at_slot(resident.person_id, planned_slot) or has_conflict_at_slot(target_id, planned_slot):
            continue

        invitee = lookup_visible_peer(target_id)
        if invitee is None or invitee.is_human_controlled:
            continue

        ask_courage = 0.24 + resident.confidence * 0.42 + (0.15 if clock.is_weekend else 0.0)
        if rng.random() > ask_courage:
            continue

        sched = try_propose_date(
            date_seq_id=next_date_id_fn(),
            proposer=resident,
            invitee=invitee,
            social=social,
            current_slot_index=clock.slot_index,
            planned_slot_index=planned_slot,
            planned_time_slot=TimeSlot.EVENING,
            weather_hint=clock.weather,
            rng=rng,
            reaction_sink_ms=reaction_sink_ms,
        )
        if sched is not None:
            scheduled_dates_sink.append(sched)
            break
