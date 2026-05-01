"""
GameState — real-time update loop.
Player moves freely in pixel space; FOV computed from tile position.
"""

import math
import random
from core.constants import *
from core.dungeon     import generate_dungeon
from core.fov         import compute_fov
from entities.entities import Player, spawn_entities
from ui.message_log    import MessageLog


class GameState:
    def __init__(self):
        self.message_log = MessageLog()
        self.player      = Player(0, 0)
        self.orbs        = []       # all active projectiles
        self.game_over   = False
        self.victory     = False
        self._load_floor(1)

    # ── Floor loading ─────────────────────────────────────────────────────────

    def _load_floor(self, floor_number):
        self.floor        = floor_number
        self.player.floor = floor_number
        tiles, rooms, start, stairs = generate_dungeon(floor_number)
        self.tiles      = tiles
        self.rooms      = rooms
        self.stairs_pos = stairs          # tile coords
        self.stairs_px  = (stairs[0] * TILE_SIZE + TILE_SIZE // 2,
                           stairs[1] * TILE_SIZE + TILE_SIZE // 2)

        self.player.x = float(start[0] * TILE_SIZE + TILE_SIZE // 2)
        self.player.y = float(start[1] * TILE_SIZE + TILE_SIZE // 2)

        self.enemies, self.items = spawn_entities(rooms, floor_number)
        self.orbs        = []
        self.explored_tiles = set()
        self._update_fov()

        if floor_number == 1:
            self.message_log.add(
                "WASD to move, mouse to aim, click to fire. Find > to descend.",
                COL_MSG_YELLOW)
        else:
            self.message_log.add(
                f"Floor {floor_number}. The darkness deepens...",
                COL_MSG_GRAY)

    # ── FOV ───────────────────────────────────────────────────────────────────

    def _update_fov(self):
        self.visible_tiles = compute_fov(
            self.tiles, self.player.tile_x, self.player.tile_y, FOV_RADIUS)
        self.explored_tiles |= self.visible_tiles

    # ── Camera (pixel offset of viewport top-left) ────────────────────────────

    @property
    def camera(self):
        """Returns (cam_tile_x, cam_tile_y) — top-left visible tile."""
        cx = self.player.tile_x - VIEWPORT_W // 2
        cy = self.player.tile_y - VIEWPORT_H // 2
        cx = max(0, min(cx, MAP_WIDTH  - VIEWPORT_W))
        cy = max(0, min(cy, MAP_HEIGHT - VIEWPORT_H))
        return cx, cy

    @property
    def camera_px(self):
        cx, cy = self.camera
        return cx * TILE_SIZE, cy * TILE_SIZE

    # ── Main update ───────────────────────────────────────────────────────────

    def update(self, keys, mouse_screen_pos, mouse_fired, dt):
        if self.game_over or self.victory:
            return

        # Convert mouse screen pos to world pos
        cam_px = self.camera_px
        mouse_world = (mouse_screen_pos[0] + cam_px[0],
                       mouse_screen_pos[1] + cam_px[1])

        # ── Player update ─────────────────────────────────────────────────────
        self.player.update(keys, mouse_world, self.tiles, dt)

        if mouse_fired:
            orb = self.player.try_fire()
            if orb:
                self.orbs.append(orb)

        # ── Enemy updates ─────────────────────────────────────────────────────
        for enemy in self.enemies:
            if enemy.fighter.is_alive:
                new_orbs = enemy.update(self.player, self.tiles, dt)
                self.orbs.extend(new_orbs)

        # ── Orb updates ───────────────────────────────────────────────────────
        for orb in self.orbs:
            orb.update(self.tiles, dt)

        # ── Orb-entity collision ──────────────────────────────────────────────
        hit_radius_sq = (ORB_RADIUS + PLAYER_RADIUS) ** 2

        for orb in self.orbs:
            if not orb.alive:
                continue

            if orb.owner_is_player:
                # Check against enemies
                for enemy in self.enemies:
                    if not enemy.fighter.is_alive:
                        continue
                    r_sq = (ORB_RADIUS + enemy.RADIUS) ** 2
                    if (orb.x - enemy.x)**2 + (orb.y - enemy.y)**2 < r_sq:
                        orb.alive = False
                        actual = enemy.fighter.take_damage(orb.damage)
                        if actual > 0:
                            self.message_log.add(
                                f"Hit {enemy.name} for {actual}!",
                                COL_MSG_WHITE)
                        if not enemy.fighter.is_alive:
                            self.message_log.add(
                                f"{enemy.name} slain! +{enemy.fighter.xp_reward} XP",
                                COL_MSG_GREEN)
                            self.player.gain_xp(enemy.fighter.xp_reward,
                                                self.message_log)
                            self.player.kills += 1
                        break
            else:
                # Check against player
                if (orb.x - self.player.x)**2 + (orb.y - self.player.y)**2 \
                        < hit_radius_sq:
                    orb.alive = False
                    actual = self.player.take_hit(orb.damage)
                    if actual > 0:
                        self.message_log.add(
                            f"You were hit for {actual} damage!",
                            COL_MSG_RED)
                    if not self.player.fighter.is_alive:
                        self.game_over = True
                        self.message_log.add("You have died...", COL_MSG_RED)

        # ── Cull dead orbs ────────────────────────────────────────────────────
        self.orbs = [o for o in self.orbs if o.alive]

        # ── Item pickup ───────────────────────────────────────────────────────
        pick_r_sq = (PLAYER_RADIUS + 14) ** 2
        for item in list(self.items):
            if (item.x - self.player.x)**2 + (item.y - self.player.y)**2 \
                    < pick_r_sq:
                if len(self.player.inventory) < 5:
                    self.player.inventory.append(item)
                    self.items.remove(item)
                    self.message_log.add(f"Picked up {item.name}.",
                                         COL_MSG_YELLOW)

        # ── Stairs ────────────────────────────────────────────────────────────
        stair_r_sq = (TILE_SIZE // 2) ** 2
        sx, sy = self.stairs_px
        if (self.player.x - sx)**2 + (self.player.y - sy)**2 < stair_r_sq:
            if self.floor >= MAX_FLOOR:
                self.victory = True
                self.message_log.add("You escaped! You win!", COL_MSG_YELLOW)
            else:
                self._load_floor(self.floor + 1)
            return

        # ── FOV update ────────────────────────────────────────────────────────
        self._update_fov()

    # ── Item use ──────────────────────────────────────────────────────────────

    def use_item(self, index):
        if self.game_over or self.victory:
            return
        if index >= len(self.player.inventory):
            return
        item = self.player.inventory[index]
        consumed = item.use(self.player, self.message_log)
        if consumed:
            self.player.inventory.pop(index)

    def restart(self):
        self.__init__()