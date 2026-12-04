"""2D Sunharbor coastal town map, districts, 12 date venues, Bresenham LOS, A* routing, and viewports."""

from __future__ import annotations

import heapq
from dataclasses import dataclass
from enum import Enum
from typing import Dict, Iterable, List, Mapping, Optional, Sequence, Set, Tuple

from sunharbor.calendar import TimeSlot
from sunharbor.traits import ConversationVibe, InterestTag

Coord = Tuple[int, int]


class DistrictId(str, Enum):
    HARBORFRONT = "harborfront"
    OLD_TOWN_ARTS = "old_town_arts"
    BOTANICAL_HILL = "botanical_hill"
    MARKET_SQUARE = "market_square"
    MAPLE_COMMONS = "maple_commons"


ALL_DISTRICTS: Tuple[DistrictId, ...] = tuple(DistrictId)

DISTRICT_HOME_ANCHORS: Dict[DistrictId, Coord] = {
    DistrictId.MAPLE_COMMONS: (10, 10),
    DistrictId.OLD_TOWN_ARTS: (28, 10),
    DistrictId.BOTANICAL_HILL: (52, 10),
    DistrictId.MARKET_SQUARE: (28, 22),
    DistrictId.HARBORFRONT: (30, 34),
}


class TileKind(str, Enum):
    SIDEWALK = "sidewalk"
    COBBLE_PLAZA = "cobble_plaza"
    PARK_LAWN = "park_lawn"
    BOARDWALK = "boardwalk"
    INDOOR_FLOOR = "indoor_floor"
    BUILDING_WALL = "building_wall"
    HARBOR_WATER = "harbor_water"


TILE_WALK_COST: Dict[TileKind, float] = {
    TileKind.SIDEWALK: 0.85,
    TileKind.COBBLE_PLAZA: 0.90,
    TileKind.BOARDWALK: 0.95,
    TileKind.INDOOR_FLOOR: 1.00,
    TileKind.PARK_LAWN: 1.15,
    TileKind.BUILDING_WALL: 999_999.0,
    TileKind.HARBOR_WATER: 999_999.0,
}

BLOCKING_SIGHT_TILES: frozenset[TileKind] = frozenset({TileKind.BUILDING_WALL})
NON_WALKABLE_TILES: frozenset[TileKind] = frozenset({TileKind.BUILDING_WALL, TileKind.HARBOR_WATER})


class VenueCategory(str, Enum):
    CAFE = "cafe"
    BOOKSHOP = "bookshop"
    PARK = "park"
    ARCADE = "arcade"
    GALLERY = "gallery"
    BISTRO = "bistro"
    GYM = "gym"
    MARKET = "market"
    LOUNGE = "lounge"
    PIER = "pier"
    STUDIO = "studio"
    BAKERY = "bakery"
    SHOPPING = "shopping"


@dataclass(frozen=True)
class VenueSpec:
    venue_id: str
    name: str
    category: VenueCategory
    district: DistrictId
    door_pos: Coord
    interior_bounds: Tuple[int, int, int, int]  # (x0, y0, x1, y1)
    cost_per_person: int
    noise_level: int         # 1 (whisper-quiet) .. 5 (loud crowd)
    intimacy_rating: int     # 1 (casual public) .. 5 (candlelit romantic)
    dress_code_tier: int     # 1 (casual/athletic) .. 4 (upscale evening)
    is_outdoor: bool
    capacity: int
    open_slots: Tuple[TimeSlot, ...]
    favored_interests: Tuple[InterestTag, ...]
    favored_vibes: Tuple[ConversationVibe, ...]
    signature_treat: str


VENUE_CATALOG: Dict[str, VenueSpec] = {
    v.venue_id: v
    for v in (
        VenueSpec(
            venue_id="driftwood_roastery",
            name="Driftwood Coffee Roastery",
            category=VenueCategory.CAFE,
            district=DistrictId.OLD_TOWN_ARTS,
            door_pos=(18, 16),
            interior_bounds=(15, 12, 21, 15),
            cost_per_person=9,
            noise_level=2,
            intimacy_rating=3,
            dress_code_tier=2,
            is_outdoor=False,
            capacity=14,
            open_slots=(TimeSlot.MORNING, TimeSlot.AFTERNOON, TimeSlot.EVENING),
            favored_interests=(InterestTag.ESPRESSO_CRAFT, InterestTag.INDIE_FICTION, InterestTag.POETRY),
            favored_vibes=(ConversationVibe.COZY_SMALLTALK, ConversationVibe.DEEP_QUESTIONS),
            signature_treat="Cardamom Sea-Salt Latte",
        ),
        VenueSpec(
            venue_id="page_and_press",
            name="Page & Press Indie Bookshop",
            category=VenueCategory.BOOKSHOP,
            district=DistrictId.OLD_TOWN_ARTS,
            door_pos=(28, 16),
            interior_bounds=(25, 12, 31, 15),
            cost_per_person=14,
            noise_level=1,
            intimacy_rating=3,
            dress_code_tier=2,
            is_outdoor=False,
            capacity=12,
            open_slots=(TimeSlot.MORNING, TimeSlot.AFTERNOON, TimeSlot.EVENING),
            favored_interests=(InterestTag.INDIE_FICTION, InterestTag.POETRY, InterestTag.ARCHITECTURE),
            favored_vibes=(ConversationVibe.HOBBY_GEEKOUT, ConversationVibe.DEEP_QUESTIONS),
            signature_treat="Used Hardcover & Chamomile Tea",
        ),
        VenueSpec(
            venue_id="kiln_and_clay",
            name="Kiln & Clay Pottery Studio",
            category=VenueCategory.STUDIO,
            district=DistrictId.OLD_TOWN_ARTS,
            door_pos=(38, 16),
            interior_bounds=(35, 12, 41, 15),
            cost_per_person=28,
            noise_level=2,
            intimacy_rating=4,
            dress_code_tier=1,
            is_outdoor=False,
            capacity=10,
            open_slots=(TimeSlot.AFTERNOON, TimeSlot.EVENING),
            favored_interests=(InterestTag.CERAMICS, InterestTag.WATERCOLOR_ART),
            favored_vibes=(ConversationVibe.PLAYFUL_BANTER, ConversationVibe.HOBBY_GEEKOUT),
            signature_treat="Wheel-Throwing Couples Session",
        ),
        VenueSpec(
            venue_id="tidepool_park",
            name="Tidepool Botanical Gardens",
            category=VenueCategory.PARK,
            district=DistrictId.BOTANICAL_HILL,
            door_pos=(50, 16),
            interior_bounds=(47, 11, 58, 15),
            cost_per_person=0,
            noise_level=1,
            intimacy_rating=4,
            dress_code_tier=1,
            is_outdoor=True,
            capacity=22,
            open_slots=(TimeSlot.MORNING, TimeSlot.AFTERNOON, TimeSlot.EVENING, TimeSlot.LATE_NIGHT),
            favored_interests=(InterestTag.BOTANY, InterestTag.TIDEPOOL_ECOLOGY, InterestTag.STARGAZING, InterestTag.TRAIL_RUNNING),
            favored_vibes=(ConversationVibe.COZY_SMALLTALK, ConversationVibe.DEEP_QUESTIONS),
            signature_treat="Glasshouse Fern Walk",
        ),
        VenueSpec(
            venue_id="hearthside_bakery",
            name="Hearthside Sourdough & Pastry",
            category=VenueCategory.BAKERY,
            district=DistrictId.MAPLE_COMMONS,
            door_pos=(10, 20),
            interior_bounds=(6, 21, 13, 24),
            cost_per_person=11,
            noise_level=2,
            intimacy_rating=3,
            dress_code_tier=1,
            is_outdoor=False,
            capacity=12,
            open_slots=(TimeSlot.MORNING, TimeSlot.AFTERNOON, TimeSlot.EVENING),
            favored_interests=(InterestTag.BAKING, InterestTag.ESPRESSO_CRAFT, InterestTag.BOARD_GAMES),
            favored_vibes=(ConversationVibe.COZY_SMALLTALK, ConversationVibe.PLAYFUL_BANTER),
            signature_treat="Warm Almond Kouign-Amann",
        ),
        VenueSpec(
            venue_id="cragstone_gym",
            name="Cragstone Bouldering & Fitness",
            category=VenueCategory.GYM,
            district=DistrictId.MAPLE_COMMONS,
            door_pos=(10, 28),
            interior_bounds=(6, 29, 13, 32),
            cost_per_person=18,
            noise_level=3,
            intimacy_rating=2,
            dress_code_tier=1,
            is_outdoor=False,
            capacity=16,
            open_slots=(TimeSlot.MORNING, TimeSlot.AFTERNOON, TimeSlot.EVENING),
            favored_interests=(InterestTag.BOULDERING, InterestTag.TRAIL_RUNNING),
            favored_vibes=(ConversationVibe.PLAYFUL_BANTER, ConversationVibe.AMBITIOUS_DREAMS),
            signature_treat="Top-Rope Belay Challenge",
        ),
        VenueSpec(
            venue_id="lantern_night_market",
            name="Lantern Open-Air Market",
            category=VenueCategory.MARKET,
            district=DistrictId.MARKET_SQUARE,
            door_pos=(24, 24),
            interior_bounds=(20, 25, 29, 29),
            cost_per_person=19,
            noise_level=4,
            intimacy_rating=3,
            dress_code_tier=2,
            is_outdoor=True,
            capacity=24,
            open_slots=(TimeSlot.AFTERNOON, TimeSlot.EVENING, TimeSlot.LATE_NIGHT),
            favored_interests=(InterestTag.STREET_FOOD, InterestTag.THRIFT_VINTAGE, InterestTag.VINYL_RECORDS),
            favored_vibes=(ConversationVibe.PLAYFUL_BANTER, ConversationVibe.HOBBY_GEEKOUT),
            signature_treat="Crispy Scallion Pancakes & Yuzu Fizz",
        ),
        VenueSpec(
            venue_id="pixel_cove_arcade",
            name="Pixel Cove Retro Arcade",
            category=VenueCategory.ARCADE,
            district=DistrictId.MARKET_SQUARE,
            door_pos=(38, 24),
            interior_bounds=(34, 25, 42, 28),
            cost_per_person=16,
            noise_level=5,
            intimacy_rating=2,
            dress_code_tier=1,
            is_outdoor=False,
            capacity=18,
            open_slots=(TimeSlot.AFTERNOON, TimeSlot.EVENING, TimeSlot.LATE_NIGHT),
            favored_interests=(InterestTag.RETRO_GAMES, InterestTag.BOARD_GAMES),
            favored_vibes=(ConversationVibe.PLAYFUL_BANTER, ConversationVibe.DRY_HUMOR),
            signature_treat="Co-Op Rhythm Cabinet Tokens",
        ),
        VenueSpec(
            venue_id="saltlight_gallery",
            name="Saltlight Contemporary Gallery",
            category=VenueCategory.GALLERY,
            district=DistrictId.HARBORFRONT,
            door_pos=(48, 24),
            interior_bounds=(45, 25, 53, 28),
            cost_per_person=20,
            noise_level=1,
            intimacy_rating=4,
            dress_code_tier=3,
            is_outdoor=False,
            capacity=14,
            open_slots=(TimeSlot.AFTERNOON, TimeSlot.EVENING),
            favored_interests=(InterestTag.WATERCOLOR_ART, InterestTag.FILM_PHOTOGRAPHY, InterestTag.ARCHITECTURE),
            favored_vibes=(ConversationVibe.DEEP_QUESTIONS, ConversationVibe.DRY_HUMOR),
            signature_treat="Twilight Coastal Photo Exhibit",
        ),
        VenueSpec(
            venue_id="vela_rooftop_bistro",
            name="Vela Candlelight Rooftop Bistro",
            category=VenueCategory.BISTRO,
            district=DistrictId.HARBORFRONT,
            door_pos=(18, 34),
            interior_bounds=(14, 30, 22, 33),
            cost_per_person=54,
            noise_level=2,
            intimacy_rating=5,
            dress_code_tier=4,
            is_outdoor=False,
            capacity=14,
            open_slots=(TimeSlot.EVENING, TimeSlot.LATE_NIGHT),
            favored_interests=(InterestTag.STREET_FOOD, InterestTag.ARCHITECTURE, InterestTag.SAILING),
            favored_vibes=(ConversationVibe.DEEP_QUESTIONS, ConversationVibe.AMBITIOUS_DREAMS),
            signature_treat="Seared Scallops & Harbor View Table",
        ),
        VenueSpec(
            venue_id="blue_note_lounge",
            name="Blue Note Harbor Jazz Lounge",
            category=VenueCategory.LOUNGE,
            district=DistrictId.HARBORFRONT,
            door_pos=(42, 34),
            interior_bounds=(38, 30, 46, 33),
            cost_per_person=32,
            noise_level=3,
            intimacy_rating=4,
            dress_code_tier=3,
            is_outdoor=False,
            capacity=16,
            open_slots=(TimeSlot.EVENING, TimeSlot.LATE_NIGHT),
            favored_interests=(InterestTag.LIVE_JAZZ, InterestTag.VINYL_RECORDS, InterestTag.POETRY),
            favored_vibes=(ConversationVibe.PLAYFUL_BANTER, ConversationVibe.DRY_HUMOR, ConversationVibe.DEEP_QUESTIONS),
            signature_treat="Velvet Booth & Quartet Set",
        ),
        VenueSpec(
            venue_id="sunset_pier",
            name="Sunset Lighthouse Boardwalk",
            category=VenueCategory.PIER,
            district=DistrictId.HARBORFRONT,
            door_pos=(30, 36),
            interior_bounds=(26, 36, 35, 38),
            cost_per_person=4,
            noise_level=2,
            intimacy_rating=5,
            dress_code_tier=1,
            is_outdoor=True,
            capacity=26,
            open_slots=(TimeSlot.MORNING, TimeSlot.AFTERNOON, TimeSlot.EVENING, TimeSlot.LATE_NIGHT),
            favored_interests=(InterestTag.SAILING, InterestTag.STARGAZING, InterestTag.TIDEPOOL_ECOLOGY, InterestTag.FILM_PHOTOGRAPHY),
            favored_vibes=(ConversationVibe.DEEP_QUESTIONS, ConversationVibe.COZY_SMALLTALK, ConversationVibe.AMBITIOUS_DREAMS),
            signature_treat="Sea-Breeze Gelato by the Railing",
        ),
        VenueSpec(
            venue_id="harbor_boutique",
            name="Sunharbor Threads & Curios",
            category=VenueCategory.SHOPPING,
            district=DistrictId.MARKET_SQUARE,
            door_pos=(57, 20),
            interior_bounds=(55, 21, 60, 25),
            cost_per_person=0,
            noise_level=2,
            intimacy_rating=1,
            dress_code_tier=1,
            is_outdoor=False,
            capacity=16,
            open_slots=(TimeSlot.MORNING, TimeSlot.AFTERNOON, TimeSlot.EVENING),
            favored_interests=(InterestTag.THRIFT_VINTAGE,),
            favored_vibes=(ConversationVibe.COZY_SMALLTALK,),
            signature_treat="Tailored Coastal Wardrobe & Gift Counter",
        ),
    )
}

DATE_VENUES: Tuple[VenueSpec, ...] = tuple(
    v for v in VENUE_CATALOG.values() if v.category != VenueCategory.SHOPPING
)


@dataclass(frozen=True)
class VisibleResident:
    """Observable outward appearance of a resident within line-of-sight or same venue."""

    person_id: str
    full_name: str
    age: int
    pos: Coord
    venue_id: Optional[str]
    outfit_aesthetic: str
    outfit_formality: int
    mood_band: str          # "radiant", "upbeat", "neutral", "drained" — no hidden internal score!
    activity_tag: str
    appearing_with_id: Optional[str] = None  # Non-null if visibly seated on a date/hangout


@dataclass(frozen=True)
class ViewportSnapshot:
    """Epistemic spatial viewport of one resident at `slot_index`."""

    slot_index: int
    observer_id: str
    observer_pos: Coord
    observer_venue_id: Optional[str]
    visible_residents: Tuple[VisibleResident, ...]
    nearby_venue_ids: Tuple[str, ...]


def mood_to_visible_band(mood: float, battery_low: bool = False) -> str:
    if battery_low:
        return "drained"
    if mood >= 0.78:
        return "radiant"
    if mood >= 0.55:
        return "upbeat"
    if mood >= 0.35:
        return "neutral"
    return "drained"


def bresenham_ray(start: Coord, end: Coord) -> List[Coord]:
    x0, y0 = start
    x1, y1 = end
    pts: List[Coord] = []
    dx = abs(x1 - x0)
    dy = -abs(y1 - y0)
    sx = 1 if x0 < x1 else -1
    sy = 1 if y0 < y1 else -1
    err = dx + dy
    while True:
        pts.append((x0, y0))
        if x0 == x1 and y0 == y1:
            break
        e2 = 2 * err
        if e2 >= dy:
            err += dy
            x0 += sx
        if e2 <= dx:
            err += dx
            y0 += sy
    return pts


class TownMap:
    """64x42 coastal town grid with walled indoor venues, doorway portals, parks, and boardwalk."""

    def __init__(self, width: int = 64, height: int = 42) -> None:
        self.width = int(width)
        self.height = int(height)
        self.tiles: List[List[TileKind]] = [
            [TileKind.SIDEWALK for _ in range(self.width)] for _ in range(self.height)
        ]
        self.venues: Dict[str, VenueSpec] = dict(VENUE_CATALOG)
        self._build_town_geometry()

    def _paint_rect(self, x0: int, y0: int, x1: int, y1: int, kind: TileKind) -> None:
        for y in range(max(0, y0), min(self.height, y1 + 1)):
            for x in range(max(0, x0), min(self.width, x1 + 1)):
                self.tiles[y][x] = kind

    def _enclose_building(self, spec: VenueSpec) -> None:
        x0, y0, x1, y1 = spec.interior_bounds
        if spec.is_outdoor:
            floor = TileKind.BOARDWALK if spec.category == VenueCategory.PIER else (
                TileKind.PARK_LAWN if spec.category == VenueCategory.PARK else TileKind.COBBLE_PLAZA
            )
            self._paint_rect(x0, y0, x1, y1, floor)
            self.tiles[spec.door_pos[1]][spec.door_pos[0]] = TileKind.COBBLE_PLAZA
            return

        # Perimeter building walls around interior_bounds (1 tile border) with doorway cut at door_pos
        wx0, wy0, wx1, wy1 = max(1, x0 - 1), max(1, y0 - 1), min(self.width - 2, x1 + 1), min(self.height - 2, y1 + 1)
        for x in range(wx0, wx1 + 1):
            self.tiles[wy0][x] = TileKind.BUILDING_WALL
            self.tiles[wy1][x] = TileKind.BUILDING_WALL
        for y in range(wy0, wy1 + 1):
            self.tiles[y][wx0] = TileKind.BUILDING_WALL
            self.tiles[y][wx1] = TileKind.BUILDING_WALL

        self._paint_rect(x0, y0, x1, y1, TileKind.INDOOR_FLOOR)
        dx, dy = spec.door_pos
        self.tiles[dy][dx] = TileKind.COBBLE_PLAZA
        # Carve doorway connection between door_pos and nearest interior tile
        ix = max(x0, min(x1, dx))
        iy = max(y0, min(y1, dy))
        for cx, cy in bresenham_ray((dx, dy), (ix, iy)):
            if (cx, cy) != (dx, dy):
                self.tiles[cy][cx] = TileKind.INDOOR_FLOOR

    def _build_town_geometry(self) -> None:
        # Outer border walls and southern ocean harbor water (rows 39..41)
        for x in range(self.width):
            self.tiles[0][x] = TileKind.BUILDING_WALL
            self.tiles[self.height - 1][x] = TileKind.HARBOR_WATER
        for y in range(self.height):
            self.tiles[y][0] = TileKind.BUILDING_WALL
            self.tiles[y][self.width - 1] = TileKind.BUILDING_WALL

        self._paint_rect(1, 39, self.width - 2, 41, TileKind.HARBOR_WATER)
        self._paint_rect(2, 35, self.width - 3, 38, TileKind.BOARDWALK)
        self._paint_rect(14, 16, 56, 24, TileKind.COBBLE_PLAZA)

        for spec in self.venues.values():
            self._enclose_building(spec)
        for spec in self.venues.values():
            self.tiles[spec.door_pos[1]][spec.door_pos[0]] = TileKind.COBBLE_PLAZA

        # Ensure all district home anchors sit on walkable sidewalks
        for pos in DISTRICT_HOME_ANCHORS.values():
            self.tiles[pos[1]][pos[0]] = TileKind.SIDEWALK

    def in_bounds(self, pos: Coord) -> bool:
        return 0 <= pos[0] < self.width and 0 <= pos[1] < self.height

    def is_walkable(self, pos: Coord) -> bool:
        return self.in_bounds(pos) and self.tiles[pos[1]][pos[0]] not in NON_WALKABLE_TILES

    def venue_at(self, pos: Coord) -> Optional[str]:
        for vid, spec in self.venues.items():
            x0, y0, x1, y1 = spec.interior_bounds
            if (x0 <= pos[0] <= x1 and y0 <= pos[1] <= y1) or pos == spec.door_pos:
                return vid
        return None

    def interior_spot_for_venue(self, venue_id: str, index_offset: int = 0) -> Coord:
        spec = self.venues[venue_id]
        x0, y0, x1, y1 = spec.interior_bounds
        span_w = max(1, x1 - x0 + 1)
        span_h = max(1, y1 - y0 + 1)
        px = x0 + (index_offset % span_w)
        py = y0 + ((index_offset // span_w) % span_h)
        if self.is_walkable((px, py)):
            return (px, py)
        return ((x0 + x1) // 2, (y0 + y1) // 2)

    def has_line_of_sight(self, src: Coord, dst: Coord) -> bool:
        for cell in bresenham_ray(src, dst)[1:-1]:
            if not self.in_bounds(cell) or self.tiles[cell[1]][cell[0]] in BLOCKING_SIGHT_TILES:
                return False
        return True

    def find_path(self, start: Coord, goal: Coord, max_expansions: int = 900) -> List[Coord]:
        """Terrain-weighted A* pathfinder returning `[step1, ..., goal]`."""
        if start == goal:
            return []
        if not self.is_walkable(goal):
            return []

        open_heap: List[Tuple[float, int, Coord]] = []
        seq = 0
        heapq.heappush(open_heap, (0.0, seq, start))
        came_from: Dict[Coord, Coord] = {}
        g_score: Dict[Coord, float] = {start: 0.0}
        expansions = 0

        while open_heap and expansions < max_expansions:
            _, _, cur = heapq.heappop(open_heap)
            if cur == goal:
                break
            expansions += 1
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nb = (cur[0] + dx, cur[1] + dy)
                if not self.is_walkable(nb):
                    continue
                step_cost = TILE_WALK_COST.get(self.tiles[nb[1]][nb[0]], 1.0)
                cand_g = g_score[cur] + step_cost
                if cand_g < g_score.get(nb, 1e12):
                    came_from[nb] = cur
                    g_score[nb] = cand_g
                    h = float(abs(goal[0] - nb[0]) + abs(goal[1] - nb[1]))
                    seq += 1
                    heapq.heappush(open_heap, (cand_g + h, seq, nb))

        if goal not in came_from:
            return []
        route: List[Coord] = []
        node = goal
        while node != start:
            route.append(node)
            node = came_from[node]
        route.reverse()
        return route

    def capture_viewport(
        self,
        slot_index: int,
        observer_id: str,
        observer_pos: Coord,
        all_public_appearances: Sequence[VisibleResident],
        sight_radius: int = 12,
    ) -> ViewportSnapshot:
        """Build an epistemic `ViewportSnapshot` bounded by venue walls and line-of-sight."""
        obs_venue = self.venue_at(observer_pos)
        sighted: List[VisibleResident] = []
        ox, oy = observer_pos

        for vr in all_public_appearances:
            if vr.person_id == observer_id:
                continue
            if obs_venue is not None and vr.venue_id == obs_venue:
                sighted.append(vr)
                continue
            if max(abs(vr.pos[0] - ox), abs(vr.pos[1] - oy)) <= sight_radius:
                if self.has_line_of_sight(observer_pos, vr.pos):
                    sighted.append(vr)

        near_venues: List[str] = []
        for vid, spec in self.venues.items():
            if vid == obs_venue or max(abs(spec.door_pos[0] - ox), abs(spec.door_pos[1] - oy)) <= sight_radius:
                near_venues.append(vid)

        return ViewportSnapshot(
            slot_index=slot_index,
            observer_id=observer_id,
            observer_pos=observer_pos,
            observer_venue_id=obs_venue,
            visible_residents=tuple(sighted),
            nearby_venue_ids=tuple(near_venues),
        )
