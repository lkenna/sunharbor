"""Asymmetric directional feelings, learned crush preferences, and isolated date-acceptance math."""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, Iterable, List, Optional, Sequence, Set, Tuple

from sunharbor.traits import (
    ATTACHMENT_PROFILES,
    AttachmentStyle,
    DealbreakerIck,
    InterestTag,
    LoveLanguage,
)


class RelationshipStage(str, Enum):
    STRANGER = "stranger"
    ACQUAINTANCE = "acquaintance"
    FRIEND = "friend"
    CRUSHING = "crushing"
    CASUAL_DATING = "casual_dating"
    EXCLUSIVE_PARTNERS = "exclusive_partners"
    EX_PARTNERS = "ex_partners"


ROMANTIC_ACTIVE_STAGES: frozenset[RelationshipStage] = frozenset(
    {
        RelationshipStage.CRUSHING,
        RelationshipStage.CASUAL_DATING,
        RelationshipStage.EXCLUSIVE_PARTNERS,
    }
)


@dataclass
class SubjectiveBond:
    """One resident's private, imperfect feelings and observations toward `target_id`."""

    target_id: str
    stage: RelationshipStage = RelationshipStage.STRANGER
    spark: float = 0.0                  # 0..100 romantic attraction
    comfort: float = 5.0                # 0..100 ease & warmth
    trust: float = 10.0                 # 0..100 reliability & safety
    awkwardness: float = 0.0            # 0..100 lingering cringe / tension
    resentment: float = 0.0             # 0..100 hurt from flaking, icks, or breakup
    perceived_reciprocity: float = 25.0 # 0..100 noisy guess of how much target likes me
    known_interests: Set[InterestTag] = field(default_factory=set)
    known_icks: Set[DealbreakerIck] = field(default_factory=set)
    known_love_language: Optional[LoveLanguage] = None
    interactions_count: int = 0
    dates_together: int = 0
    good_dates: int = 0
    bad_dates: int = 0
    icks_triggered_by_target: int = 0
    declined_invites_in_a_row: int = 0
    last_seen_slot: int = -100
    seen_outfit_signatures: List[str] = field(default_factory=list)

    def overall_affection(self) -> float:
        raw = (
            self.spark * 0.48
            + self.comfort * 0.28
            + self.trust * 0.24
            - self.awkwardness * 0.32
            - self.resentment * 0.55
        )
        return round(max(0.0, min(100.0, raw)), 2)

    def platonic_warmth(self) -> float:
        raw = self.comfort * 0.55 + self.trust * 0.45 - self.resentment * 0.50 - self.awkwardness * 0.20
        return round(max(0.0, min(100.0, raw)), 2)

    def remember_outfit(self, signature_key: str) -> int:
        """Return how many recent dates target already wore `signature_key`, then append it."""
        prior = sum(1 for sig in self.seen_outfit_signatures[-4:] if sig == signature_key)
        self.seen_outfit_signatures.append(signature_key)
        if len(self.seen_outfit_signatures) > 8:
            self.seen_outfit_signatures = self.seen_outfit_signatures[-8:]
        return prior

    def apply_natural_time_cooling(self, current_slot: int, attachment: AttachmentStyle) -> None:
        slots_since = max(0, current_slot - self.last_seen_slot)
        if slots_since < 12:
            return
        # Awkwardness fades gradually over days apart
        self.awkwardness = max(0.0, round(self.awkwardness - 1.8, 2))
        if attachment == AttachmentStyle.ANXIOUS and self.stage in ROMANTIC_ACTIVE_STAGES:
            # Silence makes anxious crushes worry the other person lost interest
            self.perceived_reciprocity = max(5.0, round(self.perceived_reciprocity - 3.2, 2))
        elif attachment == AttachmentStyle.AVOIDANT:
            # Space helps avoidant residents feel comfortable again
            self.comfort = min(100.0, round(self.comfort + 1.2, 2))

    def record_impression_shift(
        self,
        slot_index: int,
        spark_delta: float,
        comfort_delta: float,
        trust_delta: float,
        awkward_delta: float,
        outward_warmth_cue: float,
        observer_attachment: AttachmentStyle,
        rng: random.Random,
        resentment_delta: float = 0.0,
    ) -> None:
        """Update directional feelings and subjective `perceived_reciprocity` from outward cues only."""
        self.interactions_count += 1
        self.last_seen_slot = int(slot_index)

        profile = ATTACHMENT_PROFILES[observer_attachment]
        # Avoidant pull-back when spark surges very fast early on
        eff_spark_delta = float(spark_delta)
        if observer_attachment == AttachmentStyle.AVOIDANT and self.dates_together <= 2 and spark_delta > 9.0:
            eff_spark_delta *= 0.72
            awkward_delta += 2.0
        elif observer_attachment == AttachmentStyle.HOPELESS_ROMANTIC and spark_delta > 0:
            eff_spark_delta *= 1.18

        self.spark = round(max(0.0, min(100.0, self.spark + eff_spark_delta)), 2)
        self.comfort = round(max(0.0, min(100.0, self.comfort + comfort_delta)), 2)
        self.trust = round(max(0.0, min(100.0, self.trust + trust_delta)), 2)
        self.awkwardness = round(max(0.0, min(100.0, self.awkwardness + awkward_delta)), 2)
        self.resentment = round(max(0.0, min(100.0, self.resentment + resentment_delta)), 2)

        # Subjective perception of whether *they* like *me*: noisy reading of outward cue + attachment bias
        bias_pts = profile.idealization_bias * 34.0
        noise_pts = rng.uniform(-7.5, 7.5)
        awkward_doubt = -self.awkwardness * (0.35 if observer_attachment == AttachmentStyle.ANXIOUS else 0.14)
        target_signal = max(5.0, min(98.0, outward_warmth_cue + bias_pts + noise_pts + awkward_doubt))
        self.perceived_reciprocity = round(
            max(2.0, min(98.0, self.perceived_reciprocity * 0.55 + target_signal * 0.45)),
            2,
        )
        self._refresh_stage_if_non_exclusive()

    def _refresh_stage_if_non_exclusive(self) -> None:
        if self.stage in {RelationshipStage.EXCLUSIVE_PARTNERS, RelationshipStage.EX_PARTNERS}:
            return
        if self.dates_together >= 2 and self.spark >= 34.0 and self.resentment < 35.0:
            self.stage = RelationshipStage.CASUAL_DATING
        elif self.spark >= 22.0 and self.resentment < 30.0:
            self.stage = RelationshipStage.CRUSHING
        elif self.platonic_warmth() >= 36.0:
            self.stage = RelationshipStage.FRIEND
        elif self.interactions_count >= 1:
            self.stage = RelationshipStage.ACQUAINTANCE


def ask_out_acceptance_probability(
    invitee_bond: SubjectiveBond,
    invitee_attachment: AttachmentStyle,
    invitee_mood: float,
    invitee_battery_low: bool,
    invitee_has_exclusive_partner: bool,
) -> float:
    """Probability `[0.0, 0.96]` that an invitee says yes to a date invitation.

    Strictly isolated to the invitee's own subjective state (verified by anti-tell check `T02`).
    """
    if invitee_has_exclusive_partner:
        return 0.0
    if invitee_bond.stage == RelationshipStage.EX_PARTNERS and invitee_bond.resentment >= 25.0:
        return 0.02
    if invitee_battery_low:
        return 0.08

    affection = invitee_bond.overall_affection()
    # Friendly open-mindedness on a first ask if no major awkwardness/resentment yet
    first_date_curiosity = 16.0 if invitee_bond.dates_together == 0 and invitee_bond.interactions_count >= 1 else 0.0
    score = affection + first_date_curiosity + (invitee_mood - 0.5) * 22.0

    if invitee_attachment == AttachmentStyle.AVOIDANT:
        score -= 9.0
    elif invitee_attachment == AttachmentStyle.HOPELESS_ROMANTIC:
        score += 8.0

    if invitee_bond.icks_triggered_by_target >= 2:
        score -= 24.0

    raw_prob = 0.14 + (score / 105.0) * 0.82
    return round(max(0.02, min(0.96, raw_prob)), 4)


class FeelingsLedger:
    """Stores all directional `SubjectiveBond` records held by one resident."""

    def __init__(self, owner_id: str) -> None:
        self.owner_id = owner_id
        self.bonds: Dict[str, SubjectiveBond] = {}

    def bond_toward(self, target_id: str) -> SubjectiveBond:
        if target_id == self.owner_id:
            raise ValueError("Resident cannot hold romantic bond toward self")
        b = self.bonds.get(target_id)
        if b is None:
            b = SubjectiveBond(target_id=target_id)
            self.bonds[target_id] = b
        return b

    def known_bond(self, target_id: str) -> Optional[SubjectiveBond]:
        return self.bonds.get(target_id)

    def top_romantic_prospects(self, min_spark: float = 16.0, limit: int = 5) -> List[SubjectiveBond]:
        eligible = [
            b
            for b in self.bonds.values()
            if b.spark >= min_spark
            and b.resentment < 40.0
            and b.declined_invites_in_a_row < 2
            and b.stage != RelationshipStage.EX_PARTNERS
        ]
        eligible.sort(
            key=lambda b: (b.overall_affection() * 0.7 + b.perceived_reciprocity * 0.3, b.target_id),
            reverse=True,
        )
        return eligible[:limit]

    def closest_platonic_friends(self, min_warmth: float = 28.0, limit: int = 5) -> List[SubjectiveBond]:
        friends = [
            b
            for b in self.bonds.values()
            if b.stage in {RelationshipStage.FRIEND, RelationshipStage.ACQUAINTANCE}
            and b.platonic_warmth() >= min_warmth
        ]
        friends.sort(key=lambda b: (b.platonic_warmth(), b.target_id), reverse=True)
        return friends[:limit]

    def decay_all(self, current_slot: int, attachment: AttachmentStyle) -> None:
        for b in self.bonds.values():
            b.apply_natural_time_cooling(current_slot, attachment)
