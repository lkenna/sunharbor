"""Conversational cadence, social battery dynamics, nervous tells, and PG-13 rom-com safety guardrails."""

from __future__ import annotations

import math
import random
import re
from dataclasses import dataclass
from enum import Enum
from typing import Dict, Optional, Tuple

from sunharbor.traits import ConversationVibe

MIN_SOCIAL_PAUSE_MS = 220
MAX_SOCIAL_PAUSE_MS = 3800


class SocialBatteryState(str, Enum):
    ENERGIZED = "energized"
    COMFORTABLE = "comfortable"
    DRAINED = "drained"
    PEOPLED_OUT = "peopled_out"


# Strict PG-13 adult rom-com safety blocklist: blocks explicit/NSFW, underage, or abusive content.
DISALLOWED_DIALOGUE_TOKENS: frozenset[str] = frozenset(
    {
        "nsfw",
        "explicit",
        "xxx",
        "nude",
        "nudes",
        "naked",
        "underage",
        "minor",
        "highschool",
        "middle_school",
        "teen",
        "teenager",
        "stalk",
        "stalking",
        "harass",
        "slur",
        "kill_yourself",
        "nonconsensual",
    }
)

_TOKEN_RE = re.compile(r"[a-z0-9_]+")

VIBE_DIALOGUE_TEMPLATES: Dict[ConversationVibe, Tuple[str, ...]] = {
    ConversationVibe.PLAYFUL_BANTER: (
        "Ten points for picking this spot, minus two if you order decaf.",
        "Wait, are you always this competitive over arcade tokens?",
        "Okay, defend your controversial pastry ranking right now.",
        "I promised myself I wouldn't tease you for at least ten minutes.",
    ),
    ConversationVibe.DEEP_QUESTIONS: (
        "What made you decide to stay in Sunharbor instead of moving to a big city?",
        "When do you feel most like yourself during a normal week?",
        "What's something you changed your mind about in the last year?",
        "If money didn't matter for a season, what project would you start?",
    ),
    ConversationVibe.HOBBY_GEEKOUT: (
        "Once you notice how harbor tides shape the tidepools, you can't unsee it.",
        "Have you heard the live pressing from the 1964 quartet session?",
        "Getting ceramic glaze temperatures right feels half science, half luck.",
        "I brought two extra bookmarks because I lose track of chapters constantly.",
    ),
    ConversationVibe.COZY_SMALLTALK: (
        "This corner table when the rain hits the window is unbeatable.",
        "Honestly, a quiet walk after a busy week fixes almost everything.",
        "The sea breeze off the pier tonight is actually perfect.",
        "I've been trying every bakery on Maple Commons one weekend at a time.",
    ),
    ConversationVibe.AMBITIOUS_DREAMS: (
        "One day I want to open my own studio space down near Old Town.",
        "I love people who care enough about their craft to sweat the tiny details.",
        "Next spring I'm aiming to exhibit three new pieces at Saltlight.",
        "Building something lasting in a small town feels way more rewarding.",
    ),
    ConversationVibe.DRY_HUMOR: (
        "My houseplant survived two whole weeks, so I'm basically a botanist now.",
        "I arrived on time purely by setting my kitchen clock nine minutes fast.",
        "Nothing says romance like debating umbrella engineering in coastal fog.",
        "Statistically speaking, one of us is bound to spill espresso first.",
    ),
}

NERVOUS_HESITATION_PREFIXES: Tuple[str, ...] = (
    "Oh—uh, ",
    "Wait, honestly, ",
    "Haha, sorry, lost my train of thought—",
    "I mean, if that makes sense, ",
)


def contains_disallowed_content(text: str) -> bool:
    words = set(_TOKEN_RE.findall(text.lower()))
    return bool(words & DISALLOWED_DIALOGUE_TOKENS)


def enforce_romcom_safety(text: str, speaker_age: int, listener_age: int) -> Optional[str]:
    """Ensure both participants are strictly adults (`>= 21`) and dialogue is clean PG-13."""
    if speaker_age < 21 or listener_age < 21:
        return None
    cleaned = text.strip()
    if not cleaned or contains_disallowed_content(cleaned):
        return None
    return cleaned


@dataclass(frozen=True)
class DialogueTurn:
    text: str
    vibe: ConversationVibe
    reaction_pause_ms: int
    had_nervous_stumble: bool


class SocialCadenceController:
    """Tracks one resident's social battery (`0..100`) and conversational reaction timing."""

    def __init__(self, extroversion: float = 0.5, composure_stat: int = 45) -> None:
        self.extroversion = max(0.0, min(1.0, float(extroversion)))
        self.composure_stat = max(1, min(100, int(composure_stat)))
        self.battery: float = 82.0

    def state(self) -> SocialBatteryState:
        if self.battery >= 72.0:
            return SocialBatteryState.ENERGIZED
        if self.battery >= 42.0:
            return SocialBatteryState.COMFORTABLE
        if self.battery >= 20.0:
            return SocialBatteryState.DRAINED
        return SocialBatteryState.PEOPLED_OUT

    def is_low(self) -> bool:
        return self.battery < 28.0

    def step_venue_exposure(self, venue_noise_level: int, crowd_count: int, with_close_friend: bool = False) -> SocialBatteryState:
        """Adjust social battery after spending a slot in a venue."""
        introvert_factor = 1.0 - self.extroversion  # 1.0 for deep introvert, 0.0 for high extrovert
        noise_load = max(0, venue_noise_level - 2) * (3.8 * introvert_factor + 0.8)
        crowd_load = min(10.0, crowd_count * 0.75 * introvert_factor)
        extrovert_boost = (self.extroversion - 0.55) * 9.0 if crowd_count >= 3 else 0.0
        friend_comfort = 4.0 if with_close_friend else 0.0

        delta = -3.5 - noise_load - crowd_load + extrovert_boost + friend_comfort
        self.battery = round(max(4.0, min(100.0, self.battery + delta)), 2)
        return self.state()

    def recharge_solo_slot(self, quiet_hobby: bool = True) -> SocialBatteryState:
        """Recover social battery during solo recharge time at home, park, or quiet studio."""
        introvert_bonus = (1.0 - self.extroversion) * 14.0
        gain = (20.0 if quiet_hobby else 13.0) + introvert_bonus
        self.battery = round(min(100.0, self.battery + gain), 2)
        return self.state()

    def sample_reaction_pause_ms(self, rng: random.Random, nerves: float = 0.2) -> int:
        """Sample a right-skewed human conversational pause strictly `>= MIN_SOCIAL_PAUSE_MS`."""
        composure_relief = self.composure_stat * 0.85
        battery_drag = 95.0 if self.is_low() else 0.0
        base_center = max(65.0, 185.0 - composure_relief + nerves * 150.0 + battery_drag)
        mu = math.log(base_center)
        sigma = 0.38 + min(0.20, nerves * 0.18)
        cognitive_ms = math.exp(rng.gauss(mu, sigma))
        total = MIN_SOCIAL_PAUSE_MS + cognitive_ms
        return max(MIN_SOCIAL_PAUSE_MS, min(MAX_SOCIAL_PAUSE_MS, int(round(total))))

    def compose_banter(
        self,
        vibe: ConversationVibe,
        speaker_age: int,
        listener_age: int,
        nerves: float,
        rng: random.Random,
    ) -> Optional[DialogueTurn]:
        templates = VIBE_DIALOGUE_TEMPLATES.get(vibe, VIBE_DIALOGUE_TEMPLATES[ConversationVibe.COZY_SMALLTALK])
        line = rng.choice(templates)
        stumble_prob = max(0.0, min(0.45, nerves * 0.55 - (self.composure_stat / 260.0)))
        stumbled = False
        if rng.random() < stumble_prob:
            line = rng.choice(NERVOUS_HESITATION_PREFIXES) + line[0].lower() + line[1:]
            stumbled = True

        safe = enforce_romcom_safety(line, speaker_age=speaker_age, listener_age=listener_age)
        if safe is None:
            return None

        pause_ms = self.sample_reaction_pause_ms(rng, nerves=nerves)
        return DialogueTurn(
            text=safe,
            vibe=vibe,
            reaction_pause_ms=pause_ms,
            had_nervous_stumble=stumbled,
        )
