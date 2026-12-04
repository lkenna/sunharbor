"""Tests for multi-week TownSimulation determinism, human avatar hooks, and SQLite checkpoints."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from sunharbor.sim import TownConfig, TownSimulation
from sunharbor.traits import AttachmentStyle, LoveLanguage


class TestSimulationAndStore(unittest.TestCase):
    def test_deterministic_replay_and_cash_conservation(self) -> None:
        cfg = TownConfig(seed=271, population_size=26)
        sim1 = TownSimulation(cfg)
        sim1.run_days(14)
        snap1 = sim1.summary()
        sim1.db.close()

        sim2 = TownSimulation(cfg)
        sim2.run_days(14)
        snap2 = sim2.summary()
        sim2.db.close()

        self.assertEqual(snap1, snap2)
        self.assertTrue(snap1["cash_conserved"])
        self.assertGreater(int(snap1["dates_completed"]), 5)

    def test_human_resident_sovereignty_and_ask_out_hook(self) -> None:
        sim = TownSimulation(TownConfig(seed=58, population_size=18))
        player = sim.spawn_human_resident(
            "Jordan Shore",
            age=29,
            pronouns="they/them",
            attachment_style=AttachmentStyle.SECURE,
            love_language=LoveLanguage.WORDS_OF_AFFIRMATION,
        )
        start_pos = player.pos
        start_cash = player.cash
        sim.run_days(5)

        self.assertEqual(player.pos, start_pos)
        self.assertEqual(player.cash, start_cash)
        self.assertTrue(sim.ledger.is_conserved(sim.total_circulating_cash()))

        self.assertTrue(sim.human_visit_venue(player.person_id, "sunset_pier"))
        unpartnered = [r for r in sim.residents if not r.is_human_controlled and not sim.social.is_partnered(r.person_id)]
        target = unpartnered[0]
        target.voice.battery = 90.0
        bond = target.feelings.bond_toward(player.person_id)
        bond.spark = 96.0
        bond.comfort = 92.0
        bond.trust = 90.0
        booked = None
        for offset in (1, 2, 3, 4):
            booked = sim.human_ask_out(player.person_id, target.person_id, days_ahead=offset)
            if booked is not None:
                break
        self.assertIsNotNone(booked)
        sim.db.close()

    def test_sqlite_wal_persistence_and_checkpoints(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db_path = str(Path(tmp) / "sunharbor.sqlite3")
            sim = TownSimulation(TownConfig(seed=33, population_size=18, db_path=db_path))
            sim.run_days(7)
            snap = sim.summary()
            sim.db.save_checkpoint("week_1", sim.clock.slot_index, snap)

            loaded = sim.db.load_checkpoint("week_1")
            self.assertIsNotNone(loaded)
            self.assertEqual(loaded[0], sim.clock.slot_index)
            self.assertEqual(loaded[1]["circulating_cash"], snap["circulating_cash"])
            sim.db.close()


if __name__ == "__main__":
    unittest.main()
