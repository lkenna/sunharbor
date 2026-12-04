"""Tests for the 16-check QA gate and all `sunharbor` CLI subcommands."""

from __future__ import annotations

import io
import json
import unittest
from contextlib import redirect_stdout

from sunharbor.cli import main
from sunharbor.gate import run_realism_gate


class TestGateAndCli(unittest.TestCase):
    def test_realism_gate_passes_all_sixteen_checks(self) -> None:
        report = run_realism_gate(seed=42, weeks=4, population_size=38)
        failures = [f"{r.check_id}:{r.detail}" for r in report.results if not r.passed]
        self.assertEqual(failures, [], f"Failed gate checks: {failures}")
        self.assertTrue(report.passed_all)
        self.assertEqual(len(report.results), 16)

    def test_all_cli_subcommands_run_cleanly(self) -> None:
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc_sim = main(["sim", "--seed", "19", "--pop", "20", "--weeks", "1", "--days", "0", "--json"])
        self.assertEqual(rc_sim, 0)
        parsed = json.loads(buf.getvalue())
        self.assertTrue(parsed["cash_conserved"])

        for argv in (
            ["venues"],
            ["compatibility", "--seed", "19", "--pop", "16", "--index-a", "0", "--index-b", "3"],
            ["residents", "--seed", "19", "--pop", "18", "--days", "4", "--limit", "6"],
            ["dates", "--seed", "19", "--pop", "20", "--days", "8", "--limit", "5"],
            ["couples", "--seed", "19", "--pop", "24", "--weeks", "3"],
        ):
            out = io.StringIO()
            with redirect_stdout(out):
                rc = main(argv)
            self.assertEqual(rc, 0)
            self.assertTrue(len(out.getvalue().strip()) > 0)


if __name__ == "__main__":
    unittest.main()
