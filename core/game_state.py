"""
GameState: the single source of truth for the entire game.
Handles floor transitions, turn processing, and FOV updates.
"""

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
        self.floor       = 1
        self.game_over   = False
        self.victory     = False

        self._load_floor(1)

    # ── Floor loading ─────────────────────────────────────────────────────────

    def _load_floor(self, floor_number):
        self.floor                = floor_number
        self.player.floor         = floor_number
        tiles, rooms, start, stairs = generate_dungeon(floor_number)
        self.tiles      = tiles
        self.rooms      = rooms
        self.stairs_pos = stairs
        self.player.x, self.player.y = start

        self.enemies, self.items = spawn_entities(rooms, floor_number)
        self.explored_tiles = set()
        self._update_fov()

        if floor_number == 1:
            self.message_log.add(
                "Welcome to the dungeon. Find the stairs (>) to descend.",
                COL_MSG_YELLOW)
        else:
            self.message_log.add(
                f"You descend to floor {floor_number}. It grows darker...",
                COL_MSG_GRAY)

    # ── FOV ───────────────────────────────────────────────────────────────────

    def _update_fov(self):
        self.visible_tiles = compute_fov(
            self.tiles, self.player.x, self.player.y, FOV_RADIUS)
        self.explored_tiles |= self.visible_tiles

    # ── Camera ────────────────────────────────────────────────────────────────

    @property
    def camera(self):
        """Top-left tile coordinate of the viewport."""
        cx = self.player.x - VIEWPORT_W // 2
        cy = self.player.y - VIEWPORT_H // 2
        cx = max(0, min(cx, MAP_WIDTH  - VIEWPORT_W))
        cy = max(0, min(cy, MAP_HEIGHT - VIEWPORT_H))
        return cx, cy

    # ── Turn processing ───────────────────────────────────────────────────────

    def handle_player_move(self, dx, dy):
        """Try to move player; if blocked by enemy, attack it."""
        if self.game_over or self.victory:
            return

        nx, ny = self.player.x + dx, self.player.y + dy

        # Check for enemy at target tile
        target = next((e for e in self.enemies
                       if e.x == nx and e.y == ny and e.fighter.is_alive), None)

        if target:
            dmg = self.player.attack_target(target, self.message_log)
            if dmg > 0:
                self.message_log.add(
                    f"You hit the {target.name} for {dmg} damage!",
                    COL_MSG_WHITE)
            else:
                self.message_log.add(
                    f"You attack the {target.name} but miss!",
                    COL_MSG_GRAY)

            if not target.fighter.is_alive:
                self.message_log.add(
                    f"The {target.name} dies! (+{target.fighter.xp_reward} XP)",
                    COL_MSG_GREEN)
                self.player.gain_xp(target.fighter.xp_reward, self.message_log)
                self.player.kills += 1
        else:
            moved = self.player.move(dx, dy, self.tiles, self.enemies)
            if not moved:
                return   # blocked by wall — no turn consumed

        # Check for stairs
        if (self.player.x, self.player.y) == self.stairs_pos:
            if self.floor >= MAX_FLOOR:
                self.victory = True
                self.message_log.add("You escaped the dungeon! You win!",
                                     COL_MSG_YELLOW)
                return
            else:
                self._load_floor(self.floor + 1)
                return

        # Auto-pick up items
        picked = [item for item in self.items
                  if item.x == self.player.x and item.y == self.player.y]
        for item in picked:
            if len(self.player.inventory) < 5:
                self.player.inventory.append(item)
                self.items.remove(item)
                self.message_log.add(f"You pick up the {item.name}.",
                                     COL_MSG_YELLOW)
            else:
                self.message_log.add("Your inventory is full!", COL_MSG_GRAY)
                break

        self._update_fov()
        self._enemy_turns()

    def use_item(self, index):
        """Use inventory item at given index (0-based)."""
        if self.game_over or self.victory:
            return
        if index >= len(self.player.inventory):
            return
        item = self.player.inventory[index]
        consumed = item.use(self.player, self.message_log)
        if consumed:
            self.player.inventory.pop(index)
        self._enemy_turns()

    def _enemy_turns(self):
        all_entities = self.enemies + [self.player]
        for enemy in list(self.enemies):
            if enemy.fighter.is_alive:
                enemy.take_turn(self.player, self.tiles, all_entities,
                                self.visible_tiles, self.message_log)

        if not self.player.fighter.is_alive:
            self.game_over = True
            self.message_log.add("You have died...", COL_MSG_RED)

    def restart(self):
        self.__init__()
