"""
Dungeon generation using Binary Space Partitioning (BSP).

The map is recursively split into two halves, rooms are placed inside
the leaf nodes, then the tree is walked back up to connect siblings
with corridors.  This guarantees every room is reachable.
"""

import random
import numpy as np
from core.constants import (
    MAP_WIDTH, MAP_HEIGHT,
    BSP_MIN_ROOM_SIZE, BSP_MAX_ROOM_SIZE, BSP_ITERATIONS,
    TILE_VOID, TILE_WALL, TILE_FLOOR, TILE_STAIRS_DOWN,
)


class Rect:
    """Axis-aligned rectangle used for rooms and BSP nodes."""
    def __init__(self, x, y, w, h):
        self.x1 = x
        self.y1 = y
        self.x2 = x + w
        self.y2 = y + h

    @property
    def centre(self):
        return ((self.x1 + self.x2) // 2, (self.y1 + self.y2) // 2)

    @property
    def w(self): return self.x2 - self.x1

    @property
    def h(self): return self.y2 - self.y1

    def inner(self, margin=1):
        """Return the interior rect (shrunk by margin on each side)."""
        return Rect(self.x1 + margin, self.y1 + margin,
                    self.w - margin * 2, self.h - margin * 2)

    def intersects(self, other, padding=2):
        return (self.x1 - padding <= other.x2 and
                self.x2 + padding >= other.x1 and
                self.y1 - padding <= other.y2 and
                self.y2 + padding >= other.y1)


class BSPNode:
    """A node in the BSP tree."""
    def __init__(self, region: Rect):
        self.region  = region   # full area of this node
        self.room    = None     # placed room (leaf nodes only)
        self.left    = None
        self.right   = None

    def is_leaf(self):
        return self.left is None and self.right is None

    def split(self, min_size):
        """Try to split this node.  Returns False if too small."""
        # Choose split direction: prefer the longer axis, with some randomness
        split_h = random.random() < 0.5
        if self.region.w > self.region.h * 1.25:
            split_h = False
        elif self.region.h > self.region.w * 1.25:
            split_h = True

        max_size = (self.region.h if split_h else self.region.w) - min_size
        if max_size <= min_size:
            return False   # too small to split

        split = random.randint(min_size, max_size)

        if split_h:
            self.left  = BSPNode(Rect(self.region.x1, self.region.y1,
                                      self.region.w, split))
            self.right = BSPNode(Rect(self.region.x1, self.region.y1 + split,
                                      self.region.w, self.region.h - split))
        else:
            self.left  = BSPNode(Rect(self.region.x1, self.region.y1,
                                      split, self.region.h))
            self.right = BSPNode(Rect(self.region.x1 + split, self.region.y1,
                                      self.region.w - split, self.region.h))
        return True

    def get_room(self):
        """Return a room rect from anywhere in this subtree."""
        if self.is_leaf():
            return self.room
        left_room  = self.left.get_room()  if self.left  else None
        right_room = self.right.get_room() if self.right else None
        if left_room and right_room:
            return random.choice([left_room, right_room])
        return left_room or right_room


def _carve_room(tiles, room: Rect):
    inner = room.inner(1)
    tiles[inner.y1:inner.y2, inner.x1:inner.x2] = TILE_FLOOR


def _carve_h_corridor(tiles, x1, x2, y):
    for x in range(min(x1, x2), max(x1, x2) + 1):
        if 0 <= x < MAP_WIDTH and 0 <= y < MAP_HEIGHT:
            tiles[y, x] = TILE_FLOOR


def _carve_v_corridor(tiles, y1, y2, x):
    for y in range(min(y1, y2), max(y1, y2) + 1):
        if 0 <= x < MAP_WIDTH and 0 <= y < MAP_HEIGHT:
            tiles[y, x] = TILE_FLOOR


def _connect_rooms(tiles, room_a: Rect, room_b: Rect):
    """L-shaped corridor between two room centres."""
    ax, ay = room_a.centre
    bx, by = room_b.centre
    if random.random() < 0.5:
        _carve_h_corridor(tiles, ax, bx, ay)
        _carve_v_corridor(tiles, ay, by, bx)
    else:
        _carve_v_corridor(tiles, ay, by, ax)
        _carve_h_corridor(tiles, ax, bx, by)


def _place_rooms(node: BSPNode, tiles, rooms: list):
    """Recursively place rooms and carve corridors."""
    if node.is_leaf():
        # Place a room inside this leaf region — guard against tiny regions
        min_s = BSP_MIN_ROOM_SIZE
        max_s = BSP_MAX_ROOM_SIZE
        max_rw = node.region.w - 2
        max_rh = node.region.h - 2
        if max_rw < min_s or max_rh < min_s:
            return   # region too small, skip
        rw = random.randint(min_s, min(max_s, max_rw))
        rh = random.randint(min_s, min(max_s, max_rh))
        rx = node.region.x1 + random.randint(1, max(1, node.region.w - rw - 1))
        ry = node.region.y1 + random.randint(1, max(1, node.region.h - rh - 1))
        room = Rect(rx, ry, rw, rh)
        node.room = room
        _carve_room(tiles, room)
        rooms.append(room)
    else:
        if node.left:  _place_rooms(node.left,  tiles, rooms)
        if node.right: _place_rooms(node.right, tiles, rooms)
        # Connect the two subtrees
        room_a = node.left.get_room()  if node.left  else None
        room_b = node.right.get_room() if node.right else None
        if room_a and room_b:
            _connect_rooms(tiles, room_a, room_b)


def generate_dungeon(floor_number=1):
    """
    Build a full dungeon for the given floor.

    Returns:
        tiles       : np.ndarray (MAP_HEIGHT x MAP_WIDTH) of TILE_* constants
        rooms       : list of Rect
        player_start: (x, y) tile coordinate
        stairs_pos  : (x, y) tile coordinate
    """
    # Start with all walls
    tiles = np.full((MAP_HEIGHT, MAP_WIDTH), TILE_WALL, dtype=np.int8)

    # ── BSP split ──────────────────────────────────────────────────────────────
    root = BSPNode(Rect(1, 1, MAP_WIDTH - 2, MAP_HEIGHT - 2))
    nodes = [root]
    for _ in range(BSP_ITERATIONS + floor_number // 2):   # deeper = more rooms
        leaves = [n for n in nodes if n.is_leaf()]
        for leaf in leaves:
            if leaf.split(BSP_MIN_ROOM_SIZE):
                nodes.append(leaf.left)
                nodes.append(leaf.right)

    rooms = []
    _place_rooms(root, tiles, rooms)
    random.shuffle(rooms)

    # ── Stairs ────────────────────────────────────────────────────────────────
    # Player starts in first room, stairs in last room
    player_start = rooms[0].centre
    stairs_pos   = rooms[-1].centre
    tiles[stairs_pos[1], stairs_pos[0]] = TILE_STAIRS_DOWN

    return tiles, rooms, player_start, stairs_pos
