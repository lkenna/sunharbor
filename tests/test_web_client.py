"""Tests for the minimal Sunharbor 2D browser town client and debug HTTP API."""

from __future__ import annotations

import json
import threading
import unittest
import urllib.request

from sunharbor.web import SunharborHTTPServer, TownWebSession


class TestSunharborWebClient(unittest.TestCase):
    def test_epistemic_vs_debug_snapshot_and_ledger_conservation(self) -> None:
        session = TownWebSession(seed=42, population_size=8, player_name="Robin")
        snap_normal = session.state_snapshot(debug=False)
        self.assertEqual(snap_normal["town_stats"]["npc_count"], 8)
        self.assertTrue(snap_normal["town_stats"]["cash_conserved"])
        for npc in snap_normal["npcs"]:
            self.assertNotIn("debug_ground_truth", npc)

        snap_dbg = session.state_snapshot(debug=True)
        for npc in snap_dbg["npcs"]:
            self.assertIn("debug_ground_truth", npc)
            self.assertIn("their_feelings_toward_player", npc["debug_ground_truth"])

    def test_walk_interact_debug_and_http_routes(self) -> None:
        session = TownWebSession(seed=7, population_size=6, player_name="Casey")
        httpd = SunharborHTTPServer(("127.0.0.1", 0), session)
        port = httpd.server_address[1]
        thread = threading.Thread(target=httpd.serve_forever, daemon=True)
        thread.start()
        base = f"http://127.0.0.1:{port}"

        try:
            with urllib.request.urlopen(f"{base}/") as resp:
                html = resp.read().decode("utf-8")
                self.assertIn("town-canvas", html)

            with urllib.request.urlopen(f"{base}/api/bootstrap") as resp:
                boot = json.loads(resp.read().decode("utf-8"))
                self.assertEqual(boot["width"], 64)
                self.assertEqual(boot["height"], 42)
                self.assertGreaterEqual(len(boot["venues"]), 13)

            # A* path walk to Driftwood Roastery doorway
            move_req = urllib.request.Request(
                f"{base}/api/move",
                data=json.dumps({"target_x": 18, "target_y": 16}).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(move_req) as resp:
                moved = json.loads(resp.read().decode("utf-8"))
                self.assertTrue(moved["move_result"]["moved"])
                self.assertEqual(moved["player"]["pos"], [18, 16])

            # Teleport adjacent to first NPC, chat, give gift, and verify $0 ledger drift
            first_npc = moved["npcs"][0]
            nx, ny = first_npc["pos"]
            session.debug_command({"cmd": "teleport", "x": nx, "y": ny})
            session.debug_command({"cmd": "grant_cash", "amount": 100})

            chat_res = session.interact_with_npc(first_npc["person_id"], "chat", debug=True)
            self.assertTrue(chat_res["ok"])
            gift_id = boot["gifts"][0]["gift_id"]
            gift_res = session.interact_with_npc(first_npc["person_id"], "gift", gift_id=gift_id, debug=True)
            self.assertTrue(gift_res["ok"])
            self.assertTrue(gift_res["town_stats"]["cash_conserved"])
            self.assertEqual(gift_res["town_stats"]["ledger_discrepancy"], 0)

            stepped = session.step_time(slots=2, debug=True)
            self.assertTrue(stepped["town_stats"]["cash_conserved"])
        finally:
            httpd.shutdown()
            httpd.server_close()


if __name__ == "__main__":
    unittest.main()
