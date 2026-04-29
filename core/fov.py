"""
Field-of-view using recursive shadowcasting (Björn Pettersen's algorithm).
Fast, accurate, and produces natural-looking sight lines.

Usage:
    fov = compute_fov(tiles, origin_x, origin_y, radius)
    # fov is a set of (x, y) tuples that are currently visible
"""

import numpy as np
from core.constants import MAP_WIDTH, MAP_HEIGHT, TILE_WALL


# The 8 octants for shadowcasting
_OCTANTS = [
    (1,  0,  0,  1),
    (0,  1,  1,  0),
    (0, -1,  1,  0),
    (-1, 0,  0,  1),
    (-1, 0,  0, -1),
    (0, -1, -1,  0),
    (0,  1, -1,  0),
    (1,  0,  0, -1),
]


def _is_blocking(tiles, x, y):
    if x < 0 or x >= MAP_WIDTH or y < 0 or y >= MAP_HEIGHT:
        return True
    return tiles[y, x] == TILE_WALL


def _cast_light(tiles, visible, cx, cy, row, start, end, radius,
                xx, xy, yx, yy):
    """Recursive shadowcasting for one octant."""
    if start < end:
        return
    radius_sq = radius * radius
    new_start = 0.0

    for j in range(row, radius + 1):
        dx, dy = -j - 1, -j
        blocked = False

        while dx <= 0:
            dx += 1
            # Map dx/dy to real coordinates via the octant transform
            mx = cx + dx * xx + dy * xy
            my = cy + dx * yx + dy * yy

            l_slope = (dx - 0.5) / (dy + 0.5)
            r_slope = (dx + 0.5) / (dy - 0.5)

            if start < r_slope:
                continue
            if end > l_slope:
                break

            if dx * dx + dy * dy <= radius_sq:
                visible.add((mx, my))

            if blocked:
                if _is_blocking(tiles, mx, my):
                    new_start = r_slope
                else:
                    blocked = False
                    start = new_start
            else:
                if _is_blocking(tiles, mx, my) and j < radius:
                    blocked = True
                    _cast_light(tiles, visible, cx, cy, j + 1,
                                start, l_slope, radius, xx, xy, yx, yy)
                    new_start = r_slope

        if blocked:
            break


def compute_fov(tiles, ox, oy, radius):
    """
    Compute visible tiles from origin (ox, oy) with given radius.
    Returns a set of (x, y) tuples.
    """
    visible = {(ox, oy)}
    for xx, xy, yx, yy in _OCTANTS:
        _cast_light(tiles, visible, ox, oy, 1, 1.0, 0.0,
                    radius, xx, xy, yx, yy)
    return visible
