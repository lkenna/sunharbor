"""Personal creative & athletic hobby projects, collaborative sessions, showcases, and handmade keepsakes."""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Mapping, Optional, Sequence, Set, Tuple

from sunharbor.traits import InterestTag, LoveLanguage, StatBlock, StatName


class ProjectQuality(str, Enum):
    CHARMING_AMATEUR = "charming_amateur"
    POLISHED = "polished"
    GALLERY_WORTHY = "gallery_worthy"


QUALITY_DELIGHT_BONUS: Dict[ProjectQuality, float] = {
    ProjectQuality.CHARMING_AMATEUR: 4.5,
    ProjectQuality.POLISHED: 8.5,
    ProjectQuality.GALLERY_WORTHY: 13.5,
}


@dataclass(frozen=True)
class HobbyProjectSpec:
    project_id: str
    title: str
    primary_interest: InterestTag
    secondary_interest: InterestTag
    trained_stat: StatName
    supplies_cost: int
    sessions_required: int
    keepsake_name: str
    matched_love_language: LoveLanguage
    collaborative_friendly: bool = True


HOBBY_PROJECT_CATALOG: Dict[str, HobbyProjectSpec] = {
    p.project_id: p
    for p in (
        HobbyProjectSpec(
            "harbor_watercolor_triptych",
            "Paint a Harbor Lighthouse Triptych",
            InterestTag.WATERCOLOR_ART,
            InterestTag.ARCHITECTURE,
            StatName.STYLE,
            supplies_cost=26,
            sessions_required=4,
            keepsake_name="Framed Harbor Dawn Watercolor",
            matched_love_language=LoveLanguage.THOUGHTFUL_GIFTS,
        ),
        HobbyProjectSpec(
            "stoneware_pour_over_set",
            "Throw a Glazed Ceramic Pour-Over Set",
            InterestTag.CERAMICS,
            InterestTag.ESPRESSO_CRAFT,
            StatName.CHARM,
            supplies_cost=30,
            sessions_required=5,
            keepsake_name="Hand-Glazed Seafoam Pour-Over Dripper",
            matched_love_language=LoveLanguage.ACTS_OF_SERVICE,
        ),
        HobbyProjectSpec(
            "coastal_zine_anthology",
            "Bind an Illustrated Poetry & Photo Zine",
            InterestTag.POETRY,
            InterestTag.FILM_PHOTOGRAPHY,
            StatName.WIT,
            supplies_cost=18,
            sessions_required=4,
            keepsake_name="Numbered Handmade Risograph Zine",
            matched_love_language=LoveLanguage.WORDS_OF_AFFIRMATION,
        ),
        HobbyProjectSpec(
            "pressed_herbarium_journal",
            "Catalog Sunharbor Cliffside Flora",
            InterestTag.BOTANY,
            InterestTag.TIDEPOOL_ECOLOGY,
            StatName.EMPATHY,
            supplies_cost=16,
            sessions_required=4,
            keepsake_name="Linen-Bound Cliffside Herbarium",
            matched_love_language=LoveLanguage.QUALITY_TIME,
        ),
        HobbyProjectSpec(
            "restored_tube_amp_mixtape",
            "Curate & Dub an Analog Jazz Reel",
            InterestTag.VINYL_RECORDS,
            InterestTag.LIVE_JAZZ,
            StatName.STYLE,
            supplies_cost=28,
            sessions_required=4,
            keepsake_name="Hand-Labeled Late-Night Jazz Cassette",
            matched_love_language=LoveLanguage.WORDS_OF_AFFIRMATION,
        ),
        HobbyProjectSpec(
            "laminated_pastry_mastery",
            "Perfect Wild-Berry Kouign-Amann Tin",
            InterestTag.BAKING,
            InterestTag.STREET_FOOD,
            StatName.CHARM,
            supplies_cost=22,
            sessions_required=3,
            keepsake_name="Warm Ribboned Kouign-Amann Tin",
            matched_love_language=LoveLanguage.ACTS_OF_SERVICE,
        ),
        HobbyProjectSpec(
            "custom_woodcut_boardgame",
            "Carve a Two-Player Harbor Tile Game",
            InterestTag.BOARD_GAMES,
            InterestTag.RETRO_GAMES,
            StatName.WIT,
            supplies_cost=32,
            sessions_required=5,
            keepsake_name="Cedar-Boxed Two-Player Harbor Game",
            matched_love_language=LoveLanguage.QUALITY_TIME,
        ),
        HobbyProjectSpec(
            "headland_10k_challenge",
            "Train for the Botanical Cliffside 10K",
            InterestTag.TRAIL_RUNNING,
            InterestTag.BOULDERING,
            StatName.COMPOSURE,
            supplies_cost=15,
            sessions_required=4,
            keepsake_name="Engraved Finisher Brass Compass",
            matched_love_language=LoveLanguage.SHARED_ADVENTURE,
        ),
        HobbyProjectSpec(
            "night_sky_silver_prints",
            "Develop Long-Exposure Starlight Prints",
            InterestTag.STARGAZING,
            InterestTag.FILM_PHOTOGRAPHY,
            StatName.COMPOSURE,
            supplies_cost=29,
            sessions_required=4,
            keepsake_name="Darkroom Silver-Gelatin Starlight Print",
            matched_love_language=LoveLanguage.THOUGHTFUL_GIFTS,
        ),
    )
}


@dataclass(frozen=True)
class HandmadeKeepsake:
    keepsake_uid: str
    project_id: str
    name: str
    creator_id: str
    co_creator_id: Optional[str]
    quality: ProjectQuality
    primary_interest: InterestTag
    secondary_interest: InterestTag
    matched_love_language: LoveLanguage
    completed_slot: int

    def evaluate_gift_impact(
        self,
        recipient_id: str,
        recipient_interests: Set[InterestTag],
        recipient_love_language: LoveLanguage,
    ) -> float:
        base = QUALITY_DELIGHT_BONUS[self.quality]
        interest_hits = len({self.primary_interest, self.secondary_interest} & recipient_interests)
        shared_build_bonus = 4.5 if self.co_creator_id == recipient_id else 0.0
        ll_bonus = 3.5 if self.matched_love_language == recipient_love_language else 1.0
        return round(base + interest_hits * 4.2 + shared_build_bonus + ll_bonus, 2)


@dataclass
class ActiveHobbyProject:
    project_id: str
    started_slot: int
    sessions_completed: int = 0
    collaborator_sessions: Dict[str, int] = field(default_factory=dict)

    def spec(self) -> HobbyProjectSpec:
        return HOBBY_PROJECT_CATALOG[self.project_id]

    def is_finished(self) -> bool:
        return self.sessions_completed >= self.spec().sessions_required

    def top_collaborator(self) -> Optional[str]:
        if not self.collaborator_sessions:
            return None
        return max(self.collaborator_sessions.items(), key=lambda kv: kv[1])[0]


class HobbyPortfolio:
    """Tracks one resident's ongoing hobby projects, completed keepsakes, and showcase ribbons."""

    def __init__(self, owner_id: str) -> None:
        self.owner_id = owner_id
        self.active_project: Optional[ActiveHobbyProject] = None
        self.completed_projects_count: int = 0
        self.keepsakes: List[HandmadeKeepsake] = []
        self.showcase_ribbons: int = 0
        self._seq: int = 1

    def choose_next_project_spec(self, interests: Set[InterestTag], max_budget: int, rng: random.Random) -> Optional[HobbyProjectSpec]:
        affordable = [
            spec
            for spec in HOBBY_PROJECT_CATALOG.values()
            if spec.supplies_cost <= max_budget
        ]
        if not affordable:
            return None
        scored = [
            (
                len({spec.primary_interest, spec.secondary_interest} & interests) * 4.0 + rng.uniform(0.0, 1.5),
                spec,
            )
            for spec in affordable
        ]
        scored.sort(key=lambda pair: pair[0], reverse=True)
        return scored[0][1]

    def start_project(self, spec: HobbyProjectSpec, slot_index: int) -> ActiveHobbyProject:
        proj = ActiveHobbyProject(project_id=spec.project_id, started_slot=int(slot_index))
        self.active_project = proj
        return proj

    def work_on_project(
        self,
        slot_index: int,
        stats: StatBlock,
        rng: random.Random,
        collaborator_id: Optional[str] = None,
    ) -> Optional[HandmadeKeepsake]:
        """Advance `active_project` by 1 session; returns a `HandmadeKeepsake` upon completion."""
        proj = self.active_project
        if proj is None:
            return None

        spec = proj.spec()
        proj.sessions_completed += 1
        if collaborator_id is not None and collaborator_id != self.owner_id:
            proj.collaborator_sessions[collaborator_id] = proj.collaborator_sessions.get(collaborator_id, 0) + 1

        stats.gain_practice(spec.trained_stat, 9 if collaborator_id else 7)
        if not proj.is_finished():
            return None

        stat_val = stats.get(spec.trained_stat)
        collab_bonus = 10 if proj.collaborator_sessions else 0
        roll = stat_val + collab_bonus + rng.randint(-12, 18)
        if roll >= 78:
            quality = ProjectQuality.GALLERY_WORTHY
            self.showcase_ribbons += 1
        elif roll >= 48:
            quality = ProjectQuality.POLISHED
        else:
            quality = ProjectQuality.CHARMING_AMATEUR

        uid = f"keep_{self.owner_id}_{self._seq:03d}"
        self._seq += 1
        keepsake = HandmadeKeepsake(
            keepsake_uid=uid,
            project_id=spec.project_id,
            name=spec.keepsake_name,
            creator_id=self.owner_id,
            co_creator_id=proj.top_collaborator(),
            quality=quality,
            primary_interest=spec.primary_interest,
            secondary_interest=spec.secondary_interest,
            matched_love_language=spec.matched_love_language,
            completed_slot=int(slot_index),
        )
        self.keepsakes.append(keepsake)
        self.completed_projects_count += 1
        self.active_project = None
        return keepsake

    def pop_best_keepsake_for_crush(
        self,
        crush_id: str,
        known_interests: Set[InterestTag],
        known_love_language: Optional[LoveLanguage],
    ) -> Optional[HandmadeKeepsake]:
        if not self.keepsakes:
            return None
        best_idx = max(
            range(len(self.keepsakes)),
            key=lambda i: self.keepsakes[i].evaluate_gift_impact(
                crush_id,
                known_interests,
                known_love_language or LoveLanguage.QUALITY_TIME,
            ),
        )
        return self.keepsakes.pop(best_idx)
