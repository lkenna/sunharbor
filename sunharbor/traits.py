"""Personal attributes, attachment styles, love languages, interests, dealbreakers, and chemistry."""

from __future__ import annotations

import random
from dataclasses import dataclass
from enum import Enum
from typing import Dict, FrozenSet, Iterable, List, Mapping, Optional, Sequence, Tuple

MIN_ADULT_AGE = 22
MAX_ADULT_AGE = 38
STAT_FLOOR = 1
STAT_CAP = 100


class StatName(str, Enum):
    CHARM = "charm"
    WIT = "wit"
    EMPATHY = "empathy"
    STYLE = "style"
    COMPOSURE = "composure"


ALL_STATS: Tuple[StatName, ...] = (
    StatName.CHARM,
    StatName.WIT,
    StatName.EMPATHY,
    StatName.STYLE,
    StatName.COMPOSURE,
)


class AttachmentStyle(str, Enum):
    SECURE = "secure"
    ANXIOUS = "anxious"
    AVOIDANT = "avoidant"
    HOPELESS_ROMANTIC = "hopeless_romantic"


ALL_ATTACHMENT_STYLES: Tuple[AttachmentStyle, ...] = tuple(AttachmentStyle)


@dataclass(frozen=True)
class AttachmentProfile:
    style: AttachmentStyle
    label: str
    reassurance_need: float       # 0..1: need for frequent affirmation
    autonomy_need: float          # 0..1: discomfort when crowded or rushed
    idealization_bias: float      # -0.3..+0.4: shift on perceived reciprocity
    rejection_sensitivity: float  # 0..1: sting from declined invites or cold dates
    pacing_preference: int        # ideal dates before exclusivity


ATTACHMENT_PROFILES: Dict[AttachmentStyle, AttachmentProfile] = {
    AttachmentStyle.SECURE: AttachmentProfile(
        style=AttachmentStyle.SECURE,
        label="Secure & Grounded",
        reassurance_need=0.35,
        autonomy_need=0.40,
        idealization_bias=0.02,
        rejection_sensitivity=0.30,
        pacing_preference=4,
    ),
    AttachmentStyle.ANXIOUS: AttachmentProfile(
        style=AttachmentStyle.ANXIOUS,
        label="Eager & Overthinking",
        reassurance_need=0.82,
        autonomy_need=0.18,
        idealization_bias=-0.16,
        rejection_sensitivity=0.84,
        pacing_preference=3,
    ),
    AttachmentStyle.AVOIDANT: AttachmentProfile(
        style=AttachmentStyle.AVOIDANT,
        label="Independent & Guarded",
        reassurance_need=0.20,
        autonomy_need=0.86,
        idealization_bias=-0.06,
        rejection_sensitivity=0.45,
        pacing_preference=7,
    ),
    AttachmentStyle.HOPELESS_ROMANTIC: AttachmentProfile(
        style=AttachmentStyle.HOPELESS_ROMANTIC,
        label="Daydreamer & All-In",
        reassurance_need=0.64,
        autonomy_need=0.25,
        idealization_bias=0.24,
        rejection_sensitivity=0.68,
        pacing_preference=2,
    ),
}


class LoveLanguage(str, Enum):
    WORDS_OF_AFFIRMATION = "words_of_affirmation"
    QUALITY_TIME = "quality_time"
    THOUGHTFUL_GIFTS = "thoughtful_gifts"
    ACTS_OF_SERVICE = "acts_of_service"
    SHARED_ADVENTURE = "shared_adventure"


ALL_LOVE_LANGUAGES: Tuple[LoveLanguage, ...] = tuple(LoveLanguage)


class ConversationVibe(str, Enum):
    PLAYFUL_BANTER = "playful_banter"
    DEEP_QUESTIONS = "deep_questions"
    HOBBY_GEEKOUT = "hobby_geekout"
    COZY_SMALLTALK = "cozy_smalltalk"
    AMBITIOUS_DREAMS = "ambitious_dreams"
    DRY_HUMOR = "dry_humor"


ALL_VIBES: Tuple[ConversationVibe, ...] = tuple(ConversationVibe)


VIBE_HARMONY_MATRIX: Dict[ConversationVibe, Dict[ConversationVibe, float]] = {
    ConversationVibe.PLAYFUL_BANTER: {
        ConversationVibe.PLAYFUL_BANTER: 1.25,
        ConversationVibe.DRY_HUMOR: 1.20,
        ConversationVibe.HOBBY_GEEKOUT: 1.05,
        ConversationVibe.COZY_SMALLTALK: 0.95,
        ConversationVibe.AMBITIOUS_DREAMS: 0.90,
        ConversationVibe.DEEP_QUESTIONS: 0.85,
    },
    ConversationVibe.DEEP_QUESTIONS: {
        ConversationVibe.DEEP_QUESTIONS: 1.30,
        ConversationVibe.AMBITIOUS_DREAMS: 1.15,
        ConversationVibe.HOBBY_GEEKOUT: 1.05,
        ConversationVibe.COZY_SMALLTALK: 0.82,
        ConversationVibe.PLAYFUL_BANTER: 0.88,
        ConversationVibe.DRY_HUMOR: 0.85,
    },
    ConversationVibe.HOBBY_GEEKOUT: {
        ConversationVibe.HOBBY_GEEKOUT: 1.30,
        ConversationVibe.PLAYFUL_BANTER: 1.10,
        ConversationVibe.DEEP_QUESTIONS: 1.05,
        ConversationVibe.COZY_SMALLTALK: 1.00,
        ConversationVibe.AMBITIOUS_DREAMS: 1.00,
        ConversationVibe.DRY_HUMOR: 0.95,
    },
    ConversationVibe.COZY_SMALLTALK: {
        ConversationVibe.COZY_SMALLTALK: 1.20,
        ConversationVibe.HOBBY_GEEKOUT: 1.05,
        ConversationVibe.PLAYFUL_BANTER: 1.00,
        ConversationVibe.AMBITIOUS_DREAMS: 0.92,
        ConversationVibe.DRY_HUMOR: 0.85,
        ConversationVibe.DEEP_QUESTIONS: 0.80,
    },
    ConversationVibe.AMBITIOUS_DREAMS: {
        ConversationVibe.AMBITIOUS_DREAMS: 1.28,
        ConversationVibe.DEEP_QUESTIONS: 1.15,
        ConversationVibe.HOBBY_GEEKOUT: 1.00,
        ConversationVibe.PLAYFUL_BANTER: 0.92,
        ConversationVibe.COZY_SMALLTALK: 0.88,
        ConversationVibe.DRY_HUMOR: 0.86,
    },
    ConversationVibe.DRY_HUMOR: {
        ConversationVibe.DRY_HUMOR: 1.32,
        ConversationVibe.PLAYFUL_BANTER: 1.18,
        ConversationVibe.HOBBY_GEEKOUT: 0.95,
        ConversationVibe.DEEP_QUESTIONS: 0.90,
        ConversationVibe.AMBITIOUS_DREAMS: 0.86,
        ConversationVibe.COZY_SMALLTALK: 0.82,
    },
}


class InterestTag(str, Enum):
    ESPRESSO_CRAFT = "espresso_craft"
    INDIE_FICTION = "indie_fiction"
    BOTANY = "botany"
    RETRO_GAMES = "retro_games"
    WATERCOLOR_ART = "watercolor_art"
    BOULDERING = "bouldering"
    LIVE_JAZZ = "live_jazz"
    CERAMICS = "ceramics"
    SAILING = "sailing"
    BAKING = "baking"
    STARGAZING = "stargazing"
    VINYL_RECORDS = "vinyl_records"
    TIDEPOOL_ECOLOGY = "tidepool_ecology"
    STREET_FOOD = "street_food"
    ARCHITECTURE = "architecture"
    POETRY = "poetry"
    BOARD_GAMES = "board_games"
    TRAIL_RUNNING = "trail_running"
    FILM_PHOTOGRAPHY = "film_photography"
    THRIFT_VINTAGE = "thrift_vintage"


ALL_INTERESTS: Tuple[InterestTag, ...] = tuple(InterestTag)

INTEREST_CLUSTERS: Dict[str, Tuple[InterestTag, ...]] = {
    "arts": (
        InterestTag.WATERCOLOR_ART,
        InterestTag.CERAMICS,
        InterestTag.POETRY,
        InterestTag.FILM_PHOTOGRAPHY,
        InterestTag.THRIFT_VINTAGE,
        InterestTag.ARCHITECTURE,
    ),
    "cozy": (
        InterestTag.ESPRESSO_CRAFT,
        InterestTag.INDIE_FICTION,
        InterestTag.BAKING,
        InterestTag.BOARD_GAMES,
        InterestTag.VINYL_RECORDS,
    ),
    "outdoors": (
        InterestTag.BOTANY,
        InterestTag.BOULDERING,
        InterestTag.SAILING,
        InterestTag.STARGAZING,
        InterestTag.TIDEPOOL_ECOLOGY,
        InterestTag.TRAIL_RUNNING,
    ),
    "nightlife": (
        InterestTag.LIVE_JAZZ,
        InterestTag.STREET_FOOD,
        InterestTag.RETRO_GAMES,
        InterestTag.VINYL_RECORDS,
    ),
}


class DealbreakerIck(str, Enum):
    CHRONICALLY_LATE = "chronically_late"
    LOUD_CROWDED_SPOTS = "loud_crowded_spots"
    HUMBLEBRAGGING = "humblebragging"
    ONE_WORD_ANSWERS = "one_word_answers"
    MOVING_TOO_FAST = "moving_too_fast"
    EMOTIONAL_WALLS = "emotional_walls"
    UNDERDRESSED_SLOPPY = "underdressed_sloppy"
    STINGY_BILL_SPLITTING = "stingy_bill_splitting"
    FLASHY_OVERSPENDING = "flashy_overspending"
    PHONE_CHECKING = "phone_checking"
    ZERO_SHARED_HOBBIES = "zero_shared_hobbies"
    CYNICAL_SNARK = "cynical_snark"


ALL_ICKS: Tuple[DealbreakerIck, ...] = tuple(DealbreakerIck)


def xp_for_next_stat_point(current_value: int) -> int:
    """Practice effort required to raise a personal stat from `current_value` to `current_value + 1`."""
    clamped = max(STAT_FLOOR, min(STAT_CAP, int(current_value)))
    return int(20 + clamped * 3 + (clamped // 15) ** 2 * 12)


@dataclass
class StatBlock:
    charm: int = 40
    wit: int = 40
    empathy: int = 40
    style: int = 40
    composure: int = 40
    practice_xp: Optional[Dict[StatName, int]] = None

    def __post_init__(self) -> None:
        if self.practice_xp is None:
            self.practice_xp = {st: 0 for st in ALL_STATS}

    def get(self, stat: StatName) -> int:
        return int(getattr(self, stat.value))

    def set(self, stat: StatName, value: int) -> None:
        clamped = max(STAT_FLOOR, min(STAT_CAP, int(value)))
        setattr(self, stat.value, clamped)

    def gain_practice(self, stat: StatName, amount: int) -> int:
        """Add practice XP toward `stat` and return number of stat points gained."""
        if amount <= 0 or self.practice_xp is None:
            return 0
        cur_val = self.get(stat)
        if cur_val >= STAT_CAP:
            return 0
        self.practice_xp[stat] = self.practice_xp.get(stat, 0) + int(amount)
        gained = 0
        while cur_val < STAT_CAP:
            needed = xp_for_next_stat_point(cur_val)
            if self.practice_xp[stat] < needed:
                break
            self.practice_xp[stat] -= needed
            cur_val += 1
            gained += 1
        if gained > 0:
            self.set(stat, cur_val)
        return gained

    def average(self) -> float:
        return sum(self.get(s) for s in ALL_STATS) / float(len(ALL_STATS))

    def as_dict(self) -> Dict[str, int]:
        return {s.value: self.get(s) for s in ALL_STATS}

    @classmethod
    def from_dict(cls, raw: Mapping[str, int]) -> StatBlock:
        return cls(
            charm=int(raw.get("charm", 40)),
            wit=int(raw.get("wit", 40)),
            empathy=int(raw.get("empathy", 40)),
            style=int(raw.get("style", 40)),
            composure=int(raw.get("composure", 40)),
        )


@dataclass
class PersonalityVector:
    """14 continuous `[0.0, 1.0]` behavioral traits shaping a Sunharbor resident."""

    extroversion: float      # 0 = deep introvert, 1 = social butterfly
    openness: float          # curiosity toward unfamiliar hobbies/venues
    warmth: float            # kindness & encouragement
    punctuality: float       # 0 = chronically late, 1 = arrives 5m early
    thrift: float            # 0 = lavish spender, 1 = budget-conscious
    spontaneity: float       # willingness to accept last-minute plans
    fashion_sense: float     # attention to venue/weather outfit matching
    romanticism: float       # fondness for grand gestures & poetic moments
    humor_drive: float       # frequency of jokes & teasing
    jealousy_prone: float    # sensitivity when crush talks to others
    career_focus: float      # dedication to job vs social free time
    gossip_tendency: float   # likelihood of chatting about friends' dates
    resilience: float        # bounce-back speed after awkwardness or rejection
    pickiness: float         # strictness of date standards & ick penalties

    @classmethod
    def sample(cls, rng: random.Random) -> PersonalityVector:
        def b(alpha: float = 2.2, beta: float = 2.2) -> float:
            return round(max(0.04, min(0.96, rng.betavariate(alpha, beta))), 3)

        return cls(
            extroversion=b(2.0, 2.0),
            openness=b(2.4, 2.0),
            warmth=b(2.5, 1.9),
            punctuality=b(2.4, 2.0),
            thrift=b(2.2, 2.2),
            spontaneity=b(2.1, 2.1),
            fashion_sense=b(2.2, 2.1),
            romanticism=b(2.1, 2.1),
            humor_drive=b(2.3, 2.0),
            jealousy_prone=b(1.8, 2.6),
            career_focus=b(2.2, 2.2),
            gossip_tendency=b(1.9, 2.4),
            resilience=b(2.3, 2.0),
            pickiness=b(2.1, 2.2),
        )


@dataclass(frozen=True)
class ChemistryProfile:
    """Bundled trait snapshot used by analytical CLI inspection (`sunharbor compatibility`)."""

    person_id: str
    attachment: AttachmentStyle
    love_language: LoveLanguage
    primary_vibe: ConversationVibe
    secondary_vibe: ConversationVibe
    interests: FrozenSet[InterestTag]
    icks: FrozenSet[DealbreakerIck]
    traits: PersonalityVector
    stats: StatBlock


@dataclass(frozen=True)
class ChemistryDiagnostic:
    """Diagnostic-only compatibility breakdown; NEVER visible to simulated residents."""

    overall_score: float  # 0..100
    interest_overlap_score: float
    vibe_harmony_score: float
    attachment_synergy_score: float
    lifestyle_alignment_score: float
    shared_interests: Tuple[InterestTag, ...]
    friction_notes: Tuple[str, ...]


ATTACHMENT_PAIR_SYNERGY: Dict[Tuple[AttachmentStyle, AttachmentStyle], float] = {
    (AttachmentStyle.SECURE, AttachmentStyle.SECURE): 92.0,
    (AttachmentStyle.SECURE, AttachmentStyle.ANXIOUS): 80.0,
    (AttachmentStyle.SECURE, AttachmentStyle.AVOIDANT): 76.0,
    (AttachmentStyle.SECURE, AttachmentStyle.HOPELESS_ROMANTIC): 88.0,
    (AttachmentStyle.ANXIOUS, AttachmentStyle.HOPELESS_ROMANTIC): 82.0,
    (AttachmentStyle.ANXIOUS, AttachmentStyle.ANXIOUS): 64.0,
    (AttachmentStyle.ANXIOUS, AttachmentStyle.AVOIDANT): 42.0,  # Classic anxious-avoidant trap!
    (AttachmentStyle.AVOIDANT, AttachmentStyle.AVOIDANT): 58.0,
    (AttachmentStyle.AVOIDANT, AttachmentStyle.HOPELESS_ROMANTIC): 48.0,
    (AttachmentStyle.HOPELESS_ROMANTIC, AttachmentStyle.HOPELESS_ROMANTIC): 86.0,
}


def attachment_pair_score(a: AttachmentStyle, b: AttachmentStyle) -> float:
    if (a, b) in ATTACHMENT_PAIR_SYNERGY:
        return ATTACHMENT_PAIR_SYNERGY[(a, b)]
    return ATTACHMENT_PAIR_SYNERGY.get((b, a), 65.0)


def vibe_harmony_multiplier(vibe_a: ConversationVibe, vibe_b: ConversationVibe) -> float:
    return float(VIBE_HARMONY_MATRIX.get(vibe_a, {}).get(vibe_b, 1.0))


def compute_latent_compatibility(left: ChemistryProfile, right: ChemistryProfile) -> ChemistryDiagnostic:
    """Analytical-only compatibility breakdown for CLI inspection and post-hoc telemetry.

    Resident AI in `activities.py` is strictly forbidden from calling this function (verified by `T05`).
    """
    shared = tuple(sorted(left.interests & right.interests, key=lambda t: t.value))
    union_n = max(1, len(left.interests | right.interests))
    jaccard = len(shared) / float(union_n)
    interest_score = min(100.0, 32.0 + jaccard * 145.0)

    h1 = vibe_harmony_multiplier(left.primary_vibe, right.primary_vibe)
    h2 = vibe_harmony_multiplier(left.primary_vibe, right.secondary_vibe)
    h3 = vibe_harmony_multiplier(left.secondary_vibe, right.primary_vibe)
    vibe_score = max(20.0, min(100.0, ((h1 * 0.5 + h2 * 0.25 + h3 * 0.25) - 0.55) * 125.0))

    att_score = attachment_pair_score(left.attachment, right.attachment)

    extro_gap = abs(left.traits.extroversion - right.traits.extroversion)
    thrift_gap = abs(left.traits.thrift - right.traits.thrift)
    career_gap = abs(left.traits.career_focus - right.traits.career_focus)
    ll_bonus = 12.0 if left.love_language == right.love_language else 0.0
    lifestyle_score = max(
        20.0,
        min(100.0, 88.0 - extro_gap * 28.0 - thrift_gap * 26.0 - career_gap * 18.0 + ll_bonus),
    )

    frictions: List[str] = []
    if {left.attachment, right.attachment} == {AttachmentStyle.ANXIOUS, AttachmentStyle.AVOIDANT}:
        frictions.append("anxious_avoidant_push_pull")
    if (
        DealbreakerIck.CHRONICALLY_LATE in left.icks and right.traits.punctuality < 0.38
    ) or (
        DealbreakerIck.CHRONICALLY_LATE in right.icks and left.traits.punctuality < 0.38
    ):
        frictions.append("punctuality_clash")
    if (
        DealbreakerIck.FLASHY_OVERSPENDING in left.icks and right.traits.thrift < 0.30
    ) or (
        DealbreakerIck.STINGY_BILL_SPLITTING in left.icks and right.traits.thrift > 0.78
    ):
        frictions.append("money_style_clash")
    if not shared and (
        DealbreakerIck.ZERO_SHARED_HOBBIES in left.icks
        or DealbreakerIck.ZERO_SHARED_HOBBIES in right.icks
    ):
        frictions.append("no_shared_hobbies")

    penalty = len(frictions) * 6.5
    overall = max(
        5.0,
        min(
            99.0,
            interest_score * 0.28
            + vibe_score * 0.26
            + att_score * 0.24
            + lifestyle_score * 0.22
            - penalty,
        ),
    )
    return ChemistryDiagnostic(
        overall_score=round(overall, 2),
        interest_overlap_score=round(interest_score, 2),
        vibe_harmony_score=round(vibe_score, 2),
        attachment_synergy_score=round(att_score, 2),
        lifestyle_alignment_score=round(lifestyle_score, 2),
        shared_interests=shared,
        friction_notes=tuple(frictions),
    )
