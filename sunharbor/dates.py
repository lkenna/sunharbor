"""Date scheduling, subjective venue choice, meet-cutes, asymmetric date ratings, and bill settlement."""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from typing import Dict, List, Mapping, Optional, Sequence, Set, Tuple

from sunharbor.calendar import (
    COZY_ROMANTIC_WEATHER,
    OUTDOOR_UNFRIENDLY_WEATHER,
    Season,
    TimeSlot,
    TownFestivalSpec,
    WeatherKind,
)
from sunharbor.careers import CashLedger
from sunharbor.culinary import resolve_table_culinary_moment
from sunharbor.feelings import (
    RelationshipStage,
    SubjectiveBond,
    ask_out_acceptance_probability,
)
from sunharbor.memories import MemoryCategory, MemoryTone
from sunharbor.person import Resident
from sunharbor.pets import evaluate_pet_icebreaker
from sunharbor.social import SocialGraph
from sunharbor.traits import (
    ATTACHMENT_PROFILES,
    AttachmentStyle,
    DealbreakerIck,
    InterestTag,
    LoveLanguage,
    StatName,
    vibe_harmony_multiplier,
)
from sunharbor.venues import DATE_VENUES, VENUE_CATALOG, VenueSpec
from sunharbor.voice import DialogueTurn
from sunharbor.wardrobe import GIFT_CATALOG, evaluate_outfit_for_date


@dataclass
class ScheduledDate:
    date_id: str
    proposer_id: str
    invitee_id: str
    venue_id: str
    scheduled_slot_index: int
    created_slot_index: int
    completed: bool = False
    cancelled: bool = False


@dataclass(frozen=True)
class MeetCuteEvent:
    slot_index: int
    venue_id: str
    person_a: str
    person_b: str
    shared_topic: Optional[str]
    spark_a: float
    spark_b: float
    sample_line: str


@dataclass(frozen=True)
class DateOutcome:
    date_id: str
    slot_index: int
    venue_id: str
    proposer_id: str
    invitee_id: str
    rating_proposer: float   # 1.0 .. 10.0 subjective score felt by proposer
    rating_invitee: float    # 1.0 .. 10.0 subjective score felt by invitee
    icks_felt_by_proposer: Tuple[str, ...]
    icks_felt_by_invitee: Tuple[str, ...]
    bill_paid_by: str        # "split_even", proposer_id, or invitee_id
    total_tab_dollars: int
    gift_exchanged: Optional[str]
    became_exclusive: bool
    highlights: Tuple[str, ...]


def select_venue_for_date_invite(
    proposer: Resident,
    target_id: str,
    target_time_slot: TimeSlot,
    weather: WeatherKind,
    rng: random.Random,
    festival: Optional[TownFestivalSpec] = None,
) -> VenueSpec:
    """Choose a date venue strictly from proposer's budget, weather, and *known* facts about `target_id`.

    Never inspects `target`'s hidden sheet — so unlearned tastes can cause funny 1st-date mismatches!
    """
    if festival is not None and festival.host_venue_id in VENUE_CATALOG:
        fest_venue = VENUE_CATALOG[festival.host_venue_id]
        if fest_venue.cost_per_person * 2 + festival.ticket_cost <= proposer.cash:
            return fest_venue

    bond = proposer.feelings.bond_toward(target_id)
    known_interests = bond.known_interests
    known_icks = bond.known_icks
    open_candidates = [v for v in DATE_VENUES if target_time_slot in v.open_slots]
    if not open_candidates:
        open_candidates = list(DATE_VENUES)

    scored: List[Tuple[float, VenueSpec]] = []
    max_affordable_pp = max(8, int(proposer.cash * (0.18 if proposer.traits.thrift > 0.65 else 0.35)))

    for venue in open_candidates:
        s = 0.0
        if venue.cost_per_person > max_affordable_pp:
            s -= 14.0
        # Match proposer's own interests + whatever proposer has ALREADY learned about target
        own_match = len(set(venue.favored_interests) & proposer.interests)
        known_target_match = len(set(venue.favored_interests) & known_interests)
        s += own_match * 2.2 + known_target_match * 4.8

        if DealbreakerIck.LOUD_CROWDED_SPOTS in known_icks and venue.noise_level >= 4:
            s -= 12.0
        if venue.is_outdoor and weather in OUTDOOR_UNFRIENDLY_WEATHER:
            s -= 9.0
        if bond.dates_together >= 2 and venue.intimacy_rating >= 4:
            s += 3.5
        elif bond.dates_together == 0 and venue.dress_code_tier <= 2:
            s += 2.5

        s += rng.uniform(-2.0, 2.0)
        scored.append((s, venue))

    scored.sort(key=lambda pair: pair[0], reverse=True)
    return scored[0][1]


def try_propose_date(
    date_seq_id: str,
    proposer: Resident,
    invitee: Resident,
    social: SocialGraph,
    current_slot_index: int,
    planned_slot_index: int,
    planned_time_slot: TimeSlot,
    weather_hint: WeatherKind,
    rng: random.Random,
    reaction_sink_ms: List[int],
) -> Optional[ScheduledDate]:
    """Have `proposer` ask `invitee` out; acceptance depends ONLY on `invitee`'s subjective state."""
    if proposer.person_id == invitee.person_id:
        return None
    if social.is_partnered(proposer.person_id) and social.partner_of(proposer.person_id) != invitee.person_id:
        return None

    invitee_bond = invitee.feelings.bond_toward(proposer.person_id)
    proposer_bond = proposer.feelings.bond_toward(invitee.person_id)

    pause_ms = invitee.voice.sample_reaction_pause_ms(rng, nerves=0.35)
    reaction_sink_ms.append(pause_ms)

    # Partnered couples say yes to their own partner readily when not exhausted
    if social.partner_of(invitee.person_id) == proposer.person_id:
        p_accept = 0.88 if not invitee.voice.is_low() else 0.25
    else:
        p_accept = ask_out_acceptance_probability(
            invitee_bond=invitee_bond,
            invitee_attachment=invitee.attachment_style,
            invitee_mood=invitee.mood,
            invitee_battery_low=invitee.voice.is_low(),
            invitee_has_exclusive_partner=social.is_partnered(invitee.person_id),
        )

    if rng.random() > p_accept:
        proposer_bond.declined_invites_in_a_row += 1
        sens = ATTACHMENT_PROFILES[proposer.attachment_style].rejection_sensitivity
        proposer.adjust_mood(-0.06 * sens)
        proposer.adjust_confidence(-0.05 * sens)
        proposer_bond.perceived_reciprocity = max(4.0, round(proposer_bond.perceived_reciprocity - 11.0, 2))
        return None

    proposer_bond.declined_invites_in_a_row = 0
    proposer.adjust_confidence(0.04)
    venue = select_venue_for_date_invite(
        proposer=proposer,
        target_id=invitee.person_id,
        target_time_slot=planned_time_slot,
        weather=weather_hint,
        rng=rng,
    )
    return ScheduledDate(
        date_id=date_seq_id,
        proposer_id=proposer.person_id,
        invitee_id=invitee.person_id,
        venue_id=venue.venue_id,
        scheduled_slot_index=planned_slot_index,
        created_slot_index=current_slot_index,
    )


def resolve_casual_meet_cute(
    slot_index: int,
    venue: VenueSpec,
    person_a: Resident,
    person_b: Resident,
    rng: random.Random,
    reaction_sink_ms: List[int],
    dialogue_sink: List[Tuple[int, str, str, str, str, int]],
) -> MeetCuteEvent:
    """Resolve an organic chance encounter at `venue` between two visible residents."""
    bond_ab = person_a.feelings.bond_toward(person_b.person_id)
    bond_ba = person_b.feelings.bond_toward(person_a.person_id)

    vibe_mult_ab = vibe_harmony_multiplier(person_b.primary_vibe, person_a.primary_vibe)
    vibe_mult_ba = vibe_harmony_multiplier(person_a.primary_vibe, person_b.primary_vibe)

    shared_venue_topics = (person_a.interests & person_b.interests) & set(venue.favored_interests)
    any_shared = person_a.interests & person_b.interests
    topic_tag: Optional[InterestTag] = None
    if shared_venue_topics:
        topic_tag = sorted(shared_venue_topics, key=lambda t: t.value)[0]
    elif any_shared and rng.random() < 0.65:
        topic_tag = sorted(any_shared, key=lambda t: t.value)[0]

    # Reveal one outward hobby from each person during the chat
    if person_b.interests:
        bond_ab.known_interests.add(topic_tag if topic_tag else rng.choice(sorted(person_b.interests, key=lambda t: t.value)))
    if person_a.interests:
        bond_ba.known_interests.add(topic_tag if topic_tag else rng.choice(sorted(person_a.interests, key=lambda t: t.value)))

    topic_bonus = 7.5 if topic_tag is not None else 1.5
    spark_gain_a = max(1.0, (person_b.stats.charm * 0.11 + topic_bonus) * vibe_mult_ab + rng.uniform(-2.5, 4.5))
    spark_gain_b = max(1.0, (person_a.stats.charm * 0.11 + topic_bonus) * vibe_mult_ba + rng.uniform(-2.5, 4.5))

    turn: Optional[DialogueTurn] = person_a.voice.compose_banter(
        vibe=person_a.primary_vibe,
        speaker_age=person_a.age,
        listener_age=person_b.age,
        nerves=0.28,
        rng=rng,
    )
    sample_line = turn.text if turn is not None else "Great spot to unwind today."
    pause_ms = turn.reaction_pause_ms if turn is not None else person_a.voice.sample_reaction_pause_ms(rng)
    reaction_sink_ms.append(pause_ms)
    dialogue_sink.append((slot_index, venue.venue_id, person_a.person_id, person_b.person_id, sample_line, pause_ms))

    bond_ab.record_impression_shift(
        slot_index=slot_index,
        spark_delta=spark_gain_a,
        comfort_delta=5.5 + person_b.stats.empathy * 0.05,
        trust_delta=3.5,
        awkward_delta=2.5 if (turn and turn.had_nervous_stumble) else 0.0,
        outward_warmth_cue=35.0 + person_b.traits.warmth * 35.0,
        observer_attachment=person_a.attachment_style,
        rng=rng,
    )
    bond_ba.record_impression_shift(
        slot_index=slot_index,
        spark_delta=spark_gain_b,
        comfort_delta=5.5 + person_a.stats.empathy * 0.05,
        trust_delta=3.5,
        awkward_delta=0.0,
        outward_warmth_cue=35.0 + person_a.traits.warmth * 35.0,
        observer_attachment=person_b.attachment_style,
        rng=rng,
    )

    person_a.meet_cutes_had += 1
    person_b.meet_cutes_had += 1
    if person_a.scrapbook is not None and bond_ab.interactions_count == 1:
        person_a.scrapbook.record_memory(
            slot_index, MemoryCategory.FIRST_MEETING, MemoryTone.BUTTERFLIES if spark_gain_a >= 9.0 else MemoryTone.WARM_COZY,
            person_b.person_id, venue.venue_id, f"First met {person_b.full_name} at {venue.name}", vividness=72.0,
        )
    if person_b.scrapbook is not None and bond_ba.interactions_count == 1:
        person_b.scrapbook.record_memory(
            slot_index, MemoryCategory.FIRST_MEETING, MemoryTone.BUTTERFLIES if spark_gain_b >= 9.0 else MemoryTone.WARM_COZY,
            person_a.person_id, venue.venue_id, f"First met {person_a.full_name} at {venue.name}", vividness=72.0,
        )
    return MeetCuteEvent(
        slot_index=slot_index,
        venue_id=venue.venue_id,
        person_a=person_a.person_id,
        person_b=person_b.person_id,
        shared_topic=topic_tag.value if topic_tag else None,
        spark_a=round(spark_gain_a, 2),
        spark_b=round(spark_gain_b, 2),
        sample_line=sample_line,
    )


def _settle_date_tab(
    proposer: Resident,
    invitee: Resident,
    total_cost: int,
    ledger: CashLedger,
    icks_for_proposer: List[str],
    icks_for_invitee: List[str],
) -> Tuple[str, int]:
    """Pay `total_cost` from proposer/invitee wallets and record exact outflow in `ledger`."""
    if total_cost <= 0:
        return "free_venue", 0

    combined = proposer.cash + invitee.cash
    actual_tab = min(total_cost, combined)
    if actual_tab <= 0:
        return "free_venue", 0

    # Generous/romantic proposers offer to treat when they can comfortably cover the tab
    if proposer.traits.thrift < 0.42 and proposer.cash >= actual_tab:
        proposer.cash -= actual_tab
        ledger.record_outflow("date_tabs", actual_tab)
        if actual_tab >= 85 and DealbreakerIck.FLASHY_OVERSPENDING in invitee.icks:
            icks_for_invitee.append(DealbreakerIck.FLASHY_OVERSPENDING.value)
        return proposer.person_id, actual_tab

    # Ultra-thrifty proposer itemizing pennies can trigger STINGY_BILL_SPLITTING
    if proposer.traits.thrift > 0.80 and DealbreakerIck.STINGY_BILL_SPLITTING in invitee.icks:
        icks_for_invitee.append(DealbreakerIck.STINGY_BILL_SPLITTING.value)
    if invitee.traits.thrift > 0.80 and DealbreakerIck.STINGY_BILL_SPLITTING in proposer.icks:
        icks_for_proposer.append(DealbreakerIck.STINGY_BILL_SPLITTING.value)

    half_a = actual_tab // 2
    half_b = actual_tab - half_a
    if proposer.cash >= half_a and invitee.cash >= half_b:
        proposer.cash -= half_a
        invitee.cash -= half_b
        ledger.record_outflow("date_tabs", actual_tab)
        return "split_even", actual_tab

    # Fallback: whoever has more cash covers the remainder
    pay_a = min(proposer.cash, actual_tab)
    pay_b = actual_tab - pay_a
    proposer.cash -= pay_a
    invitee.cash -= pay_b
    ledger.record_outflow("date_tabs", actual_tab)
    return (proposer.person_id if pay_a >= pay_b else invitee.person_id), actual_tab


def resolve_scheduled_date(
    sched: ScheduledDate,
    proposer: Resident,
    invitee: Resident,
    season: Season,
    slot: TimeSlot,
    weather: WeatherKind,
    social: SocialGraph,
    ledger: CashLedger,
    rng: random.Random,
    reaction_sink_ms: List[int],
    dialogue_sink: List[Tuple[int, str, str, str, str, int]],
    festival: Optional[TownFestivalSpec] = None,
) -> DateOutcome:
    """Execute a complete scheduled date, producing independent subjective ratings for both sides."""
    venue = VENUE_CATALOG[sched.venue_id]
    bond_p = proposer.feelings.bond_toward(invitee.person_id)
    bond_i = invitee.feelings.bond_toward(proposer.person_id)

    icks_p: List[str] = []
    icks_i: List[str] = []
    highlights: List[str] = []

    # 1. Dress for the date & check outfit impressions
    fit_p = proposer.closet.dress_for_conditions(
        venue.dress_code_tier, venue.is_outdoor, season, weather, slot, bond_i.seen_outfit_signatures
    )
    fit_i = invitee.closet.dress_for_conditions(
        venue.dress_code_tier, venue.is_outdoor, season, weather, slot, bond_p.seen_outfit_signatures
    )
    rep_p = bond_i.remember_outfit(fit_p.signature_key)
    rep_i = bond_p.remember_outfit(fit_i.signature_key)

    fit_score_p, fit_notes_p = evaluate_outfit_for_date(
        fit_p, venue.dress_code_tier, venue.is_outdoor, season, weather, slot, rep_p
    )
    fit_score_i, fit_notes_i = evaluate_outfit_for_date(
        fit_i, venue.dress_code_tier, venue.is_outdoor, season, weather, slot, rep_i
    )
    if "severely_underdressed" in fit_notes_p and DealbreakerIck.UNDERDRESSED_SLOPPY in invitee.icks:
        icks_i.append(DealbreakerIck.UNDERDRESSED_SLOPPY.value)
    if "severely_underdressed" in fit_notes_i and DealbreakerIck.UNDERDRESSED_SLOPPY in proposer.icks:
        icks_p.append(DealbreakerIck.UNDERDRESSED_SLOPPY.value)

    # 2. Punctuality rolls
    late_p = rng.random() > (0.45 + proposer.traits.punctuality * 0.52)
    late_i = rng.random() > (0.45 + invitee.traits.punctuality * 0.52)
    if late_p and DealbreakerIck.CHRONICALLY_LATE in invitee.icks:
        icks_i.append(DealbreakerIck.CHRONICALLY_LATE.value)
    if late_i and DealbreakerIck.CHRONICALLY_LATE in proposer.icks:
        icks_p.append(DealbreakerIck.CHRONICALLY_LATE.value)

    # 3. Venue environment & weather impact (asymmetric if one hates crowds or loves venue hobbies!)
    env_p = len(set(venue.favored_interests) & proposer.interests) * 1.4
    env_i = len(set(venue.favored_interests) & invitee.interests) * 1.4
    if venue.noise_level >= 4 and DealbreakerIck.LOUD_CROWDED_SPOTS in invitee.icks:
        icks_i.append(DealbreakerIck.LOUD_CROWDED_SPOTS.value)
        env_i -= 2.8
    if venue.noise_level >= 4 and DealbreakerIck.LOUD_CROWDED_SPOTS in proposer.icks:
        icks_p.append(DealbreakerIck.LOUD_CROWDED_SPOTS.value)
        env_p -= 2.8

    if venue.is_outdoor and weather in OUTDOOR_UNFRIENDLY_WEATHER:
        env_p -= 2.0
        env_i -= 2.0
        highlights.append("caught_in_bad_weather")
    elif venue.is_outdoor and weather in COZY_ROMANTIC_WEATHER:
        env_p += 1.2
        env_i += 1.2

    if festival is not None and festival.host_venue_id == venue.venue_id:
        env_p += festival.romance_spark_bonus * 0.35
        env_i += festival.romance_spark_bonus * 0.35
        highlights.append(f"festival:{festival.festival_id}")

    # 4. Conversational vibe & behavioral ick checks
    nerves_p = max(0.05, 0.45 - proposer.confidence * 0.35)
    nerves_i = max(0.05, 0.45 - invitee.confidence * 0.35)
    turn_p = proposer.voice.compose_banter(proposer.primary_vibe, proposer.age, invitee.age, nerves_p, rng)
    turn_i = invitee.voice.compose_banter(invitee.primary_vibe, invitee.age, proposer.age, nerves_i, rng)
    for spk, lst, trn in ((proposer, invitee, turn_p), (invitee, proposer, turn_i)):
        if trn is not None:
            reaction_sink_ms.append(trn.reaction_pause_ms)
            dialogue_sink.append((sched.scheduled_slot_index, venue.venue_id, spk.person_id, lst.person_id, trn.text, trn.reaction_pause_ms))

    # Pacing / behavioral mismatches
    if proposer.attachment_style == AttachmentStyle.HOPELESS_ROMANTIC and bond_i.dates_together == 0:
        if DealbreakerIck.MOVING_TOO_FAST in invitee.icks:
            icks_i.append(DealbreakerIck.MOVING_TOO_FAST.value)
    if invitee.attachment_style == AttachmentStyle.AVOIDANT and DealbreakerIck.EMOTIONAL_WALLS in proposer.icks:
        if rng.random() < 0.55:
            icks_p.append(DealbreakerIck.EMOTIONAL_WALLS.value)
    if proposer.voice.is_low() and DealbreakerIck.ONE_WORD_ANSWERS in invitee.icks:
        icks_i.append(DealbreakerIck.ONE_WORD_ANSWERS.value)

    shared_hobbies = proposer.interests & invitee.interests
    if shared_hobbies:
        revealed = rng.choice(sorted(shared_hobbies, key=lambda t: t.value))
        bond_p.known_interests.add(revealed)
        bond_i.known_interests.add(revealed)
        highlights.append(f"bonded_over:{revealed.value}")
    else:
        if DealbreakerIck.ZERO_SHARED_HOBBIES in invitee.icks:
            icks_i.append(DealbreakerIck.ZERO_SHARED_HOBBIES.value)
        if DealbreakerIck.ZERO_SHARED_HOBBIES in proposer.icks:
            icks_p.append(DealbreakerIck.ZERO_SHARED_HOBBIES.value)

    # Reveal love language and any triggered icks into partner's memory
    if bond_p.dates_together >= 1:
        bond_p.known_love_language = invitee.love_language
        bond_i.known_love_language = proposer.love_language
    for ick_str in icks_i:
        bond_p.known_icks.add(DealbreakerIck(ick_str))

    # 5. Optional handmade keepsake or boutique gift presentation on 2nd+ date
    gift_given: Optional[str] = None
    gift_bonus_for_invitee = 0.0
    if bond_p.dates_together >= 1:
        keepsake = (
            proposer.hobbies.pop_best_keepsake_for_crush(
                invitee.person_id, bond_p.known_interests, bond_p.known_love_language
            )
            if proposer.hobbies is not None
            else None
        )
        if keepsake is not None:
            gift_given = f"handmade:{keepsake.project_id}"
            proposer.gifts_given += 1
            invitee.gifts_received += 1
            gift_bonus_for_invitee = keepsake.evaluate_gift_impact(
                invitee.person_id, invitee.interests, invitee.love_language
            ) * 0.28
            highlights.append(f"handmade_keepsake:{keepsake.quality.value}")
        else:
            chosen_gift = proposer.closet.choose_best_gift_for_known_tastes(
                bond_p.known_interests, bond_p.known_love_language
            )
            if chosen_gift and proposer.closet.consume_gift(chosen_gift):
                gift_given = chosen_gift
                proposer.gifts_given += 1
                invitee.gifts_received += 1
                gdef = GIFT_CATALOG[chosen_gift]
                if gdef.is_cliche_generic and invitee.traits.pickiness > 0.50:
                    gift_bonus_for_invitee = -1.8
                    highlights.append(f"cliche_gift_flop:{chosen_gift}")
                else:
                    match_n = len(set(gdef.matched_interests) & invitee.interests)
                    ll_mult = 1.35 if invitee.love_language == LoveLanguage.THOUGHTFUL_GIFTS else 1.0
                    gift_bonus_for_invitee = (1.2 + match_n * 1.4) * ll_mult
                    highlights.append(f"gift_delight:{chosen_gift}")

    # Recall an existing shared inside joke if they have one!
    joke_callback_bonus = 0.0
    if proposer.scrapbook is not None:
        recalled = proposer.scrapbook.recall_inside_joke_with(invitee.person_id, rng)
        if recalled is not None:
            joke_obj, j_boost = recalled
            joke_callback_bonus = j_boost * 0.14
            highlights.append(f"inside_joke:{joke_obj.origin_venue_id}")

    # Culinary table ordering & shared dessert chemistry
    cul_bonus_p = 0.0
    cul_bonus_i = 0.0
    if proposer.palate is not None and invitee.palate is not None:
        table_res = resolve_table_culinary_moment(
            venue_id=venue.venue_id,
            proposer_id=proposer.person_id,
            palate_proposer=proposer.palate,
            invitee_id=invitee.person_id,
            palate_invitee=invitee.palate,
            invitee_love_language=invitee.love_language,
            dates_together_before=bond_p.dates_together,
            rng=rng,
        )
        cul_bonus_p = table_res.chemistry_bonus_proposer
        cul_bonus_i = table_res.chemistry_bonus_invitee
        if table_res.remembered_favorite_surprise:
            highlights.append("remembered_drink_order")
        if table_res.shared_dessert_id:
            highlights.append(f"shared_dessert:{table_res.shared_dessert_id}")

    # Dog-friendly patio / park pet companion icebreaker
    pet_bonus_p = 0.0
    pet_bonus_i = 0.0
    if proposer.pet is not None and proposer.pet.can_accompany_to_venue(venue.category, venue.is_outdoor):
        proposer.pet.care_and_walk_step()
        pet_ev = evaluate_pet_icebreaker(proposer.pet, invitee.pet_affinity, is_indoor_home=False, rng=rng)
        pet_bonus_p = pet_ev.spark_bonus_owner * 0.18
        pet_bonus_i = pet_ev.spark_bonus_observer * 0.18
        highlights.append(f"pet_along:{proposer.pet.name}")

    # 6. Bill settlement
    raw_tab = venue.cost_per_person * 2 + (festival.ticket_cost * 2 if (festival and festival.host_venue_id == venue.venue_id) else 0)
    paid_by, actual_tab = _settle_date_tab(proposer, invitee, raw_tab, ledger, icks_p, icks_i)

    # 7. Compute independent subjective 1..10 date ratings
    vibe_for_p = vibe_harmony_multiplier(invitee.primary_vibe, proposer.primary_vibe)
    vibe_for_i = vibe_harmony_multiplier(proposer.primary_vibe, invitee.primary_vibe)

    ick_severity_p = len(icks_p) * (1.8 + proposer.traits.pickiness * 1.7)
    ick_severity_i = len(icks_i) * (1.8 + invitee.traits.pickiness * 1.7)

    raw_rating_p = (
        4.4
        + (invitee.stats.charm + invitee.stats.wit) * 0.016 * vibe_for_p
        + fit_score_i * 0.18
        + env_p * 0.38
        + len(shared_hobbies) * 0.35
        + joke_callback_bonus
        + cul_bonus_p
        + pet_bonus_p
        - ick_severity_p
        + rng.uniform(-1.15, 1.15)
    )
    raw_rating_i = (
        4.4
        + (proposer.stats.charm + proposer.stats.wit) * 0.016 * vibe_for_i
        + fit_score_p * 0.18
        + env_i * 0.38
        + len(shared_hobbies) * 0.35
        + gift_bonus_for_invitee * 0.65
        + joke_callback_bonus
        + cul_bonus_i
        + pet_bonus_i
        - ick_severity_i
        + rng.uniform(-1.15, 1.15)
    )

    rating_p = round(max(1.0, min(10.0, raw_rating_p)), 2)
    rating_i = round(max(1.0, min(10.0, raw_rating_i)), 2)

    # 8. Update both directional bonds, stats practice, and relationship stage
    bond_p.dates_together += 1
    bond_i.dates_together += 1
    proposer.dates_attended += 1
    invitee.dates_attended += 1
    proposer.stats.gain_practice(StatName.CHARM, 8)
    invitee.stats.gain_practice(StatName.WIT, 8)

    if rating_p >= 6.5:
        bond_p.good_dates += 1
    elif rating_p <= 4.2:
        bond_p.bad_dates += 1
    if rating_i >= 6.5:
        bond_i.good_dates += 1
    elif rating_i <= 4.2:
        bond_i.bad_dates += 1

    bond_p.icks_triggered_by_target += len(icks_p)
    bond_i.icks_triggered_by_target += len(icks_i)

    # Outward warmth cue is tempered by composure (polite dates may smile even when feeling lukewarm!)
    polite_mask_i = invitee.stats.composure * 0.18
    polite_mask_p = proposer.stats.composure * 0.18
    cue_seen_by_p = rating_i * 8.5 + polite_mask_i
    cue_seen_by_i = rating_p * 8.5 + polite_mask_p

    bond_p.record_impression_shift(
        slot_index=sched.scheduled_slot_index,
        spark_delta=(rating_p - 4.8) * 3.8,
        comfort_delta=(rating_p - 4.2) * 3.0,
        trust_delta=3.5 if not late_i else -3.0,
        awkward_delta=max(0.0, (5.2 - rating_p) * 4.2),
        outward_warmth_cue=cue_seen_by_p,
        observer_attachment=proposer.attachment_style,
        rng=rng,
        resentment_delta=len(icks_p) * 4.0,
    )
    bond_i.record_impression_shift(
        slot_index=sched.scheduled_slot_index,
        spark_delta=(rating_i - 4.8) * 3.8,
        comfort_delta=(rating_i - 4.2) * 3.0,
        trust_delta=3.5 if not late_p else -3.0,
        awkward_delta=max(0.0, (5.2 - rating_i) * 4.2),
        outward_warmth_cue=cue_seen_by_i,
        observer_attachment=invitee.attachment_style,
        rng=rng,
        resentment_delta=len(icks_i) * 4.0,
    )

    proposer.adjust_mood((rating_p - 5.5) * 0.04)
    invitee.adjust_mood((rating_i - 5.5) * 0.04)
    proposer.voice.step_venue_exposure(venue.noise_level, crowd_count=4, with_close_friend=True)
    invitee.voice.step_venue_exposure(venue.noise_level, crowd_count=4, with_close_friend=True)

    became_exclusive = False
    req_dates = max(
        ATTACHMENT_PROFILES[proposer.attachment_style].pacing_preference,
        ATTACHMENT_PROFILES[invitee.attachment_style].pacing_preference,
    )
    if (
        not social.is_partnered(proposer.person_id)
        and not social.is_partnered(invitee.person_id)
        and bond_p.dates_together >= req_dates
        and bond_p.overall_affection() >= 54.0
        and bond_i.overall_affection() >= 54.0
    ):
        became_exclusive = social.form_exclusive_couple(
            proposer.person_id, proposer.feelings, invitee.person_id, invitee.feelings,
            sched.scheduled_slot_index, venue.venue_id,
        )
        if became_exclusive:
            highlights.append("became_exclusive_partners")
    elif social.partner_of(proposer.person_id) == invitee.person_id:
        # Check if accumulated resentment / repeated bad dates trigger a breakup
        if bond_p.overall_affection() < 26.0 or bond_i.overall_affection() < 26.0:
            initiator = proposer if bond_p.overall_affection() <= bond_i.overall_affection() else invitee
            other = invitee if initiator is proposer else proposer
            social.dissolve_couple(
                initiator.person_id, initiator.feelings, other.person_id, other.feelings,
                sched.scheduled_slot_index, reason="incompatible_dates",
            )
            highlights.append("couple_broke_up")

    # Record episodic memories and mint inside jokes on memorable dates
    if proposer.scrapbook is not None and invitee.scrapbook is not None:
        if rating_p >= 7.4 and rating_i >= 7.4:
            proposer.scrapbook.mint_inside_joke(invitee.person_id, sched.scheduled_slot_index, venue.venue_id, rng)
            invitee.scrapbook.mint_inside_joke(proposer.person_id, sched.scheduled_slot_index, venue.venue_id, rng)
        for obs, other, r_val in ((proposer, invitee, rating_p), (invitee, proposer, rating_i)):
            if obs.scrapbook is None:
                continue
            cat = MemoryCategory.FESTIVAL_NIGHT if festival is not None else (
                MemoryCategory.GREAT_DATE if r_val >= 6.8 else MemoryCategory.DATE_MISHAP
            )
            tone = MemoryTone.BUTTERFLIES if r_val >= 7.8 else (
                MemoryTone.WARM_COZY if r_val >= 6.2 else MemoryTone.CRINGE_AWKWARD
            )
            obs.scrapbook.record_memory(
                sched.scheduled_slot_index,
                cat,
                tone,
                other.person_id,
                venue.venue_id,
                f"Date with {other.full_name} at {venue.name} ({r_val}/10)",
                vividness=55.0 + abs(r_val - 5.5) * 8.0,
            )
        if became_exclusive:
            proposer.scrapbook.record_memory(
                sched.scheduled_slot_index, MemoryCategory.COUPLE_MILESTONE, MemoryTone.BUTTERFLIES,
                invitee.person_id, venue.venue_id, f"Became exclusive with {invitee.full_name}", vividness=96.0,
            )
            invitee.scrapbook.record_memory(
                sched.scheduled_slot_index, MemoryCategory.COUPLE_MILESTONE, MemoryTone.BUTTERFLIES,
                proposer.person_id, venue.venue_id, f"Became exclusive with {proposer.full_name}", vividness=96.0,
            )

    sched.completed = True
    return DateOutcome(
        date_id=sched.date_id,
        slot_index=sched.scheduled_slot_index,
        venue_id=venue.venue_id,
        proposer_id=proposer.person_id,
        invitee_id=invitee.person_id,
        rating_proposer=rating_p,
        rating_invitee=rating_i,
        icks_felt_by_proposer=tuple(icks_p),
        icks_felt_by_invitee=tuple(icks_i),
        bill_paid_by=paid_by,
        total_tab_dollars=actual_tab,
        gift_exchanged=gift_given,
        became_exclusive=became_exclusive,
        highlights=tuple(highlights),
    )
