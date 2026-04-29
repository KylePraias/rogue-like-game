"""
A* pathfinding on the dungeon tile grid.
Used by enemies to chase (or flee from) the player.
"""

import heapq
from core.constants import MAP_WIDTH, MAP_HEIGHT, TILE_WALL


def heuristic(a, b):
    # Chebyshev distance (allows diagonal movement)
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]))


def astar(tiles, start, goal, passable_callback=None):
    """
    Find shortest path from start to goal on tiles grid.

    passable_callback(x, y) -> bool  (optional, defaults to non-wall check)
    Returns list of (x,y) tuples from start to goal (inclusive),
    or empty list if no path found.
    """
    if start == goal:
        return [start]

    def is_passable(x, y):
        if x < 0 or x >= MAP_WIDTH or y < 0 or y >= MAP_HEIGHT:
            return False
        if passable_callback:
            return passable_callback(x, y)
        return tiles[y, x] != TILE_WALL

    open_heap = []
    heapq.heappush(open_heap, (0, start))

    came_from = {start: None}
    g_score   = {start: 0}

    # 8-directional neighbours
    neighbours = [(-1,-1),( 0,-1),( 1,-1),
                  (-1, 0),         ( 1, 0),
                  (-1, 1),( 0, 1), ( 1, 1)]

    while open_heap:
        _, current = heapq.heappop(open_heap)

        if current == goal:
            # Reconstruct path
            path = []
            while current is not None:
                path.append(current)
                current = came_from[current]
            path.reverse()
            return path

        cx, cy = current
        for dx, dy in neighbours:
            nx, ny = cx + dx, cy + dy
            if not is_passable(nx, ny):
                continue

            # Diagonal movement costs slightly more
            move_cost = 1.414 if dx != 0 and dy != 0 else 1.0
            tentative_g = g_score[current] + move_cost

            neighbour = (nx, ny)
            if tentative_g < g_score.get(neighbour, float('inf')):
                came_from[neighbour] = current
                g_score[neighbour]   = tentative_g
                f = tentative_g + heuristic(neighbour, goal)
                heapq.heappush(open_heap, (f, neighbour))

    return []   # No path found
