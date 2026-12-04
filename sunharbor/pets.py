"""Resident pet companions, boardwalk dog-walks, pet-allergy/personality chemistry, and care."""

from __future__ import annotations

import random
from dataclasses import dataclass
from enum import Enum
from typing import Dict, List, Optional, Sequence, Tuple

from sunharbor.venues import VenueCategory


class PetSpecies(str, Enum):
    GOLDEN_RETRIEVER = "golden_retriever"
    PEMBROKE_CORGI = "pembroke_corgi"
    HARBOR_TABBY_CAT = "harbor_tabby_cat"
    TUXEDO_CAT = "tuxedo_cat"
    GREYHOUND_MIX = "greyhound_mix"
    LOP_EARED_RABBIT = "lop_eared_rabbit"


DOG_SPECIES: frozenset[PetSpecies] = frozenset(
    {
        PetSpecies.GOLDEN_RETRIEVER,
        PetSpecies.PEMBROKE_CORGI,
        PetSpecies.GREYHOUND_MIX,
    }
)


class PetTemperament(str, Enum):
    GOOFY_EXTROVERT = "goofy_extrovert"
    SHY_SWEETHEART = "shy_sweetheart"
    REGAL_JUDGE = "regal_judge"
    ZOOMIE_CHAOS = "zoomie_chaos"
    GENTLE_SHADOW = "gentle_shadow"


class PetAffinity(str, Enum):
    ADULT_ANIMAL_ADMIRER = "animal_admirer"
    DOG_ENTHUSIAST = "dog_enthusiast"
    CAT_DEVOTEE = "cat_devotee"
    NEUTRAL_POLITE = "neutral_polite"
    MILD_DANDER_ALLERGY = "mild_dander_allergy"


PET_NAMES_POOL: Tuple[str, ...] = (
    "Biscuit", "Mochi", "Barnaby", "Clover", "Figaro", "Pebble",
    "Waffles", "Juniper", "Otis", "kipper", "Maple", "Pippin",
    "pretzel", "Sable", "Anchovy", "Turnip", "Nori", "Gatsby",
)

PET_ICEBREAKER_ACTIONS: Dict[PetTemperament, Tuple[str, ...]] = {
    PetTemperament.GOOFY_EXTROVERT: (
        "trotted straight over with a driftwood stick offering",
        "rested a chin on their sneaker within four seconds",
    ),
    PetTemperament.SHY_SWEETHEART: (
        "peeked from behind their owner's ankle before cautiously sniffing a hand",
        "melted into ear scratches after a shy first minute",
    ),
    PetTemperament.REGAL_JUDGE: (
        "observed the conversation like a tiny Victorian magistrate before approving",
        "allowed exactly two polite head pats with dignified poise",
    ),
    PetTemperament.ZOOMIE_CHAOS: (
        "tangled both leashes in a joyful figure-eight spin",
        "chased a floating sea-foam bubble across the boardwalk",
    ),
    PetTemperament.GENTLE_SHADOW: (
        "curled up calmly beside the cafe bench leg",
        "walked heel-to-heel at a soothing harbor stroll pace",
    ),
}


@dataclass
class PetCompanion:
    pet_id: str
    name: str
    species: PetSpecies
    temperament: PetTemperament
    owner_id: str
    affection_level: float = 75.0    # 0..100 well-cared-for bond
    grooming_neatness: float = 80.0  # 0..100 affects dander & home impression
    tricks_learned: int = 1

    def can_accompany_to_venue(self, category: VenueCategory, is_outdoor: bool) -> bool:
        if self.species not in DOG_SPECIES:
            return False
        if is_outdoor:
            return True
        return category in {VenueCategory.CAFE, VenueCategory.PARK, VenueCategory.PIER, VenueCategory.BAKERY}

    def care_and_walk_step(self) -> None:
        self.affection_level = round(min(100.0, self.affection_level + 4.0), 2)
        self.grooming_neatness = round(min(100.0, self.grooming_neatness + 3.5), 2)

    def daily_drift(self) -> None:
        self.grooming_neatness = round(max(25.0, self.grooming_neatness - 3.0), 2)


@dataclass(frozen=True)
class PetEncounterResult:
    pet_name: str
    species: PetSpecies
    temperament: PetTemperament
    spark_bonus_owner: float
    spark_bonus_observer: float
    comfort_bonus: float
    allergy_sniffle_triggered: bool
    blurb: str


def sample_pet_for_resident(
    owner_id: str,
    person_index: int,
    warmth_trait: float,
    extroversion_trait: float,
    rng: random.Random,
) -> Tuple[PetAffinity, Optional[PetCompanion]]:
    """Assign a `PetAffinity` and (for ~45% of residents) a beloved pet companion."""
    affinity = rng.choices(
        (
            PetAffinity.ADULT_ANIMAL_ADMIRER,
            PetAffinity.DOG_ENTHUSIAST,
            PetAffinity.CAT_DEVOTEE,
            PetAffinity.NEUTRAL_POLITE,
            PetAffinity.MILD_DANDER_ALLERGY,
        ),
        weights=(0.30, 0.24, 0.22, 0.16, 0.08),
        k=1,
    )[0]

    if affinity == PetAffinity.MILD_DANDER_ALLERGY or rng.random() > (0.35 + warmth_trait * 0.22):
        return affinity, None

    if affinity == PetAffinity.DOG_ENTHUSIAST or (extroversion_trait >= 0.55 and affinity != PetAffinity.CAT_DEVOTEE):
        species = rng.choice((PetSpecies.GOLDEN_RETRIEVER, PetSpecies.PEMBROKE_CORGI, PetSpecies.GREYHOUND_MIX))
    elif affinity == PetAffinity.CAT_DEVOTEE:
        species = rng.choice((PetSpecies.HARBOR_TABBY_CAT, PetSpecies.TUXEDO_CAT))
    else:
        species = rng.choice(tuple(PetSpecies))

    temp = rng.choice(tuple(PetTemperament))
    pname = PET_NAMES_POOL[(person_index * 3 + rng.randint(0, 11)) % len(PET_NAMES_POOL)].title()
    pet = PetCompanion(
        pet_id=f"pet_{owner_id}",
        name=pname,
        species=species,
        temperament=temp,
        owner_id=owner_id,
        tricks_learned=rng.randint(1, 4),
    )
    return affinity, pet


def evaluate_pet_icebreaker(
    pet: PetCompanion,
    observer_affinity: PetAffinity,
    is_indoor_home: bool,
    rng: random.Random,
) -> PetEncounterResult:
    """Compute mutual charm/comfort shifts when `pet` interacts with `observer_affinity`."""
    blurb_choice = rng.choice(PET_ICEBREAKER_ACTIONS[pet.temperament])
    full_blurb = f"{pet.name} ({pet.species.value}) {blurb_choice}"

    if observer_affinity == PetAffinity.MILD_DANDER_ALLERGY:
        allergy_hit = is_indoor_home and pet.grooming_neatness < 72.0
        return PetEncounterResult(
            pet_name=pet.name,
            species=pet.species,
            temperament=pet.temperament,
            spark_bonus_owner=0.5,
            spark_bonus_observer=-1.8 if allergy_hit else 0.4,
            comfort_bonus=-2.5 if allergy_hit else 1.0,
            allergy_sniffle_triggered=allergy_hit,
            blurb=full_blurb,
        )

    is_dog = pet.species in DOG_SPECIES
    enthusiast_match = (
        observer_affinity == PetAffinity.ADULT_ANIMAL_ADMIRER
        or (is_dog and observer_affinity == PetAffinity.DOG_ENTHUSIAST)
        or (not is_dog and observer_affinity == PetAffinity.CAT_DEVOTEE)
    )
    spark_obs = 3.8 if enthusiast_match else 1.6
    # Seeing someone treat your pet kindly warms the owner's heart too!
    spark_own = 3.2 if enthusiast_match else 1.2
    comf = 4.2 if enthusiast_match else 2.0

    return PetEncounterResult(
        pet_name=pet.name,
        species=pet.species,
        temperament=pet.temperament,
        spark_bonus_owner=round(spark_own + rng.uniform(0.0, 1.0), 2),
        spark_bonus_observer=round(spark_obs + rng.uniform(0.0, 1.2), 2),
        comfort_bonus=round(comf, 2),
        allergy_sniffle_triggered=False,
        blurb=full_blurb,
    )
