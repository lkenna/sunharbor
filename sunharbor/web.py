"""Minimal browser-based 2D town client server and debug API for Sunharbor."""

from __future__ import annotations

import json
import mimetypes
import threading
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import parse_qs, urlparse

from sunharbor.calendar import SLOTS_PER_DAY, Season, WeatherKind
from sunharbor.dates import resolve_casual_meet_cute
from sunharbor.memories import MemoryCategory, MemoryTone
from sunharbor.person import Resident
from sunharbor.sim import TownConfig, TownSimulation
from sunharbor.venues import (
    DISTRICT_HOME_ANCHORS,
    VENUE_CATALOG,
    Coord,
    VenueSpec,
    VisibleResident,
    mood_to_visible_band,
)
from sunharbor.wardrobe import GIFT_CATALOG

STATIC_DIR = Path(__file__).resolve().parent / "static"


class TownWebSession:
    """Thread-safe game session backing the minimal top-down browser client."""

    def __init__(
        self,
        seed: int = 42,
        population_size: int = 10,
        player_name: str = "Alex Harbor",
    ) -> None:
        self._lock = threading.RLock()
        self.default_player_name = player_name
        self.events: List[Dict[str, Any]] = []
        self.sim: TownSimulation
        self.player: Resident
        self.reset(seed=seed, population_size=population_size, player_name=player_name)

    def reset(
        self,
        seed: int = 42,
        population_size: int = 10,
        player_name: Optional[str] = None,
    ) -> Dict[str, Any]:
        with self._lock:
            pname = (player_name or self.default_player_name).strip() or "Alex Harbor"
            pop = max(4, min(48, int(population_size)))
            self.sim = TownSimulation(
                TownConfig(seed=int(seed), population_size=pop, start_season=Season.SPRING)
            )
            self.player = self.sim.spawn_human_resident(pname, age=27)
            # Spawn player in the central cobble plaza outside Driftwood Roastery
            spawn: Coord = (20, 18)
            if not self.sim.town_map.is_walkable(spawn):
                spawn = DISTRICT_HOME_ANCHORS[self.player.home_district]
            self.player.pos = spawn
            self.player.current_activity = "exploring_town"
            self.events = []
            # Advance one initial slot so townspeople disperse into morning routines
            self._advance_slots_locked(1, announce=False)
            self._log_event("system", f"Welcome to Sunharbor, {self.player.full_name}!")
            return self.state_snapshot(debug=False)

    def _log_event(self, kind: str, text: str, extra: Optional[Dict[str, Any]] = None) -> None:
        entry: Dict[str, Any] = {
            "slot": self.sim.clock.slot_index,
            "day": self.sim.clock.day_of_season + 1,
            "time_slot": self.sim.clock.current_slot.value,
            "kind": kind,
            "text": text,
        }
        if extra:
            entry.update(extra)
        self.events.append(entry)
        if len(self.events) > 60:
            self.events = self.events[-60:]

    def bootstrap_payload(self) -> Dict[str, Any]:
        with self._lock:
            tmap = self.sim.town_map
            tiles = [[tmap.tiles[y][x].value for x in range(tmap.width)] for y in range(tmap.height)]
            venues = []
            for spec in VENUE_CATALOG.values():
                x0, y0, x1, y1 = spec.interior_bounds
                venues.append(
                    {
                        "venue_id": spec.venue_id,
                        "name": spec.name,
                        "category": spec.category.value,
                        "district": spec.district.value,
                        "door_pos": [spec.door_pos[0], spec.door_pos[1]],
                        "interior_bounds": [x0, y0, x1, y1],
                        "cost_per_person": spec.cost_per_person,
                        "is_outdoor": spec.is_outdoor,
                        "dress_code_tier": spec.dress_code_tier,
                        "intimacy_rating": spec.intimacy_rating,
                        "noise_level": spec.noise_level,
                        "open_slots": [s.value for s in spec.open_slots],
                        "signature_treat": spec.signature_treat,
                    }
                )
            gifts = [
                {
                    "gift_id": g.gift_id,
                    "name": g.name,
                    "price": g.price,
                    "is_cliche_generic": g.is_cliche_generic,
                }
                for g in GIFT_CATALOG.values()
            ]
            districts = {k.value: [v[0], v[1]] for k, v in DISTRICT_HOME_ANCHORS.items()}
            return {
                "width": tmap.width,
                "height": tmap.height,
                "tiles": tiles,
                "venues": venues,
                "gifts": gifts,
                "district_anchors": districts,
                "weathers": [w.value for w in WeatherKind],
            }

    def _public_appearances(self) -> List[VisibleResident]:
        appearances: List[VisibleResident] = []
        for res in self.sim.residents:
            if res.person_id == self.player.person_id:
                continue
            vid = self.sim.town_map.venue_at(res.pos)
            appearances.append(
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
        return appearances

    def state_snapshot(self, debug: bool = False) -> Dict[str, Any]:
        with self._lock:
            tmap = self.sim.town_map
            clock = self.sim.clock
            appearances = self._public_appearances()
            viewport = tmap.capture_viewport(
                slot_index=clock.slot_index,
                observer_id=self.player.person_id,
                observer_pos=self.player.pos,
                all_public_appearances=appearances,
                sight_radius=12,
            )
            visible_ids = {vr.person_id for vr in viewport.visible_residents}
            player_vid = tmap.venue_at(self.player.pos)
            fest = clock.active_festival()

            npcs_payload: List[Dict[str, Any]] = []
            for res in self.sim.residents:
                if res.person_id == self.player.person_id:
                    continue
                in_los = res.person_id in visible_ids
                dist = abs(res.pos[0] - self.player.pos[0]) + abs(res.pos[1] - self.player.pos[1])
                same_venue = player_vid is not None and tmap.venue_at(res.pos) == player_vid
                can_interact = in_los and (dist <= 3 or same_venue)

                my_bond = self.player.feelings.bond_toward(res.person_id)
                entry: Dict[str, Any] = {
                    "person_id": res.person_id,
                    "full_name": res.full_name,
                    "age": res.age,
                    "pronouns": res.pronouns,
                    "job_title": res.job.title,
                    "pos": [res.pos[0], res.pos[1]],
                    "venue_id": tmap.venue_at(res.pos),
                    "in_los": in_los,
                    "can_interact": can_interact,
                    "activity": res.current_activity,
                    "appearing_with_id": res.appearing_with_id,
                    "outfit_aesthetic": res.closet.current_ensemble.dominant_aesthetic.value,
                    "mood_band": mood_to_visible_band(res.mood, res.voice.is_low()),
                    "partner_id": self.sim.social.partner_of(res.person_id),
                    "epistemic": {
                        "stage": my_bond.stage.value,
                        "spark": my_bond.spark,
                        "comfort": my_bond.comfort,
                        "trust": my_bond.trust,
                        "awkwardness": my_bond.awkwardness,
                        "perceived_reciprocity": my_bond.perceived_reciprocity,
                        "overall_affection": my_bond.overall_affection(),
                        "interactions_count": my_bond.interactions_count,
                        "dates_together": my_bond.dates_together,
                        "known_interests": sorted(t.value for t in my_bond.known_interests),
                        "known_icks": sorted(i.value for i in my_bond.known_icks),
                        "known_love_language": (
                            my_bond.known_love_language.value if my_bond.known_love_language else None
                        ),
                    },
                }
                if debug:
                    their_bond = res.feelings.bond_toward(self.player.person_id)
                    entry["debug_ground_truth"] = {
                        "cash": res.cash,
                        "mood_exact": res.mood,
                        "battery": round(res.voice.battery, 3),
                        "attachment_style": res.attachment_style.value,
                        "love_language": res.love_language.value,
                        "primary_vibe": res.primary_vibe.value,
                        "true_interests": sorted(t.value for t in res.interests),
                        "true_icks": sorted(i.value for i in res.icks),
                        "their_feelings_toward_player": {
                            "stage": their_bond.stage.value,
                            "spark": their_bond.spark,
                            "comfort": their_bond.comfort,
                            "trust": their_bond.trust,
                            "awkwardness": their_bond.awkwardness,
                            "resentment": their_bond.resentment,
                            "overall_affection": their_bond.overall_affection(),
                        },
                    }
                npcs_payload.append(entry)

            upcoming_dates = []
            for d in self.sim.scheduled_dates:
                if not d.completed and not d.cancelled:
                    if d.proposer_id == self.player.person_id or d.invitee_id == self.player.person_id:
                        other_id = d.invitee_id if d.proposer_id == self.player.person_id else d.proposer_id
                        other = self.sim.residents_by_id.get(other_id)
                        upcoming_dates.append(
                            {
                                "date_id": d.date_id,
                                "partner_id": other_id,
                                "partner_name": other.full_name if other else other_id,
                                "venue_id": d.venue_id,
                                "venue_name": VENUE_CATALOG[d.venue_id].name,
                                "scheduled_slot_index": d.scheduled_slot_index,
                                "slots_until": max(0, d.scheduled_slot_index - clock.slot_index),
                            }
                        )

            total_cash = self.sim.total_circulating_cash()
            payload: Dict[str, Any] = {
                "clock": {
                    "slot_index": clock.slot_index,
                    "day_of_season": clock.day_of_season + 1,
                    "day_of_week": clock.day_of_week.value,
                    "week_number": clock.week_number,
                    "season": clock.season.value,
                    "time_slot": clock.current_slot.value,
                    "weather": clock.weather.value,
                    "festival": fest.name if fest else None,
                },
                "player": {
                    "person_id": self.player.person_id,
                    "full_name": self.player.full_name,
                    "pos": [self.player.pos[0], self.player.pos[1]],
                    "venue_id": player_vid,
                    "venue_name": VENUE_CATALOG[player_vid].name if player_vid else None,
                    "cash": self.player.cash,
                    "mood": self.player.mood,
                    "battery": round(self.player.voice.battery, 2),
                    "outfit_aesthetic": self.player.closet.current_ensemble.dominant_aesthetic.value,
                    "upcoming_dates": upcoming_dates,
                },
                "npcs": npcs_payload,
                "events": list(self.events[-20:]),
                "town_stats": {
                    "seed": self.sim.config.seed,
                    "npc_count": len(npcs_payload),
                    "exclusive_couples": len(self.sim.social.active_couples()),
                    "dates_completed": len(self.sim.completed_dates),
                    "circulating_cash": total_cash,
                    "cash_conserved": self.sim.ledger.is_conserved(total_cash),
                    "ledger_discrepancy": self.sim.ledger.discrepancy(total_cash),
                },
            }
            return payload

    def move_player(
        self,
        dx: Optional[int] = None,
        dy: Optional[int] = None,
        target_x: Optional[int] = None,
        target_y: Optional[int] = None,
        debug: bool = False,
    ) -> Dict[str, Any]:
        with self._lock:
            tmap = self.sim.town_map
            path_taken: List[List[int]] = []
            moved = False

            if target_x is not None and target_y is not None:
                goal: Coord = (int(target_x), int(target_y))
                route = tmap.find_path(self.player.pos, goal, max_expansions=1600)
                if route:
                    self.player.pos = route[-1]
                    path_taken = [[p[0], p[1]] for p in route]
                    moved = True
            elif dx is not None and dy is not None:
                step_dx = max(-1, min(1, int(dx)))
                step_dy = max(-1, min(1, int(dy)))
                cand: Coord = (self.player.pos[0] + step_dx, self.player.pos[1] + step_dy)
                if tmap.is_walkable(cand):
                    self.player.pos = cand
                    path_taken = [[cand[0], cand[1]]]
                    moved = True

            vid = tmap.venue_at(self.player.pos)
            self.player.current_activity = f"at_venue:{vid}" if vid else "exploring_town"
            snap = self.state_snapshot(debug=debug)
            snap["move_result"] = {"moved": moved, "path": path_taken}
            return snap

    def _advance_slots_locked(self, slots: int, announce: bool = True) -> List[Dict[str, Any]]:
        notes: List[Dict[str, Any]] = []
        count = max(1, min(28, int(slots)))
        for _ in range(count):
            prev_dates = len(self.sim.completed_dates)
            outcomes = self.sim.step_slot()
            # Keep player activity synced to current tile if not pulled onto a scheduled date
            if not self.player.current_activity.startswith("on_date:"):
                vid = self.sim.town_map.venue_at(self.player.pos)
                self.player.current_activity = f"at_venue:{vid}" if vid else "exploring_town"
            if announce:
                for out in outcomes:
                    pa = self.sim.residents_by_id[out.proposer_id].full_name
                    pb = self.sim.residents_by_id[out.invitee_id].full_name
                    vname = VENUE_CATALOG[out.venue_id].name
                    msg = (
                        f"Date @ {vname}: {pa} ({out.rating_proposer}/10) & "
                        f"{pb} ({out.rating_invitee}/10) [${out.total_tab_dollars}]"
                    )
                    if out.became_exclusive:
                        msg += " — Now Exclusive!"
                    self._log_event("date", msg)
                    notes.append({"kind": "date", "text": msg})
                if prev_dates == len(self.sim.completed_dates):
                    self._log_event(
                        "clock",
                        f"Advanced to Day {self.sim.clock.day_of_season + 1} ({self.sim.clock.current_slot.value.replace('_', ' ')})",
                    )
        self.sim.db.sync_residents(self.sim.residents)
        return notes

    def step_time(self, slots: int = 1, debug: bool = False) -> Dict[str, Any]:
        with self._lock:
            notes = self._advance_slots_locked(slots, announce=True)
            snap = self.state_snapshot(debug=debug)
            snap["step_notes"] = notes
            return snap

    def interact_with_npc(
        self,
        npc_id: str,
        action: str,
        gift_id: Optional[str] = None,
        debug: bool = False,
    ) -> Dict[str, Any]:
        with self._lock:
            npc = self.sim.residents_by_id.get(npc_id)
            if npc is None or npc.person_id == self.player.person_id:
                return {"ok": False, "error": "Unknown town resident."}

            tmap = self.sim.town_map
            dist = abs(npc.pos[0] - self.player.pos[0]) + abs(npc.pos[1] - self.player.pos[1])
            p_vid = tmap.venue_at(self.player.pos)
            same_venue = p_vid is not None and tmap.venue_at(npc.pos) == p_vid
            in_los = same_venue or (dist <= 12 and tmap.has_line_of_sight(self.player.pos, npc.pos))
            if not in_los or (dist > 3 and not same_venue):
                return {
                    "ok": False,
                    "error": f"Walk closer to {npc.full_name} first (must be nearby with clear line-of-sight).",
                }

            venue: VenueSpec = VENUE_CATALOG.get(p_vid or "driftwood_roastery", next(iter(VENUE_CATALOG.values())))
            result_msg = ""
            dialogue_line = ""

            if action == "chat":
                reactions: List[int] = []
                dialogues: List[Tuple[int, str, str, str, str, int]] = []
                mc = resolve_casual_meet_cute(
                    slot_index=self.sim.clock.slot_index,
                    venue=venue,
                    person_a=self.player,
                    person_b=npc,
                    rng=self.sim.rng,
                    reaction_sink_ms=reactions,
                    dialogue_sink=dialogues,
                )
                dialogue_line = mc.sample_line
                topic_note = f" Shared interest spotted: {mc.shared_topic.replace('_', ' ')}!" if mc.shared_topic else ""
                result_msg = f"Chatted with {npc.full_name} (+{mc.spark_a:.1f} spark).{topic_note}"
                self._log_event("chat", f"{self.player.full_name} & {npc.full_name}: \"{dialogue_line}\"")

            elif action == "gift":
                gdef = GIFT_CATALOG.get(gift_id or "")
                if gdef is None:
                    return {"ok": False, "error": "Choose a valid gift item."}
                if self.player.cash < gdef.price:
                    return {"ok": False, "error": f"Need ${gdef.price} for {gdef.name} (you have ${self.player.cash})."}

                self.player.cash -= gdef.price
                self.sim.ledger.record_outflow("gift_purchases", gdef.price)
                self.player.gifts_given += 1
                npc.gifts_received += 1

                overlap = len(set(gdef.matched_interests) & npc.interests)
                ll_bonus = 5.0 if gdef.matched_love_language == npc.love_language else 0.0
                cliche_pen = -5.5 if gdef.is_cliche_generic else 0.0
                delight = max(1.5, gdef.base_delight + overlap * 6.5 + ll_bonus + cliche_pen)

                my_bond = self.player.feelings.bond_toward(npc.person_id)
                their_bond = npc.feelings.bond_toward(self.player.person_id)
                if overlap > 0:
                    matched_tag = sorted(set(gdef.matched_interests) & npc.interests, key=lambda t: t.value)[0]
                    my_bond.known_interests.add(matched_tag)
                if gdef.matched_love_language == npc.love_language:
                    my_bond.known_love_language = npc.love_language

                their_bond.record_impression_shift(
                    slot_index=self.sim.clock.slot_index,
                    spark_delta=delight * 0.45,
                    comfort_delta=delight * 0.35,
                    trust_delta=3.0,
                    awkward_delta=2.5 if gdef.is_cliche_generic else 0.0,
                    outward_warmth_cue=min(95.0, 42.0 + delight * 2.2),
                    observer_attachment=npc.attachment_style,
                    rng=self.sim.rng,
                )
                my_bond.record_impression_shift(
                    slot_index=self.sim.clock.slot_index,
                    spark_delta=2.5,
                    comfort_delta=3.0,
                    trust_delta=2.0,
                    awkward_delta=0.0,
                    outward_warmth_cue=min(95.0, 40.0 + delight * 2.1),
                    observer_attachment=self.player.attachment_style,
                    rng=self.sim.rng,
                )
                if npc.scrapbook is not None:
                    npc.scrapbook.record_memory(
                        self.sim.clock.slot_index,
                        MemoryCategory.GIFT_MOMENT,
                        MemoryTone.BUTTERFLIES if delight >= 16.0 else MemoryTone.WARM_COZY,
                        self.player.person_id,
                        venue.venue_id,
                        f"Received {gdef.name} from {self.player.full_name}",
                        vividness=76.0,
                    )
                dialogue_line = (
                    f"Wait—you got me {gdef.name}? How did you know I love that!"
                    if overlap > 0
                    else f"Aw, thank you for the {gdef.name}—that's really sweet of you."
                )
                result_msg = f"Gave {gdef.name} (${gdef.price}) to {npc.full_name}."
                self._log_event("gift", f"Gave {gdef.name} to {npc.full_name} (${gdef.price}).")

            elif action == "ask_out":
                sched = None
                for ahead in (1, 2, 3):
                    sched = self.sim.human_ask_out(self.player.person_id, npc.person_id, days_ahead=ahead)
                    if sched is not None:
                        break
                    # Stop trying extra days if invitee declined rather than having a slot conflict
                    cur_in_day = self.sim.clock.slot_index % SLOTS_PER_DAY
                    slot_cand = (self.sim.clock.slot_index - cur_in_day) + ahead * SLOTS_PER_DAY + 2
                    if not (
                        self.sim.has_date_at_slot(self.player.person_id, slot_cand)
                        or self.sim.has_date_at_slot(npc.person_id, slot_cand)
                    ):
                        break

                if sched is not None:
                    v_booked = VENUE_CATALOG[sched.venue_id].name
                    dialogue_line = f"I'd love that! Let's meet at {v_booked} tomorrow evening."
                    result_msg = f"Date booked with {npc.full_name} at {v_booked}!"
                    self._log_event("invite", result_msg)
                else:
                    dialogue_line = "You're sweet to ask, I'm just not quite ready for a date yet—let's hang out more first!"
                    result_msg = f"{npc.full_name} wasn't ready to say yes yet (chat more to build spark & comfort)."
                    self._log_event("invite", f"Asked out {npc.full_name} — polite rain-check.")
            else:
                return {"ok": False, "error": f"Unsupported action '{action}'."}

            snap = self.state_snapshot(debug=debug)
            snap["ok"] = True
            snap["interaction"] = {
                "npc_id": npc.person_id,
                "npc_name": npc.full_name,
                "action": action,
                "dialogue": dialogue_line,
                "summary": result_msg,
            }
            return snap

    def debug_command(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        with self._lock:
            cmd = str(payload.get("cmd", ""))
            if cmd == "teleport":
                vid = payload.get("venue_id")
                if vid and str(vid) in VENUE_CATALOG:
                    self.sim.human_visit_venue(self.player.person_id, str(vid))
                    self._log_event("debug", f"Teleported to {VENUE_CATALOG[str(vid)].name}.")
                elif "x" in payload and "y" in payload:
                    pt: Coord = (int(payload["x"]), int(payload["y"]))
                    if self.sim.town_map.is_walkable(pt):
                        self.player.pos = pt
                        v_at = self.sim.town_map.venue_at(pt)
                        self.player.current_activity = f"at_venue:{v_at}" if v_at else "exploring_town"
                        self._log_event("debug", f"Teleported to ({pt[0]}, {pt[1]}).")
            elif cmd == "grant_cash":
                amt = max(1, min(5000, int(payload.get("amount", 100))))
                self.player.cash += amt
                self.sim.ledger.record_inflow("debug_grant", amt)
                self._log_event("debug", f"Granted +${amt} to player (ledger-conserved).")
            elif cmd == "set_weather":
                wval = str(payload.get("weather", ""))
                valid = {w.value: w for w in WeatherKind}
                if wval in valid:
                    self.sim.clock.weather = valid[wval]
                    self._log_event("debug", f"Forced weather to {wval}.")
            elif cmd == "reset":
                seed = int(payload.get("seed", self.sim.config.seed))
                pop = int(payload.get("pop", len(self.sim.residents) - 1))
                self.reset(seed=seed, population_size=pop)
                return {"ok": True, **self.state_snapshot(debug=True)}
            else:
                return {"ok": False, "error": f"Unknown debug cmd '{cmd}'."}

            return {"ok": True, **self.state_snapshot(debug=True)}


class SunharborHTTPServer(ThreadingHTTPServer):
    allow_reuse_address = True

    def __init__(self, server_address: Tuple[str, int], session: TownWebSession) -> None:
        self.session = session
        super().__init__(server_address, SunharborRequestHandler)


class SunharborRequestHandler(BaseHTTPRequestHandler):
    server: SunharborHTTPServer

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A003
        # Keep stdout quiet during automated tests and interactive play
        return

    def _send_json(self, data: Dict[str, Any], status: int = HTTPStatus.OK) -> None:
        raw = json.dumps(data).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(raw)

    def _send_static(self, rel_name: str) -> None:
        safe_path = (STATIC_DIR / rel_name).resolve()
        if not str(safe_path).startswith(str(STATIC_DIR.resolve())) or not safe_path.is_file():
            self.send_error(HTTPStatus.NOT_FOUND, "Static asset not found")
            return
        body = safe_path.read_bytes()
        ctype, _ = mimetypes.guess_type(str(safe_path))
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", ctype or "application/octet-stream")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _read_json_body(self) -> Dict[str, Any]:
        length = int(self.headers.get("Content-Length", "0") or "0")
        if length <= 0:
            return {}
        raw = self.rfile.read(length)
        return json.loads(raw.decode("utf-8"))

    def do_GET(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        qs = parse_qs(parsed.query)
        debug = qs.get("debug", ["0"])[0] in {"1", "true", "yes"}

        if parsed.path in {"/", "/index.html"}:
            self._send_static("index.html")
            return
        if parsed.path.startswith("/static/"):
            self._send_static(parsed.path[len("/static/") :])
            return
        if parsed.path == "/api/bootstrap":
            self._send_json(self.server.session.bootstrap_payload())
            return
        if parsed.path == "/api/state":
            self._send_json(self.server.session.state_snapshot(debug=debug))
            return
        self.send_error(HTTPStatus.NOT_FOUND, "Unknown route")

    def do_POST(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        try:
            body = self._read_json_body()
        except Exception as exc:  # noqa: BLE001
            self._send_json({"ok": False, "error": f"Invalid JSON: {exc}"}, status=HTTPStatus.BAD_REQUEST)
            return

        debug = bool(body.get("debug", False))
        if parsed.path == "/api/move":
            res = self.server.session.move_player(
                dx=body.get("dx"),
                dy=body.get("dy"),
                target_x=body.get("target_x"),
                target_y=body.get("target_y"),
                debug=debug,
            )
            self._send_json(res)
            return
        if parsed.path == "/api/step":
            res = self.server.session.step_time(slots=int(body.get("slots", 1)), debug=debug)
            self._send_json(res)
            return
        if parsed.path == "/api/interact":
            res = self.server.session.interact_with_npc(
                npc_id=str(body.get("npc_id", "")),
                action=str(body.get("action", "chat")),
                gift_id=body.get("gift_id"),
                debug=debug,
            )
            status = HTTPStatus.OK if res.get("ok", True) else HTTPStatus.BAD_REQUEST
            self._send_json(res, status=status)
            return
        if parsed.path == "/api/debug":
            res = self.server.session.debug_command(body)
            status = HTTPStatus.OK if res.get("ok", True) else HTTPStatus.BAD_REQUEST
            self._send_json(res, status=status)
            return
        self.send_error(HTTPStatus.NOT_FOUND, "Unknown POST route")


def run_web_server(
    host: str = "127.0.0.1",
    port: int = 8787,
    seed: int = 42,
    population_size: int = 10,
    player_name: str = "Alex Harbor",
) -> None:
    session = TownWebSession(seed=seed, population_size=population_size, player_name=player_name)
    httpd = SunharborHTTPServer((host, port), session)
    actual_host, actual_port = httpd.server_address[:2]
    print(f"Sunharbor browser client live at http://{actual_host}:{actual_port} (seed={seed}, npcs={population_size})")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        httpd.server_close()
