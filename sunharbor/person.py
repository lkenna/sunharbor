"""Adult Sunharbor residents, schedules, personalities, wardrobes, feelings, and population generator."""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Set, Tuple

from sunharbor.calendar import DayOfWeek, TimeSlot
from sunharbor.careers import ALL_JOBS, JobSpec, is_working_shift
from sunharbor.culinary import PalateProfile
from sunharbor.feelings import FeelingsLedger
from sunharbor.hobbies import HobbyPortfolio
from sunharbor.memories import MemoryScrapbook
from sunharbor.pets import PetAffinity, PetCompanion, sample_pet_for_resident
from sunharbor.traits import (
    ALL_ATTACHMENT_STYLES,
    ALL_ICKS,
    ALL_INTERESTS,
    ALL_LOVE_LANGUAGES,
    ALL_VIBES,
    INTEREST_CLUSTERS,
    MAX_ADULT_AGE,
    MIN_ADULT_AGE,
    AttachmentStyle,
    ChemistryProfile,
    ConversationVibe,
    DealbreakerIck,
    InterestTag,
    LoveLanguage,
    PersonalityVector,
    StatBlock,
)
from sunharbor.venues import ALL_DISTRICTS, DISTRICT_HOME_ANCHORS, Coord, DistrictId
from sunharbor.voice import SocialCadenceController
from sunharbor.wardrobe import ALL_AESTHETICS, StyleAesthetic, WardrobeCloset


FIRST_NAMES: Tuple[str, ...] = (
    "Clara", "Julian", "Maya", "Theo", "Elena", "Samir", "Nora", "Caleb",
    "iris", "Mateo", "Hannah", "Owen", "Tessa", "Liam", "Camille", "Devon",
    "Naomi", "elliot", "Sienna", "Marcus", "Phoebe", "Adrian", "Lydia", "Jonah",
    "Audrey", "Rafael", "Zoe", "Gideon", "Vera", "Miles", "daphne", "Kieran",
    "Nina", "Rowan", "Freya", "Lucas", "Mina", "harper", "Felix", "sylvie",
    "carmen", "bennett", "Esme", "declan", "Astrid", "Victor", "June", "solomon",
)

LAST_NAMES: Tuple[str, ...] = (
    "Mercer", "Castillo", "Lindqvist", "Patel", "Callahan", "Moreau", "Sato", "Holloway",
    "Vance", "Okafor", "Kerr", "bennett", "Delgado", "Takahashi", "Whitaker", "Navarro",
    "Brennan", "Cho", "Alvarez", "Sinclair", "Rousseau", "haddad", "Fletcher", "Vargas",
    "Svensson", "Gallagher", "Bellamy", "Mendoza", "Keane", "Avery", "Donovan", "Lin",
)

PRONOUN_CHOICES: Tuple[str, ...] = ("she/her", "he/him", "they/them")


@dataclass
class Resident:
    """Complete state of one adult resident living and dating in Sunharbor."""

    person_id: str
    full_name: str
    age: int
    pronouns: str
    home_district: DistrictId
    home_pos: Coord
    pos: Coord
    job: JobSpec
    stats: StatBlock
    attachment_style: AttachmentStyle
    love_language: LoveLanguage
    primary_vibe: ConversationVibe
    secondary_vibe: ConversationVibe
    interests: Set[InterestTag]
    icks: Set[DealbreakerIck]
    traits: PersonalityVector
    closet: WardrobeCloset
    feelings: FeelingsLedger
    voice: SocialCadenceController
    hobbies: Optional[HobbyPortfolio] = None
    scrapbook: Optional[MemoryScrapbook] = None
    palate: Optional[PalateProfile] = None
    pet_affinity: PetAffinity = PetAffinity.ADULT_ANIMAL_ADMIRER
    pet: Optional[PetCompanion] = None
    cash: int = 320
    mood: float = 0.68
    confidence: float = 0.58
    current_activity: str = "at_home"
    appearing_with_id: Optional[str] = None
    dates_attended: int = 0
    meet_cutes_had: int = 0
    gifts_given: int = 0
    gifts_received: int = 0
    solo_recharge_count: int = 0
    work_shifts_completed: int = 0
    happenings_experienced: int = 0
    home_evenings_hosted: int = 0
    is_human_controlled: bool = False

    def __post_init__(self) -> None:
        if self.age < MIN_ADULT_AGE:
            raise ValueError(f"Sunharbor residents must be >= {MIN_ADULT_AGE} years old (got {self.age})")
        if self.hobbies is None:
            self.hobbies = HobbyPortfolio(owner_id=self.person_id)
        if self.scrapbook is None:
            self.scrapbook = MemoryScrapbook(owner_id=self.person_id)
        if self.palate is None:
            self.palate = PalateProfile.sample(random.Random(hash(self.person_id) & 0xFFFFFFFF))

    def is_busy_working(self, day_of_week: DayOfWeek, slot: TimeSlot) -> bool:
        return is_working_shift(self.job, day_of_week, slot)

    def adjust_mood(self, delta: float) -> float:
        self.mood = round(max(0.08, min(0.98, self.mood + float(delta))), 3)
        return self.mood

    def adjust_confidence(self, delta: float) -> float:
        self.confidence = round(max(0.10, min(0.98, self.confidence + float(delta))), 3)
        return self.confidence

    def chemistry_profile(self) -> ChemistryProfile:
        return ChemistryProfile(
            person_id=self.person_id,
            attachment=self.attachment_style,
            love_language=self.love_language,
            primary_vibe=self.primary_vibe,
            secondary_vibe=self.secondary_vibe,
            interests=frozenset(self.interests),
            icks=frozenset(self.icks),
            traits=self.traits,
            stats=self.stats,
        )


def _sample_resident_interests(job: JobSpec, traits: PersonalityVector, rng: random.Random) -> Set[InterestTag]:
    picked: Set[InterestTag] = set(job.related_interests[:2])
    cluster_keys = list(INTEREST_CLUSTERS.keys())
    fav_cluster = INTEREST_CLUSTERS[rng.choice(cluster_keys)]
    for tag in rng.sample(list(fav_cluster), k=min(2, len(fav_cluster))):
        picked.add(tag)

    target_count = 5 if traits.openness >= 0.55 else 4
    safety = 0
    while len(picked) < target_count and safety < 30:
        safety += 1
        picked.add(rng.choice(ALL_INTERESTS))
    return picked


def _sample_resident_icks(
    attachment: AttachmentStyle,
    traits: PersonalityVector,
    rng: random.Random,
) -> Set[DealbreakerIck]:
    icks: Set[DealbreakerIck] = set()
    if traits.extroversion < 0.35:
        icks.add(DealbreakerIck.LOUD_CROWDED_SPOTS)
    if traits.punctuality >= 0.68:
        icks.add(DealbreakerIck.CHRONICALLY_LATE)
    if attachment == AttachmentStyle.AVOIDANT:
        icks.add(DealbreakerIck.MOVING_TOO_FAST)
    elif attachment == AttachmentStyle.ANXIOUS:
        icks.add(DealbreakerIck.EMOTIONAL_WALLS)
    if traits.fashion_sense >= 0.70:
        icks.add(DealbreakerIck.UNDERDRESSED_SLOPPY)

    desired = 3 if traits.pickiness >= 0.52 else 2
    pool = list(ALL_ICKS)
    rng.shuffle(pool)
    for cand in pool:
        if len(icks) >= desired:
            break
        icks.add(cand)
    return icks


def generate_resident(person_index: int, rng: random.Random) -> Resident:
    """Deterministically generate a distinct 22..38-year-old adult resident."""
    pid = f"res_{person_index:03d}"
    fname = FIRST_NAMES[person_index % len(FIRST_NAMES)].title()
    lname = LAST_NAMES[(person_index * 5 + rng.randint(0, 7)) % len(LAST_NAMES)].title()
    full_name = f"{fname} {lname}"

    age = rng.randint(MIN_ADULT_AGE, MAX_ADULT_AGE)
    pronouns = rng.choices(PRONOUN_CHOICES, weights=(0.44, 0.44, 0.12), k=1)[0]
    district = ALL_DISTRICTS[person_index % len(ALL_DISTRICTS)]
    anchor = DISTRICT_HOME_ANCHORS[district]
    home_pos: Coord = (anchor[0] + (person_index % 3) - 1, anchor[1] + ((person_index // 3) % 3) - 1)

    job = ALL_JOBS[(person_index * 3 + rng.randint(0, 4)) % len(ALL_JOBS)]
    traits = PersonalityVector.sample(rng)

    # Balanced distribution across all 4 attachment styles
    att_weights = (0.36, 0.24, 0.20, 0.20)
    attachment = rng.choices(ALL_ATTACHMENT_STYLES, weights=att_weights, k=1)[0]
    love_lang = rng.choice(ALL_LOVE_LANGUAGES)

    vibes_shuffled = list(ALL_VIBES)
    rng.shuffle(vibes_shuffled)
    primary_vibe = vibes_shuffled[0]
    secondary_vibe = vibes_shuffled[1]

    interests = _sample_resident_interests(job, traits, rng)
    icks = _sample_resident_icks(attachment, traits, rng)

    stats = StatBlock(
        charm=int(round(32 + traits.warmth * 30 + traits.extroversion * 18 + rng.randint(-6, 10))),
        wit=int(round(32 + traits.humor_drive * 32 + traits.openness * 16 + rng.randint(-6, 10))),
        empathy=int(round(34 + traits.warmth * 36 + rng.randint(-6, 10))),
        style=int(round(30 + traits.fashion_sense * 38 + rng.randint(-6, 10))),
        composure=int(round(30 + traits.resilience * 34 + (1.0 - traits.jealousy_prone) * 14 + rng.randint(-6, 8))),
    )

    preferred_aesthetic: StyleAesthetic = ALL_AESTHETICS[(person_index + rng.randint(0, 5)) % len(ALL_AESTHETICS)]
    closet = WardrobeCloset(preferred_aesthetic=preferred_aesthetic)
    closet.populate_starter_closet(fashion_sense=traits.fashion_sense, rng=rng)

    feelings = FeelingsLedger(owner_id=pid)
    voice = SocialCadenceController(extroversion=traits.extroversion, composure_stat=stats.composure)
    palate = PalateProfile.sample(rng)
    pet_aff, pet_comp = sample_pet_for_resident(pid, person_index, traits.warmth, traits.extroversion, rng)
    initial_cash = int(round(260 + job.weekly_pay * rng.uniform(0.75, 1.65)))

    return Resident(
        person_id=pid,
        full_name=full_name,
        age=age,
        pronouns=pronouns,
        home_district=district,
        home_pos=home_pos,
        pos=home_pos,
        job=job,
        stats=stats,
        attachment_style=attachment,
        love_language=love_lang,
        primary_vibe=primary_vibe,
        secondary_vibe=secondary_vibe,
        interests=interests,
        icks=icks,
        traits=traits,
        closet=closet,
        feelings=feelings,
        voice=voice,
        palate=palate,
        pet_affinity=pet_aff,
        pet=pet_comp,
        cash=initial_cash,
        mood=round(rng.uniform(0.55, 0.82), 3),
        confidence=round(rng.uniform(0.45, 0.78), 3),
    )
