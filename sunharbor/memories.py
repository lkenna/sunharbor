"""Episodic memory scrapbooks, shared inside jokes, selective rumination, and couple milestones."""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Mapping, Optional, Sequence, Tuple

from sunharbor.traits import AttachmentStyle


class MemoryTone(str, Enum):
    BUTTERFLIES = "butterflies"
    WARM_COZY = "warm_cozy"
    HILARIOUS = "hilarious"
    CRINGE_AWKWARD = "cringe_awkward"
    BITTERSWEET = "bittersweet"
    HEARTBREAK = "heartbreak"


class MemoryCategory(str, Enum):
    FIRST_MEETING = "first_meeting"
    GREAT_DATE = "great_date"
    DATE_MISHAP = "date_mishap"
    GIFT_MOMENT = "gift_moment"
    FESTIVAL_NIGHT = "festival_night"
    HOME_EVENING = "home_evening"
    COUPLE_MILESTONE = "couple_milestone"
    BREAKUP = "breakup"
    TOWN_HAPPENING = "town_happening"


INSIDE_JOKE_TAGLINES: Dict[str, Tuple[str, ...]] = {
    "driftwood_roastery": (
        "the legendary triple-cardamom oat foam incident",
        "debating whether espresso counts as a food group",
    ),
    "page_and_press": (
        "judging mystery novels strictly by their spine fonts",
        "hiding behind the architecture aisle to dodge spoilers",
    ),
    "kiln_and_clay": (
        "our lopsided mug that definitely counts as avant-garde",
        "wearing pottery clay on both elbows like couture",
    ),
    "tidepool_park": (
        "the territorial hermit crab that stared us down",
        "naming every conservatory fern after dramatic opera singers",
    ),
    "hearthside_bakery": (
        "splitting the last kouign-amann with surgical precision",
        "croissant flake forensics on a wool coat",
    ),
    "cragstone_gym": (
        "calling an easy V1 boulder problem a mountaineering expedition",
        "dramatic chalk-clap ritual before a three-foot climb",
    ),
    "lantern_night_market": (
        "trying to eat soup dumplings gracefully while walking",
        "haggling upward by accident at the vintage stall",
    ),
    "pixel_cove_arcade": (
        "blaming the sticky left joystick for three straight losses",
        "celebrating a bronze high-score initials entry like olympians",
    ),
    "saltlight_gallery": (
        "whispering solemn art critiques about the exit sign",
        "tilting our heads forty-five degrees in unison",
    ),
    "vela_rooftop_bistro": (
        "pretending to pronounce the wine region like locals",
        "guarding the breadbasket from ambitious harbor gulls",
    ),
    "blue_note_lounge": (
        "nodding along on the wrong beat during the drum solo",
        "requesting a ballad the quartet had just finished playing",
    ),
    "sunset_pier": (
        "racing the lighthouse beam down the boardwalk planks",
        "gelato melting faster than coastal fog rolls in",
    ),
}


@dataclass
class EpisodicMemory:
    memory_id: str
    slot_index: int
    category: MemoryCategory
    tone: MemoryTone
    counterparty_id: str
    venue_id: str
    summary_line: str
    vividness: float        # 0.0 .. 100.0
    times_recalled: int = 0

    def fade_step(self, decay_amount: float = 1.5) -> float:
        floor = 18.0 if self.category in {MemoryCategory.FIRST_MEETING, MemoryCategory.COUPLE_MILESTONE} else 4.0
        self.vividness = round(max(floor, self.vividness - max(0.0, float(decay_amount))), 2)
        return self.vividness


@dataclass
class InsideJoke:
    joke_id: str
    partner_id: str
    coined_slot: int
    origin_venue_id: str
    tagline: str
    callbacks_count: int = 0
    warmth_potency: float = 6.5

    def trigger_callback(self) -> float:
        self.callbacks_count += 1
        # Gentle novelty taper so jokes stay sweet without infinite snowballing
        gain = max(1.8, self.warmth_potency * (0.88 ** min(6, self.callbacks_count - 1)))
        return round(gain, 2)


@dataclass
class PairMilestoneRecord:
    partner_id: str
    first_met_slot: Optional[int] = None
    first_met_venue: Optional[str] = None
    first_date_slot: Optional[int] = None
    first_gift_slot: Optional[int] = None
    exclusive_since_slot: Optional[int] = None
    home_evenings_shared: int = 0
    festivals_shared: int = 0

    def is_monthly_anniversary_window(self, current_slot: int, slots_per_season: int = 112) -> bool:
        if self.exclusive_since_slot is None or current_slot <= self.exclusive_since_slot:
            return False
        elapsed = current_slot - self.exclusive_since_slot
        return elapsed >= slots_per_season and (elapsed % slots_per_season) < 4


class MemoryScrapbook:
    """Bounded personal memory scrapbook, inside-joke bank, and selective rumination model."""

    MAX_MEMORIES = 64

    def __init__(self, owner_id: str) -> None:
        self.owner_id = owner_id
        self.memories: List[EpisodicMemory] = []
        self.inside_jokes: Dict[str, List[InsideJoke]] = {}
        self.milestones: Dict[str, PairMilestoneRecord] = {}
        self._mem_seq: int = 1
        self._joke_seq: int = 1

    def milestone_for(self, partner_id: str) -> PairMilestoneRecord:
        rec = self.milestones.get(partner_id)
        if rec is None:
            rec = PairMilestoneRecord(partner_id=partner_id)
            self.milestones[partner_id] = rec
        return rec

    def record_memory(
        self,
        slot_index: int,
        category: MemoryCategory,
        tone: MemoryTone,
        counterparty_id: str,
        venue_id: str,
        summary_line: str,
        vividness: float = 65.0,
    ) -> EpisodicMemory:
        mid = f"mem_{self.owner_id}_{self._mem_seq:04d}"
        self._mem_seq += 1
        entry = EpisodicMemory(
            memory_id=mid,
            slot_index=int(slot_index),
            category=category,
            tone=tone,
            counterparty_id=counterparty_id,
            venue_id=venue_id,
            summary_line=summary_line,
            vividness=round(max(5.0, min(100.0, float(vividness))), 2),
        )
        self.memories.append(entry)

        ms = self.milestone_for(counterparty_id)
        if category == MemoryCategory.FIRST_MEETING and ms.first_met_slot is None:
            ms.first_met_slot = int(slot_index)
            ms.first_met_venue = venue_id
        elif category in {MemoryCategory.GREAT_DATE, MemoryCategory.DATE_MISHAP} and ms.first_date_slot is None:
            ms.first_date_slot = int(slot_index)
        elif category == MemoryCategory.GIFT_MOMENT and ms.first_gift_slot is None:
            ms.first_gift_slot = int(slot_index)
        elif category == MemoryCategory.COUPLE_MILESTONE and ms.exclusive_since_slot is None:
            ms.exclusive_since_slot = int(slot_index)
        elif category == MemoryCategory.HOME_EVENING:
            ms.home_evenings_shared += 1
        elif category == MemoryCategory.FESTIVAL_NIGHT:
            ms.festivals_shared += 1

        if len(self.memories) > self.MAX_MEMORIES:
            # Drop lowest-vividness non-milestone memory
            removable = sorted(
                range(len(self.memories)),
                key=lambda idx: (
                    self.memories[idx].category in {MemoryCategory.FIRST_MEETING, MemoryCategory.COUPLE_MILESTONE},
                    self.memories[idx].vividness,
                ),
            )
            self.memories.pop(removable[0])

        return entry

    def mint_inside_joke(
        self,
        partner_id: str,
        slot_index: int,
        venue_id: str,
        rng: random.Random,
    ) -> InsideJoke:
        bank = self.inside_jokes.setdefault(partner_id, [])
        options = INSIDE_JOKE_TAGLINES.get(
            venue_id,
            ("losing track of time over terrible puns", "inventing backstories for passersby"),
        )
        existing_lines = {j.tagline for j in bank}
        available = [line for line in options if line not in existing_lines]
        chosen_line = rng.choice(available) if available else rng.choice(options)

        jid = f"joke_{self.owner_id}_{self._joke_seq:03d}"
        self._joke_seq += 1
        joke = InsideJoke(
            joke_id=jid,
            partner_id=partner_id,
            coined_slot=int(slot_index),
            origin_venue_id=venue_id,
            tagline=chosen_line,
        )
        if len(bank) < 6:
            bank.append(joke)
        return joke

    def recall_inside_joke_with(self, partner_id: str, rng: random.Random) -> Optional[Tuple[InsideJoke, float]]:
        bank = self.inside_jokes.get(partner_id, [])
        if not bank:
            return None
        chosen = rng.choice(bank)
        boost = chosen.trigger_callback()
        return chosen, boost

    def memories_with(self, counterparty_id: str) -> List[EpisodicMemory]:
        return [m for m in self.memories if m.counterparty_id == counterparty_id]

    def ruminate_during_solo_slot(
        self,
        attachment: AttachmentStyle,
        rng: random.Random,
    ) -> Tuple[Optional[EpisodicMemory], float, float]:
        """Selectively recall a past memory during quiet downtime.

        Returns `(recalled_memory, mood_delta, spark_nudge_for_counterparty)`.
        """
        for m in self.memories:
            m.fade_step(0.6)

        if not self.memories:
            return None, 0.0, 0.0

        weighted: List[Tuple[float, EpisodicMemory]] = []
        for mem in self.memories:
            w = max(1.0, mem.vividness * 0.1)
            if attachment == AttachmentStyle.ANXIOUS and mem.tone in {MemoryTone.CRINGE_AWKWARD, MemoryTone.BITTERSWEET}:
                w *= 2.4
            elif attachment == AttachmentStyle.HOPELESS_ROMANTIC and mem.tone in {MemoryTone.BUTTERFLIES, MemoryTone.WARM_COZY}:
                w *= 2.6
            elif attachment == AttachmentStyle.AVOIDANT and mem.tone == MemoryTone.HEARTBREAK:
                w *= 0.35
            elif attachment == AttachmentStyle.SECURE and mem.tone in {MemoryTone.WARM_COZY, MemoryTone.HILARIOUS}:
                w *= 1.8
            weighted.append((w, mem))

        total_w = sum(w for w, _ in weighted)
        pick_r = rng.uniform(0.0, total_w)
        acc = 0.0
        chosen = weighted[-1][1]
        for w, mem in weighted:
            acc += w
            if pick_r <= acc:
                chosen = mem
                break

        chosen.times_recalled += 1
        if chosen.tone in {MemoryTone.BUTTERFLIES, MemoryTone.WARM_COZY, MemoryTone.HILARIOUS}:
            return chosen, 0.03, 1.4
        if chosen.tone == MemoryTone.CRINGE_AWKWARD:
            return chosen, -0.02, -0.5
        return chosen, -0.03, -1.0

    def summary_counts(self) -> Dict[str, int]:
        by_tone: Dict[str, int] = {}
        for m in self.memories:
            by_tone[m.tone.value] = by_tone.get(m.tone.value, 0) + 1
        return {
            "total_memories": len(self.memories),
            "total_inside_jokes": sum(len(v) for v in self.inside_jokes.values()),
            "by_tone": by_tone,  # type: ignore[dict-item]
        }
