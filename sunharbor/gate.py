"""16-check realism, safety, epistemic boundary, economy conservation, and determinism QA gate."""

from __future__ import annotations

import ast
import inspect
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Sequence

import sunharbor.activities as activities_mod
from sunharbor.feelings import ask_out_acceptance_probability
from sunharbor.sim import TownConfig, TownSimulation
from sunharbor.traits import ALL_ATTACHMENT_STYLES, MIN_ADULT_AGE
from sunharbor.venues import DISTRICT_HOME_ANCHORS, VENUE_CATALOG, TownMap, VisibleResident
from sunharbor.voice import (
    MIN_SOCIAL_PAUSE_MS,
    contains_disallowed_content,
    enforce_romcom_safety,
)


@dataclass(frozen=True)
class GateCheckResult:
    check_id: str
    category: str
    title: str
    passed: bool
    detail: str


@dataclass(frozen=True)
class GateReport:
    results: Sequence[GateCheckResult]

    @property
    def passed_all(self) -> bool:
        return all(r.passed for r in self.results)

    @property
    def passed_count(self) -> int:
        return sum(1 for r in self.results if r.passed)

    def as_dict(self) -> Dict[str, object]:
        return {
            "passed_all": self.passed_all,
            "passed_count": self.passed_count,
            "total_checks": len(self.results),
            "checks": [
                {
                    "check_id": r.check_id,
                    "category": r.category,
                    "title": r.title,
                    "passed": r.passed,
                    "detail": r.detail,
                }
                for r in self.results
            ],
        }


def _check_adult_romcom_safety(sim: TownSimulation) -> GateCheckResult:
    min_age = min(r.age for r in sim.residents)
    lines = sim.db.query_all_dialogues()
    bad_lines = [ln for ln in lines if contains_disallowed_content(ln)]
    underage_blocked = enforce_romcom_safety("Coffee sounds lovely", speaker_age=17, listener_age=25) is None
    explicit_blocked = enforce_romcom_safety("send nsfw pics", speaker_age=26, listener_age=26) is None
    ok = min_age >= MIN_ADULT_AGE and len(bad_lines) == 0 and underage_blocked and explicit_blocked
    return GateCheckResult(
        "X01",
        "safety",
        "All-adult cast (>= 22) and PG-13 dialogue guardrails",
        ok,
        f"min_age={min_age}, dialogues={len(lines)}, violations={len(bad_lines)}",
    )


def _check_social_pause_floor(sim: TownSimulation) -> GateCheckResult:
    stats = sim.db.query_reaction_stats()
    cnt = int(stats["count"])
    min_ms = int(stats["min_ms"])
    ok = cnt > 0 and min_ms >= MIN_SOCIAL_PAUSE_MS
    return GateCheckResult(
        "T01",
        "anti_tell",
        "Conversational reaction pause floor (>= 220ms)",
        ok,
        f"samples={cnt}, min_ms={min_ms}, floor={MIN_SOCIAL_PAUSE_MS}",
    )


def _check_acceptance_signature_isolation() -> GateCheckResult:
    sig = inspect.signature(ask_out_acceptance_probability)
    params = tuple(sig.parameters.keys())
    expected = (
        "invitee_bond",
        "invitee_attachment",
        "invitee_mood",
        "invitee_battery_low",
        "invitee_has_exclusive_partner",
    )
    ok = params == expected
    return GateCheckResult(
        "T02",
        "anti_tell",
        "Date-acceptance probability isolated to invitee's own state",
        ok,
        f"params={params}",
    )


def _check_human_player_sovereignty(seed: int) -> GateCheckResult:
    probe = TownSimulation(TownConfig(seed=seed + 13, population_size=16))
    human = probe.spawn_human_resident("Alex Harbor", age=28)
    orig_pos = human.pos
    orig_cash = human.cash
    orig_act = human.current_activity
    probe.run_days(4)
    untouched = (human.pos == orig_pos) and (human.cash == orig_cash) and (human.current_activity == orig_act)
    visited = probe.human_visit_venue(human.person_id, "driftwood_roastery")
    probe.db.close()
    return GateCheckResult(
        "T03",
        "anti_tell",
        "Human-controlled resident untouched by autonomous AI scheduler",
        untouched and visited,
        f"untouched={untouched}, explicit_visit_ok={visited}",
    )


def _check_building_wall_los_occlusion() -> GateCheckResult:
    tmap = TownMap()
    # Inside enclosed Driftwood Roastery vs resident far outside behind building wall
    inside_roastery = tmap.interior_spot_for_venue("driftwood_roastery", 0)
    inside_bistro = tmap.interior_spot_for_venue("vela_rooftop_bistro", 0)
    same_cafe_peer = VisibleResident(
        "p_same", "Same Cafe", 26, inside_roastery, "driftwood_roastery", "cozy_knit", 2, "upbeat", "at_venue:driftwood_roastery"
    )
    walled_bistro_peer = VisibleResident(
        "p_walled", "Across Town", 29, inside_bistro, "vela_rooftop_bistro", "evening_chic", 4, "radiant", "at_venue:vela_rooftop_bistro"
    )
    snap = tmap.capture_viewport(1, "obs", inside_roastery, [same_cafe_peer, walled_bistro_peer], sight_radius=12)
    vis_ids = [vr.person_id for vr in snap.visible_residents]
    ok = vis_ids == ["p_same"]
    return GateCheckResult(
        "T04",
        "anti_tell",
        "Indoor building walls occlude ViewportSnapshot sightlines",
        ok,
        f"visible_ids={vis_ids}",
    )


def _check_activities_epistemic_ast() -> GateCheckResult:
    src_path = Path(inspect.getfile(activities_mod))
    tree = ast.parse(src_path.read_text(encoding="utf-8"))
    forbidden_names = {"compute_latent_compatibility", "residents_by_id", "completed_dates"}
    hits: List[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Name) and node.id in forbidden_names:
            hits.append(f"{node.id}@L{node.lineno}")
        elif isinstance(node, ast.Attribute) and node.attr in forbidden_names:
            hits.append(f".{node.attr}@L{node.lineno}")
    ok = len(hits) == 0
    return GateCheckResult(
        "T05",
        "anti_tell",
        "Resident AI never calls latent compatibility oracle or global tables",
        ok,
        f"forbidden_hits={hits}",
    )


def _check_seed_determinism(seed: int) -> GateCheckResult:
    cfg = TownConfig(seed=seed, population_size=24)
    sim_a = TownSimulation(cfg)
    sim_a.run_days(10)
    sum_a = sim_a.summary()
    sim_a.db.close()

    sim_b = TownSimulation(cfg)
    sim_b.run_days(10)
    sum_b = sim_b.summary()
    sim_b.db.close()

    ok = sum_a == sum_b
    return GateCheckResult(
        "T06",
        "anti_tell",
        "Bit-for-bit deterministic replay under identical seed",
        ok,
        f"dates_a={sum_a['dates_completed']}, cash_a={sum_a['circulating_cash']}",
    )


def _check_date_night_rhythm(sim: TownSimulation) -> GateCheckResult:
    rstats = sim.db.query_social_rhythm_stats()
    prime = rstats["prime_social_mean"]
    wd_morn = rstats["workday_morning_mean"]
    we = rstats["weekend_mean"]
    wd = rstats["weekday_mean"]
    ok = prime > wd_morn * 1.4 and we > wd
    return GateCheckResult(
        "B01",
        "behavioral",
        "Friday/weekend evening social & date surge over weekday mornings",
        ok,
        f"prime_evening={prime}, workday_morning={wd_morn}, weekend={we}, weekday={wd}",
    )


def _check_asymmetric_date_ratings(sim: TownSimulation) -> GateCheckResult:
    dstats = sim.db.query_date_asymmetry_and_ick_stats()
    total = int(dstats["total_dates"])
    asym = int(dstats["asymmetric_count"])
    gap = dstats["mean_rating_gap"]
    ok = total >= 12 and asym >= 2 and gap >= 0.45
    return GateCheckResult(
        "B02",
        "behavioral",
        "Asymmetric subjective date ratings between partners",
        ok,
        f"total_dates={total}, asymmetric_dates={asym}, mean_gap={gap}",
    )


def _check_attachment_diversity(sim: TownSimulation) -> GateCheckResult:
    present = {r.attachment_style for r in sim.residents}
    ok = present == set(ALL_ATTACHMENT_STYLES)
    return GateCheckResult(
        "B03",
        "behavioral",
        "All four attachment styles active in town population",
        ok,
        f"styles={sorted(s.value for s in present)}",
    )


def _check_ick_rating_penalty(sim: TownSimulation) -> GateCheckResult:
    dstats = sim.db.query_date_asymmetry_and_ick_stats()
    clean_m = dstats["clean_mean"]
    ick_m = dstats["ick_mean"]
    ok = clean_m > 0.0 and ick_m > 0.0 and (clean_m - ick_m) >= 1.0
    return GateCheckResult(
        "B04",
        "behavioral",
        "Triggered dealbreakers ('icks') measurably depress date ratings",
        ok,
        f"clean_mean={clean_m}, ick_mean={ick_m}",
    )


def _check_introvert_recharge_behavior(sim: TownSimulation) -> GateCheckResult:
    introverts = [r for r in sim.residents if r.traits.extroversion < 0.40 and not r.is_human_controlled]
    extroverts = [r for r in sim.residents if r.traits.extroversion > 0.65 and not r.is_human_controlled]
    intro_avg = sum(r.solo_recharge_count for r in introverts) / float(max(1, len(introverts)))
    extro_avg = sum(r.solo_recharge_count for r in extroverts) / float(max(1, len(extroverts)))
    ok = len(introverts) > 0 and len(extroverts) > 0 and intro_avg > extro_avg
    return GateCheckResult(
        "B05",
        "behavioral",
        "Introverts take more solo recharge slots than high extroverts",
        ok,
        f"introvert_recharge_avg={intro_avg:.1f}, extrovert_recharge_avg={extro_avg:.1f}",
    )


def _check_reaction_skew(sim: TownSimulation) -> GateCheckResult:
    rstats = sim.db.query_reaction_stats()
    med = rstats["median_ms"]
    p95 = rstats["p95_ms"]
    ok = med >= 230.0 and p95 >= med + 50.0
    return GateCheckResult(
        "B06",
        "behavioral",
        "Right-skewed human conversational pause distribution",
        ok,
        f"median_ms={med}, mean_ms={rstats['mean_ms']}, p95_ms={p95}",
    )


def _check_cast_and_relationship_emergence(sim: TownSimulation) -> GateCheckResult:
    jobs = {r.job.job_id for r in sim.residents}
    languages = {r.love_language for r in sim.residents}
    meet_cutes = sum(r.meet_cutes_had for r in sim.residents) // 2
    dates = len(sim.completed_dates)
    ok = len(jobs) >= 8 and len(languages) >= 4 and meet_cutes >= 15 and dates >= 12
    return GateCheckResult(
        "B07",
        "behavioral",
        "Diverse professions, love languages, meet-cutes, and active dates",
        ok,
        f"jobs={len(jobs)}, love_languages={len(languages)}, meet_cutes={meet_cutes}, dates={dates}",
    )


def _check_cash_conservation(sim: TownSimulation) -> GateCheckResult:
    actual = sim.total_circulating_cash()
    expected = sim.ledger.expected_circulating_cash()
    diff = sim.ledger.discrepancy(actual)
    ok = diff == 0 and actual > 0
    return GateCheckResult(
        "E01",
        "economy",
        "Exact CashLedger conservation across paychecks, dates, outfits, gifts, and rent",
        ok,
        f"actual=${actual}, expected=${expected}, discrepancy=${diff}",
    )


def _check_venue_connectivity() -> GateCheckResult:
    tmap = TownMap()
    all_ok = True
    checked = 0
    for anchor in DISTRICT_HOME_ANCHORS.values():
        for v in VENUE_CATALOG.values():
            checked += 1
            path = tmap.find_path(anchor, v.door_pos, max_expansions=1600)
            if not path and anchor != v.door_pos:
                all_ok = False
    return GateCheckResult(
        "V01",
        "world",
        "A* sidewalk connectivity from all home districts to all 13 town venues",
        all_ok and checked > 0,
        f"routes_verified={checked}, all_reachable={all_ok}",
    )


def run_realism_gate(seed: int = 42, weeks: int = 4, population_size: int = 42) -> GateReport:
    """Run a multi-week Sunharbor simulation and evaluate all 16 QA gate checks."""
    cfg = TownConfig(seed=seed, population_size=population_size)
    sim = TownSimulation(cfg)
    sim.run_weeks(max(3, int(weeks)))

    results: List[GateCheckResult] = [
        _check_adult_romcom_safety(sim),
        _check_social_pause_floor(sim),
        _check_acceptance_signature_isolation(),
        _check_human_player_sovereignty(seed),
        _check_building_wall_los_occlusion(),
        _check_activities_epistemic_ast(),
        _check_seed_determinism(seed),
        _check_date_night_rhythm(sim),
        _check_asymmetric_date_ratings(sim),
        _check_attachment_diversity(sim),
        _check_ick_rating_penalty(sim),
        _check_introvert_recharge_behavior(sim),
        _check_reaction_skew(sim),
        _check_cast_and_relationship_emergence(sim),
        _check_cash_conservation(sim),
        _check_venue_connectivity(),
    ]
    sim.db.close()
    return GateReport(results=results)
