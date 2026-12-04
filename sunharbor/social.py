"""Friend circles, mutual-friend introductions, platonic support catch-ups, and exclusive couple registry."""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from typing import Dict, Iterable, List, Mapping, Optional, Sequence, Set, Tuple

from sunharbor.feelings import FeelingsLedger, RelationshipStage


FOUNDING_CIRCLE_SPECS: Tuple[Tuple[str, str, str], ...] = (
    ("circle_sketch", "Old Town Sketch & Zine Club", "page_and_press"),
    ("circle_tidepool", "Harbor Kayakers & Naturalists", "sunset_pier"),
    ("circle_bakers", "Maple Commons Morning Crew", "hearthside_bakery"),
    ("circle_vinyl", "Late-Shift Vinyl & Jazz Listeners", "blue_note_lounge"),
    ("circle_climbers", "Cragstone Belay Regulars", "cragstone_gym"),
    ("circle_gallery", "Saltlight Supporters Circle", "saltlight_gallery"),
)


@dataclass
class FriendCircle:
    circle_id: str
    name: str
    favorite_venue_id: str
    member_ids: List[str] = field(default_factory=list)

    def add_member(self, person_id: str) -> None:
        if person_id not in self.member_ids:
            self.member_ids.append(person_id)


@dataclass(frozen=True)
class CoupleRecord:
    partner_a: str
    partner_b: str
    formed_slot: int
    venue_id: str


@dataclass(frozen=True)
class BreakupRecord:
    partner_a: str
    partner_b: str
    ended_slot: int
    initiator_id: str
    reason: str


class SocialGraph:
    """Manages neighborhood friend circles, platonic support hangouts, and exclusive couples."""

    def __init__(self) -> None:
        self.circles: Dict[str, FriendCircle] = {
            cid: FriendCircle(circle_id=cid, name=cname, favorite_venue_id=v_id)
            for cid, cname, v_id in FOUNDING_CIRCLE_SPECS
        }
        self.person_circles: Dict[str, List[str]] = {}
        self.partners: Dict[str, str] = {}
        self.couple_records: Dict[Tuple[str, str], CoupleRecord] = {}
        self.breakup_history: List[BreakupRecord] = []

    def enroll_in_circle(self, circle_id: str, person_id: str) -> bool:
        circle = self.circles.get(circle_id)
        if circle is None:
            return False
        circle.add_member(person_id)
        lst = self.person_circles.setdefault(person_id, [])
        if circle_id not in lst:
            lst.append(circle_id)
        return True

    def circle_mates_of(self, person_id: str) -> Set[str]:
        mates: Set[str] = set()
        for cid in self.person_circles.get(person_id, ()):
            circle = self.circles.get(cid)
            if circle is not None:
                for mid in circle.member_ids:
                    if mid != person_id:
                        mates.add(mid)
        return mates

    def shared_circles(self, person_a: str, person_b: str) -> List[str]:
        ca = set(self.person_circles.get(person_a, ()))
        cb = set(self.person_circles.get(person_b, ()))
        return sorted(ca & cb)

    def partner_of(self, person_id: str) -> Optional[str]:
        return self.partners.get(person_id)

    def is_partnered(self, person_id: str) -> bool:
        return person_id in self.partners

    def active_couples(self) -> List[CoupleRecord]:
        return list(self.couple_records.values())

    def form_exclusive_couple(
        self,
        person_a: str,
        ledger_a: FeelingsLedger,
        person_b: str,
        ledger_b: FeelingsLedger,
        slot_index: int,
        venue_id: str,
    ) -> bool:
        if person_a == person_b or self.is_partnered(person_a) or self.is_partnered(person_b):
            return False
        key = (min(person_a, person_b), max(person_a, person_b))
        self.partners[person_a] = person_b
        self.partners[person_b] = person_a
        self.couple_records[key] = CoupleRecord(
            partner_a=key[0],
            partner_b=key[1],
            formed_slot=int(slot_index),
            venue_id=venue_id,
        )
        ledger_a.bond_toward(person_b).stage = RelationshipStage.EXCLUSIVE_PARTNERS
        ledger_b.bond_toward(person_a).stage = RelationshipStage.EXCLUSIVE_PARTNERS
        return True

    def dissolve_couple(
        self,
        initiator_id: str,
        ledger_initiator: FeelingsLedger,
        partner_id: str,
        ledger_partner: FeelingsLedger,
        slot_index: int,
        reason: str = "drifted_apart",
    ) -> bool:
        if self.partners.get(initiator_id) != partner_id:
            return False
        key = (min(initiator_id, partner_id), max(initiator_id, partner_id))
        self.partners.pop(initiator_id, None)
        self.partners.pop(partner_id, None)
        self.couple_records.pop(key, None)

        b_init = ledger_initiator.bond_toward(partner_id)
        b_part = ledger_partner.bond_toward(initiator_id)
        b_init.stage = RelationshipStage.EX_PARTNERS
        b_part.stage = RelationshipStage.EX_PARTNERS
        b_init.awkwardness = min(100.0, b_init.awkwardness + 26.0)
        b_part.awkwardness = min(100.0, b_part.awkwardness + 32.0)
        b_part.resentment = min(100.0, b_part.resentment + 18.0)

        self.breakup_history.append(
            BreakupRecord(
                partner_a=key[0],
                partner_b=key[1],
                ended_slot=int(slot_index),
                initiator_id=initiator_id,
                reason=reason,
            )
        )
        return True


def seed_platonic_circle_warmth(
    social: SocialGraph,
    ledgers: Mapping[str, FeelingsLedger],
    rng: random.Random,
) -> None:
    """Give founding friend-circle members baseline platonic comfort & trust (not romantic spark)."""
    for circle in social.circles.values():
        members = circle.member_ids
        for i in range(len(members)):
            for j in range(i + 1, len(members)):
                a_id, b_id = members[i], members[j]
                if a_id not in ledgers or b_id not in ledgers:
                    continue
                ba = ledgers[a_id].bond_toward(b_id)
                bb = ledgers[b_id].bond_toward(a_id)
                ba.comfort = round(rng.uniform(34.0, 56.0), 2)
                ba.trust = round(rng.uniform(36.0, 58.0), 2)
                ba.interactions_count = 3
                ba.stage = RelationshipStage.FRIEND

                bb.comfort = round(rng.uniform(34.0, 56.0), 2)
                bb.trust = round(rng.uniform(36.0, 58.0), 2)
                bb.interactions_count = 3
                bb.stage = RelationshipStage.FRIEND
