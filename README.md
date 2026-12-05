# Sunharbor

**Sunharbor** is a deterministic, pure-Python coastal-town dating, social chemistry, and rom-com life simulation engine. It models a living neighborhood of adult residents (`ages 22–38`) navigating careers, friend circles, seasonal weather, wardrobes, hobbies, pets, meet-cutes, and scheduled dates — where attraction and reciprocity are strictly **asymmetric and epistemic** (bounded by line-of-sight `ViewportSnapshot` perception and subjective `SubjectiveBond` impressions rather than global compatibility telepathy).

Zero external runtime dependencies are required beyond the Python standard library (`>= 3.9`, `sqlite3`, `unittest`).

---

## Architecture Overview

| Module | Responsibility |
| :--- | :--- |
| `sunharbor/traits.py` | Personal stats (`charm`, `wit`, `empathy`, `style`, `composure`), attachment styles (`secure`, `anxious`, `avoidant`, `hopeless_romantic`), love languages, conversation vibes, 20 interests, 12 dealbreakers ("icks"), and analytical compatibility diagnostics |
| `sunharbor/calendar.py` | `WorldClock` advancing Morning/Afternoon/Evening/Late-Night slots across 28-day seasons, coastal weather transitions, and 8 neighborhood festivals |
| `sunharbor/venues.py` | `64x42` 2D `TownMap` across 5 districts, 13 indoor/outdoor venues, Bresenham wall line-of-sight occlusion, A* sidewalk routing, and `ViewportSnapshot` |
| `sunharbor/wardrobe.py` | 30 garments across 6 style aesthetics, weather/formality outfit scoring, outfit-repetition memory, and thoughtful vs cliché gift catalog |
| `sunharbor/feelings.py` | Asymmetric directional `SubjectiveBond` (`spark`, `comfort`, `trust`, `awkwardness`, `resentment`, `perceived_reciprocity`), learned crush tastes, and isolated `ask_out_acceptance_probability` |
| `sunharbor/voice.py` | `SocialCadenceController` introvert/extrovert social battery dynamics, shifted log-normal reaction pauses (`>= 220ms`), nervous hesitation stumbles, and PG-13 dialogue safety guardrails |
| `sunharbor/careers.py` | 14 adult professions, weekday/weekend shift schedules, weekly paydays, `SavingsBank`, and exact dollar-conserved `CashLedger` |
| `sunharbor/apartments.py` | District apartment templates, interior decor upgrades, roommate pairings, daily clutter/tidy loops, and cozy home-cooked/vinyl/boardgame evenings |
| `sunharbor/hobbies.py` | Multi-session creative & athletic hobby projects, collaborative progress, showcase ribbons, and handmade keepsake gifts |
| `sunharbor/memories.py` | Bounded `MemoryScrapbook`, venue-specific shared `InsideJoke` callbacks, couple anniversary milestones, and attachment-biased solo rumination |
| `sunharbor/culinary.py` | Venue menus, dietary rules, remembered crush coffee/tea orders, and shared-dessert table chemistry |
| `sunharbor/pets.py` | Dog, cat, and rabbit companions, patio/boardwalk walk rules, pet-enthusiast charm boosts, and indoor dander-allergy checks |
| `sunharbor/town_events.py` | 12 spontaneous rom-com neighborhood micro-happenings and the `CommunityBulletinBoard` hobby partner corkboard |
| `sunharbor/social.py` | Founding neighborhood `FriendCircle`s, platonic mood-recovery hangouts, and exclusive `CoupleRecord` / `BreakupRecord` registry |
| `sunharbor/dates.py` | Subjective venue selection, date invitations, casual meet-cutes, punctuality/wardrobe/ick evaluation, bill-splitting etiquette, and asymmetric `1..10` date ratings |
| `sunharbor/activities.py` | Slot-by-slot autonomous resident routines operating strictly through `ViewportSnapshot` and `SubjectiveBond` |
| `sunharbor/store.py` | `TownDatabase` SQLite WAL persistence, analytical queries, and JSON checkpoints |
| `sunharbor/sim.py` | `TownSimulation` coordinator and sovereign human-player avatar hooks (`spawn_human_resident`, `human_visit_venue`, `human_ask_out`) |
| `sunharbor/gate.py` | 16-check automated QA gate (`X01`, `T01`–`T06`, `B01`–`B07`, `E01`, `V01`) |
| `sunharbor/web.py` | Minimal top-down 2D browser client server (`sunharbor/static/`) and live sandbox debug API |
| `sunharbor/cli.py` | CLI (`serve`, `sim`, `gate`, `dates`, `couples`, `residents`, `venues`, `compatibility`) |

---

## Quick Start

Launch the interactive 2D top-down browser client (with built-in debug inspector):

```bash
python3 -m sunharbor serve --port 8787 --pop 10 --seed 42
```

Run the full unit test suite:

```bash
python3 -m unittest discover -s tests -v
```

Run the 16-check realism, safety, and cash-conservation gate:

```bash
python3 -m sunharbor gate
```

Run simulations and inspect residents, dates, and couples:

```bash
python3 -m sunharbor sim --seed 42 --pop 42 --weeks 4
python3 -m sunharbor dates --seed 42 --days 14 --limit 10
python3 -m sunharbor couples --seed 42 --weeks 6
python3 -m sunharbor residents --seed 42 --limit 12
python3 -m sunharbor venues
python3 -m sunharbor compatibility --index-a 0 --index-b 4
```

---

## License

MIT License — Copyright (c) 2026 lkenna.
