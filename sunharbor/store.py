"""SQLite persistence, date & feeling telemetry tables, analytical queries, and checkpoints."""

from __future__ import annotations

import json
import sqlite3
import statistics
from typing import Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

from sunharbor.dates import DateOutcome, MeetCuteEvent
from sunharbor.person import Resident


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS residents (
    person_id TEXT PRIMARY KEY,
    full_name TEXT NOT NULL,
    age INTEGER NOT NULL,
    pronouns TEXT NOT NULL,
    district TEXT NOT NULL,
    job_id TEXT NOT NULL,
    attachment_style TEXT NOT NULL,
    love_language TEXT NOT NULL,
    primary_vibe TEXT NOT NULL,
    cash INTEGER NOT NULL,
    mood REAL NOT NULL,
    confidence REAL NOT NULL,
    dates_attended INTEGER NOT NULL,
    meet_cutes_had INTEGER NOT NULL,
    gifts_given INTEGER NOT NULL,
    solo_recharge_count INTEGER NOT NULL,
    is_human INTEGER NOT NULL,
    stats_json TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS presence_samples (
    sample_id INTEGER PRIMARY KEY AUTOINCREMENT,
    slot_index INTEGER NOT NULL,
    day_of_week TEXT NOT NULL,
    time_slot TEXT NOT NULL,
    is_weekend INTEGER NOT NULL,
    is_prime_evening INTEGER NOT NULL,
    mingling_count INTEGER NOT NULL,
    dates_this_slot INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS date_history (
    date_id TEXT PRIMARY KEY,
    slot_index INTEGER NOT NULL,
    venue_id TEXT NOT NULL,
    proposer_id TEXT NOT NULL,
    invitee_id TEXT NOT NULL,
    rating_proposer REAL NOT NULL,
    rating_invitee REAL NOT NULL,
    icks_proposer_count INTEGER NOT NULL,
    icks_invitee_count INTEGER NOT NULL,
    bill_paid_by TEXT NOT NULL,
    total_tab INTEGER NOT NULL,
    gift_exchanged TEXT,
    became_exclusive INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS meet_cutes (
    event_id INTEGER PRIMARY KEY AUTOINCREMENT,
    slot_index INTEGER NOT NULL,
    venue_id TEXT NOT NULL,
    person_a TEXT NOT NULL,
    person_b TEXT NOT NULL,
    shared_topic TEXT,
    spark_a REAL NOT NULL,
    spark_b REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS social_reactions (
    reaction_id INTEGER PRIMARY KEY AUTOINCREMENT,
    slot_index INTEGER NOT NULL,
    pause_ms INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS dialogue_log (
    line_id INTEGER PRIMARY KEY AUTOINCREMENT,
    slot_index INTEGER NOT NULL,
    venue_id TEXT NOT NULL,
    speaker_id TEXT NOT NULL,
    listener_id TEXT NOT NULL,
    text TEXT NOT NULL,
    pause_ms INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS world_checkpoints (
    checkpoint_name TEXT PRIMARY KEY,
    slot_index INTEGER NOT NULL,
    payload_json TEXT NOT NULL
);
"""


class TownDatabase:
    """SQLite telemetry & state store for Sunharbor simulation runs."""

    def __init__(self, db_path: str = ":memory:") -> None:
        self.db_path = db_path
        self.conn = sqlite3.connect(db_path)
        self.conn.row_factory = sqlite3.Row
        if db_path != ":memory:":
            self.conn.execute("PRAGMA journal_mode=WAL;")
        self.conn.executescript(SCHEMA_SQL)
        self.conn.commit()

    def close(self) -> None:
        self.conn.close()

    def sync_residents(self, residents: Sequence[Resident]) -> None:
        rows = [
            (
                r.person_id,
                r.full_name,
                r.age,
                r.pronouns,
                r.home_district.value,
                r.job.job_id,
                r.attachment_style.value,
                r.love_language.value,
                r.primary_vibe.value,
                r.cash,
                r.mood,
                r.confidence,
                r.dates_attended,
                r.meet_cutes_had,
                r.gifts_given,
                r.solo_recharge_count,
                1 if r.is_human_controlled else 0,
                json.dumps(r.stats.as_dict(), sort_keys=True),
            )
            for r in residents
        ]
        with self.conn:
            self.conn.executemany(
                """
                INSERT OR REPLACE INTO residents (
                    person_id, full_name, age, pronouns, district, job_id,
                    attachment_style, love_language, primary_vibe, cash, mood, confidence,
                    dates_attended, meet_cutes_had, gifts_given, solo_recharge_count, is_human, stats_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                rows,
            )

    def record_slot_telemetry(
        self,
        slot_index: int,
        day_of_week: str,
        time_slot: str,
        is_weekend: bool,
        is_prime_evening: bool,
        mingling_count: int,
        date_outcomes: Sequence[DateOutcome],
        meet_cutes: Sequence[MeetCuteEvent],
        reactions_ms: Sequence[int],
        dialogues: Sequence[Tuple[int, str, str, str, str, int]],
    ) -> None:
        with self.conn:
            self.conn.execute(
                """
                INSERT INTO presence_samples (
                    slot_index, day_of_week, time_slot, is_weekend, is_prime_evening, mingling_count, dates_this_slot
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    int(slot_index),
                    day_of_week,
                    time_slot,
                    1 if is_weekend else 0,
                    1 if is_prime_evening else 0,
                    int(mingling_count),
                    len(date_outcomes),
                ),
            )
            if date_outcomes:
                self.conn.executemany(
                    """
                    INSERT OR REPLACE INTO date_history (
                        date_id, slot_index, venue_id, proposer_id, invitee_id,
                        rating_proposer, rating_invitee, icks_proposer_count, icks_invitee_count,
                        bill_paid_by, total_tab, gift_exchanged, became_exclusive
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    [
                        (
                            d.date_id,
                            d.slot_index,
                            d.venue_id,
                            d.proposer_id,
                            d.invitee_id,
                            d.rating_proposer,
                            d.rating_invitee,
                            len(d.icks_felt_by_proposer),
                            len(d.icks_felt_by_invitee),
                            d.bill_paid_by,
                            d.total_tab_dollars,
                            d.gift_exchanged,
                            1 if d.became_exclusive else 0,
                        )
                        for d in date_outcomes
                    ],
                )
            if meet_cutes:
                self.conn.executemany(
                    """
                    INSERT INTO meet_cutes (
                        slot_index, venue_id, person_a, person_b, shared_topic, spark_a, spark_b
                    ) VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    [
                        (m.slot_index, m.venue_id, m.person_a, m.person_b, m.shared_topic, m.spark_a, m.spark_b)
                        for m in meet_cutes
                    ],
                )
            if reactions_ms:
                self.conn.executemany(
                    "INSERT INTO social_reactions (slot_index, pause_ms) VALUES (?, ?)",
                    [(int(slot_index), int(ms)) for ms in reactions_ms],
                )
            if dialogues:
                self.conn.executemany(
                    """
                    INSERT INTO dialogue_log (slot_index, venue_id, speaker_id, listener_id, text, pause_ms)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    dialogues,
                )

    def save_checkpoint(self, name: str, slot_index: int, payload: Mapping[str, object]) -> None:
        with self.conn:
            self.conn.execute(
                "INSERT OR REPLACE INTO world_checkpoints (checkpoint_name, slot_index, payload_json) VALUES (?, ?, ?)",
                (name, int(slot_index), json.dumps(payload, sort_keys=True)),
            )

    def load_checkpoint(self, name: str) -> Optional[Tuple[int, Dict[str, object]]]:
        row = self.conn.execute(
            "SELECT slot_index, payload_json FROM world_checkpoints WHERE checkpoint_name = ?",
            (name,),
        ).fetchone()
        if row is None:
            return None
        return int(row["slot_index"]), json.loads(str(row["payload_json"]))

    def query_social_rhythm_stats(self) -> Dict[str, float]:
        rows = self.conn.execute(
            "SELECT time_slot, is_weekend, is_prime_evening, mingling_count, dates_this_slot FROM presence_samples"
        ).fetchall()
        if not rows:
            return {"prime_social_mean": 0.0, "workday_morning_mean": 0.0, "weekend_mean": 0.0, "weekday_mean": 0.0}

        prime_vals: List[int] = []
        morning_wd_vals: List[int] = []
        we_vals: List[int] = []
        wd_vals: List[int] = []

        for r in rows:
            active = int(r["mingling_count"]) + int(r["dates_this_slot"]) * 2
            if int(r["is_prime_evening"]) == 1:
                prime_vals.append(active)
            if int(r["is_weekend"]) == 0 and str(r["time_slot"]) == "morning":
                morning_wd_vals.append(active)
            if int(r["is_weekend"]) == 1:
                we_vals.append(active)
            else:
                wd_vals.append(active)

        return {
            "prime_social_mean": round(statistics.mean(prime_vals), 3) if prime_vals else 0.0,
            "workday_morning_mean": round(statistics.mean(morning_wd_vals), 3) if morning_wd_vals else 0.0,
            "weekend_mean": round(statistics.mean(we_vals), 3) if we_vals else 0.0,
            "weekday_mean": round(statistics.mean(wd_vals), 3) if wd_vals else 0.0,
        }

    def query_date_asymmetry_and_ick_stats(self) -> Dict[str, float]:
        rows = self.conn.execute(
            "SELECT rating_proposer, rating_invitee, icks_proposer_count, icks_invitee_count FROM date_history"
        ).fetchall()
        if not rows:
            return {"total_dates": 0.0, "mean_rating_gap": 0.0, "asymmetric_count": 0.0, "clean_mean": 0.0, "ick_mean": 0.0}

        gaps: List[float] = []
        clean_scores: List[float] = []
        ick_scores: List[float] = []
        asym_n = 0

        for r in rows:
            rp = float(r["rating_proposer"])
            ri = float(r["rating_invitee"])
            ip = int(r["icks_proposer_count"])
            ii = int(r["icks_invitee_count"])
            gap = abs(rp - ri)
            gaps.append(gap)
            if gap >= 1.5:
                asym_n += 1
            (ick_scores if ip > 0 else clean_scores).append(rp)
            (ick_scores if ii > 0 else clean_scores).append(ri)

        return {
            "total_dates": float(len(rows)),
            "mean_rating_gap": round(statistics.mean(gaps), 3),
            "asymmetric_count": float(asym_n),
            "clean_mean": round(statistics.mean(clean_scores), 3) if clean_scores else 0.0,
            "ick_mean": round(statistics.mean(ick_scores), 3) if ick_scores else 0.0,
        }

    def query_reaction_stats(self) -> Dict[str, float]:
        rows = self.conn.execute("SELECT pause_ms FROM social_reactions").fetchall()
        vals = sorted(int(r["pause_ms"]) for r in rows)
        if not vals:
            return {"count": 0.0, "min_ms": 0.0, "median_ms": 0.0, "mean_ms": 0.0, "p95_ms": 0.0}
        n = len(vals)
        return {
            "count": float(n),
            "min_ms": float(vals[0]),
            "median_ms": float(statistics.median(vals)),
            "mean_ms": round(statistics.mean(vals), 2),
            "p95_ms": float(vals[min(n - 1, int(n * 0.95))]),
        }

    def query_all_dialogues(self) -> List[str]:
        rows = self.conn.execute("SELECT text FROM dialogue_log").fetchall()
        return [str(r["text"]) for r in rows]
