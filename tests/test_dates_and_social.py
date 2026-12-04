"""Tests for friend circles, couple formation/breakups, date invitations, and asymmetric date resolution."""

from __future__ import annotations

import random
import unittest

from sunharbor.calendar import Season, TimeSlot, WeatherKind
from sunharbor.careers import CashLedger
from sunharbor.dates import (
    ScheduledDate,
    resolve_casual_meet_cute,
    resolve_scheduled_date,
    try_propose_date,
)
from sunharbor.feelings import RelationshipStage
from sunharbor.person import generate_resident
from sunharbor.social import SocialGraph, seed_platonic_circle_warmth
from sunharbor.traits import DealbreakerIck
from sunharbor.venues import VENUE_CATALOG


class TestDatesAndSocialGraph(unittest.TestCase):
    def test_circle_seeding_meet_cute_and_date_bill_conservation(self) -> None:
        rng = random.Random(123)
        r_a = generate_resident(0, rng)
        r_b = generate_resident(1, rng)
        ledger = CashLedger()
        ledger.record_inflow("initial_savings", r_a.cash + r_b.cash)

        social = SocialGraph()
        social.enroll_in_circle("circle_sketch", r_a.person_id)
        social.enroll_in_circle("circle_sketch", r_b.person_id)
        seed_platonic_circle_warmth(social, {r_a.person_id: r_a.feelings, r_b.person_id: r_b.feelings}, rng)
        self.assertIn(r_b.person_id, social.circle_mates_of(r_a.person_id))

        reactions = []
        dialogues = []
        mc = resolve_casual_meet_cute(
            2, VENUE_CATALOG["driftwood_roastery"], r_a, r_b, rng, reactions, dialogues
        )
        self.assertGreater(mc.spark_a, 0.0)
        self.assertTrue(len(reactions) >= 1)

        # High mutual spark/comfort/trust ensures eager acceptance
        b_to_a = r_b.feelings.bond_toward(r_a.person_id)
        b_to_a.spark = 96.0
        b_to_a.comfort = 92.0
        b_to_a.trust = 90.0
        sched = None
        for attempt in range(5):
            sched = try_propose_date(
                f"d_test_{attempt}", r_a, r_b, social, 2, 6 + attempt, TimeSlot.EVENING, WeatherKind.STARRY_CLEAR, rng, reactions
            )
            if sched is not None:
                break
        self.assertIsNotNone(sched)

        outcome = resolve_scheduled_date(
            sched, r_a, r_b, Season.SPRING, TimeSlot.EVENING, WeatherKind.STARRY_CLEAR,
            social, ledger, rng, reactions, dialogues,
        )
        self.assertTrue(sched.completed)
        self.assertTrue(ledger.is_conserved(r_a.cash + r_b.cash))
        self.assertGreaterEqual(outcome.rating_proposer, 1.0)
        self.assertLessEqual(outcome.rating_invitee, 10.0)

    def test_loud_venue_ick_creates_asymmetric_date_experience(self) -> None:
        rng = random.Random(44)
        arcade_fan = generate_resident(2, rng)
        quiet_poet = generate_resident(3, rng)
        quiet_poet.icks.add(DealbreakerIck.LOUD_CROWDED_SPOTS)
        quiet_poet.traits.pickiness = 0.92
        arcade_fan.icks.clear()

        ledger = CashLedger()
        ledger.record_inflow("initial_savings", arcade_fan.cash + quiet_poet.cash)
        social = SocialGraph()

        sched = ScheduledDate("d_loud", arcade_fan.person_id, quiet_poet.person_id, "pixel_cove_arcade", 10, 4)
        out = resolve_scheduled_date(
            sched, arcade_fan, quiet_poet, Season.SUMMER, TimeSlot.EVENING, WeatherKind.SUNNY,
            social, ledger, rng, [], [],
        )
        self.assertIn(DealbreakerIck.LOUD_CROWDED_SPOTS.value, out.icks_felt_by_invitee)
        self.assertGreater(out.rating_proposer, out.rating_invitee)

    def test_exclusive_couple_and_breakup_transitions(self) -> None:
        rng = random.Random(5)
        ra = generate_resident(4, rng)
        rb = generate_resident(5, rng)
        social = SocialGraph()

        self.assertTrue(social.form_exclusive_couple(ra.person_id, ra.feelings, rb.person_id, rb.feelings, 20, "sunset_pier"))
        self.assertEqual(social.partner_of(ra.person_id), rb.person_id)
        self.assertEqual(ra.feelings.bond_toward(rb.person_id).stage, RelationshipStage.EXCLUSIVE_PARTNERS)

        self.assertTrue(social.dissolve_couple(ra.person_id, ra.feelings, rb.person_id, rb.feelings, 40, "test_split"))
        self.assertIsNone(social.partner_of(ra.person_id))
        self.assertEqual(rb.feelings.bond_toward(ra.person_id).stage, RelationshipStage.EX_PARTNERS)


if __name__ == "__main__":
    unittest.main()
