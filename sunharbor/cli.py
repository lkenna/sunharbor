"""Batch inspection CLI for Sunharbor simulations, QA gates, dates, couples, and compatibility."""

from __future__ import annotations

import argparse
import json
from typing import Optional, Sequence

from sunharbor.gate import run_realism_gate
from sunharbor.sim import TownConfig, TownSimulation
from sunharbor.traits import compute_latent_compatibility
from sunharbor.venues import VENUE_CATALOG
from sunharbor.web import run_web_server


def _cmd_sim(args: argparse.Namespace) -> int:
    cfg = TownConfig(seed=args.seed, population_size=args.pop, db_path=args.db)
    sim = TownSimulation(cfg)
    total_days = args.weeks * 7 + args.days
    sim.run_days(total_days)
    snap = sim.summary()
    sim.db.close()

    if args.json:
        print(json.dumps(snap, indent=2, sort_keys=True))
        return 0

    print(f"Sunharbor Simulation Summary (seed={snap['seed']}, days={snap['days_elapsed']}, season={snap['season']})")
    print(f"  Residents       : {snap['residents_total']} adults")
    print(f"  Romance & Dates : {snap['meet_cutes_total']} meet-cutes, {snap['dates_completed']} dates completed ({snap['dates_upcoming']} booked)")
    print(f"  Couples         : {snap['exclusive_couples']} exclusive couples, {snap['breakups_total']} breakups, {snap['gifts_exchanged']} gifts given")
    print(f"  Town Finances   : ${snap['circulating_cash']} circulating (conserved={snap['cash_conserved']})")
    return 0 if snap["cash_conserved"] else 1


def _cmd_gate(args: argparse.Namespace) -> int:
    report = run_realism_gate(seed=args.seed, weeks=args.weeks, population_size=args.pop)
    if args.json:
        print(json.dumps(report.as_dict(), indent=2, sort_keys=True))
        return 0 if report.passed_all else 1

    print(f"Sunharbor Realism & Safety Gate ({report.passed_count}/{len(report.results)} passed)")
    for chk in report.results:
        badge = "PASS" if chk.passed else "FAIL"
        print(f"  [{badge}] {chk.check_id} ({chk.category:<10}) {chk.title} -- {chk.detail}")
    return 0 if report.passed_all else 1


def _cmd_dates(args: argparse.Namespace) -> int:
    sim = TownSimulation(TownConfig(seed=args.seed, population_size=args.pop))
    sim.run_days(args.days)
    print(f"Recent Dates in Sunharbor (seed={args.seed}, days={args.days}, total={len(sim.completed_dates)})")
    for outcome in sim.completed_dates[-args.limit :]:
        p_name = sim.residents_by_id[outcome.proposer_id].full_name
        i_name = sim.residents_by_id[outcome.invitee_id].full_name
        v_name = VENUE_CATALOG[outcome.venue_id].name
        icks = list(outcome.icks_felt_by_proposer) + list(outcome.icks_felt_by_invitee)
        ick_txt = f" icks={icks}" if icks else ""
        print(
            f"  [{outcome.date_id}] {p_name} ({outcome.rating_proposer}/10) & "
            f"{i_name} ({outcome.rating_invitee}/10) @ {v_name} (${outcome.total_tab_dollars}){ick_txt}"
        )
    sim.db.close()
    return 0


def _cmd_couples(args: argparse.Namespace) -> int:
    sim = TownSimulation(TownConfig(seed=args.seed, population_size=args.pop))
    sim.run_weeks(args.weeks)
    couples = sim.social.active_couples()
    print(f"Active Exclusive Couples ({len(couples)} after {args.weeks} weeks)")
    for c in couples:
        ra = sim.residents_by_id[c.partner_a]
        rb = sim.residents_by_id[c.partner_b]
        aff_a = ra.feelings.bond_toward(rb.person_id).overall_affection()
        aff_b = rb.feelings.bond_toward(ra.person_id).overall_affection()
        print(f"  - {ra.full_name} ({aff_a:.1f}) + {rb.full_name} ({aff_b:.1f}) [since slot {c.formed_slot} @ {c.venue_id}]")
    sim.db.close()
    return 0


def _cmd_residents(args: argparse.Namespace) -> int:
    sim = TownSimulation(TownConfig(seed=args.seed, population_size=args.pop))
    sim.run_days(args.days)
    print(f"Sunharbor Cast Snapshot (showing {min(args.limit, len(sim.residents))} of {len(sim.residents)})")
    for r in sim.residents[: args.limit]:
        partner = sim.social.partner_of(r.person_id) or "single"
        print(
            f"  {r.person_id} {r.full_name:<20} age={r.age} {r.job.title:<24} "
            f"style={r.attachment_style.value:<17} dates={r.dates_attended:<2} status={partner}"
        )
    sim.db.close()
    return 0


def _cmd_venues(_args: argparse.Namespace) -> int:
    print(f"Sunharbor Venues ({len(VENUE_CATALOG)} spots)")
    for v in VENUE_CATALOG.values():
        outdoor = "outdoor" if v.is_outdoor else "indoor "
        print(
            f"  {v.venue_id:<22} ${v.cost_per_person:>2}/pp {outdoor} "
            f"noise={v.noise_level} intimacy={v.intimacy_rating} dress={v.dress_code_tier} ({v.district.value})"
        )
    return 0


def _cmd_compatibility(args: argparse.Namespace) -> int:
    sim = TownSimulation(TownConfig(seed=args.seed, population_size=max(args.pop, 10)))
    ra = sim.residents[args.index_a % len(sim.residents)]
    rb = sim.residents[args.index_b % len(sim.residents)]
    if ra.person_id == rb.person_id:
        rb = sim.residents[(args.index_b + 1) % len(sim.residents)]
    diag = compute_latent_compatibility(ra.chemistry_profile(), rb.chemistry_profile())
    print(f"Analytical Compatibility: {ra.full_name} & {rb.full_name}")
    print(f"  Overall Score     : {diag.overall_score}/100")
    print(f"  Subscores         : interests={diag.interest_overlap_score}, vibes={diag.vibe_harmony_score}, attachment={diag.attachment_synergy_score}, lifestyle={diag.lifestyle_alignment_score}")
    print(f"  Shared Interests  : {[t.value for t in diag.shared_interests]}")
    print(f"  Potential Friction: {list(diag.friction_notes)}")
    sim.db.close()
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="sunharbor", description="Sunharbor coastal-town dating & social simulator CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    p_sim = sub.add_parser("sim", help="Run a multi-day or multi-week town simulation")
    p_sim.add_argument("--seed", type=int, default=42)
    p_sim.add_argument("--pop", type=int, default=42)
    p_sim.add_argument("--weeks", type=int, default=2)
    p_sim.add_argument("--days", type=int, default=0)
    p_sim.add_argument("--db", type=str, default=":memory:")
    p_sim.add_argument("--json", action="store_true")
    p_sim.set_defaults(func=_cmd_sim)

    p_gate = sub.add_parser("gate", help="Run the 16-check realism, safety, and conservation QA gate")
    p_gate.add_argument("--seed", type=int, default=42)
    p_gate.add_argument("--weeks", type=int, default=4)
    p_gate.add_argument("--pop", type=int, default=42)
    p_gate.add_argument("--json", action="store_true")
    p_gate.set_defaults(func=_cmd_gate)

    p_dates = sub.add_parser("dates", help="Inspect recent completed dates and asymmetric ratings")
    p_dates.add_argument("--seed", type=int, default=42)
    p_dates.add_argument("--pop", type=int, default=42)
    p_dates.add_argument("--days", type=int, default=14)
    p_dates.add_argument("--limit", type=int, default=12)
    p_dates.set_defaults(func=_cmd_dates)

    p_cpl = sub.add_parser("couples", help="Inspect exclusive couples formed over multi-week play")
    p_cpl.add_argument("--seed", type=int, default=42)
    p_cpl.add_argument("--pop", type=int, default=42)
    p_cpl.add_argument("--weeks", type=int, default=5)
    p_cpl.set_defaults(func=_cmd_couples)

    p_res = sub.add_parser("residents", help="List cast members, jobs, attachment styles, and relationship status")
    p_res.add_argument("--seed", type=int, default=42)
    p_res.add_argument("--pop", type=int, default=42)
    p_res.add_argument("--days", type=int, default=7)
    p_res.add_argument("--limit", type=int, default=15)
    p_res.set_defaults(func=_cmd_residents)

    p_ven = sub.add_parser("venues", help="List all Sunharbor hangout and date spots")
    p_ven.set_defaults(func=_cmd_venues)

    p_cmp = sub.add_parser("compatibility", help="Run analytical compatibility breakdown on two cast indices")
    p_cmp.add_argument("--seed", type=int, default=42)
    p_cmp.add_argument("--pop", type=int, default=42)
    p_cmp.add_argument("--index-a", type=int, default=0)
    p_cmp.add_argument("--index-b", type=int, default=1)
    p_cmp.set_defaults(func=_cmd_compatibility)

    p_srv = sub.add_parser("serve", help="Launch the 2D browser town client and debug inspector")
    p_srv.add_argument("--host", type=str, default="127.0.0.1")
    p_srv.add_argument("--port", type=int, default=8787)
    p_srv.add_argument("--seed", type=int, default=42)
    p_srv.add_argument("--pop", type=int, default=10)
    p_srv.add_argument("--name", type=str, default="Alex Harbor")
    p_srv.set_defaults(
        func=lambda a: (
            run_web_server(host=a.host, port=a.port, seed=a.seed, population_size=a.pop, player_name=a.name) or 0
        )
    )

    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(list(argv) if argv is not None else None)
    return int(args.func(args))
