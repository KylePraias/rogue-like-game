"""
Entity system — real-time pixel-space movement, mouse-aim, orb projectiles.

Positions are floats in pixel space.
Tile collision uses the underlying tile grid.
"""

import math
import random
from core.constants import *


# ─── Helpers ─────────────────────────────────────────────────────────────────

def _tile_at(tiles, px, py):
    tx = int(px) // TILE_SIZE
    ty = int(py) // TILE_SIZE
    if 0 <= tx < MAP_WIDTH and 0 <= ty < MAP_HEIGHT:
        return tiles[ty, tx]
    return TILE_WALL


def _is_wall(tiles, px, py):
    return _tile_at(tiles, px, py) == TILE_WALL


def _move_with_collision(tiles, px, py, vx, vy, radius, dt):
    """Slide movement with wall collision. Returns new (px, py)."""
    nx = px + vx * dt
    ny = py + vy * dt

    # Try full move
    if not _is_wall(tiles, nx, ny):
        return nx, ny

    # Try horizontal only
    if not _is_wall(tiles, nx, py):
        return nx, py

    # Try vertical only
    if not _is_wall(tiles, px, ny):
        return px, ny

    return px, py


# ─── Orb projectile ──────────────────────────────────────────────────────────

class Orb:
    def __init__(self, x, y, angle, damage, owner_is_player,
                 colour, speed=ORB_SPEED):
        self.x       = x
        self.y       = y
        self.vx      = math.cos(angle) * speed
        self.vy      = math.sin(angle) * speed
        self.damage  = damage
        self.owner_is_player = owner_is_player
        self.colour  = colour
        self.alive   = True
        self.lifetime = ORB_LIFETIME
        # Trail for visual effect
        self.trail   = []

    def update(self, tiles, dt):
        if not self.alive:
            return
        self.lifetime -= dt
        if self.lifetime <= 0:
            self.alive = False
            return

        self.trail.append((self.x, self.y))
        if len(self.trail) > 8:
            self.trail.pop(0)

        nx = self.x + self.vx * dt
        ny = self.y + self.vy * dt

        if _is_wall(tiles, nx, ny):
            self.alive = False
            return

        self.x, self.y = nx, ny


# ─── Fighter mixin ────────────────────────────────────────────────────────────

class Fighter:
    def __init__(self, hp, attack, defense, xp_reward=0):
        self.max_hp    = hp
        self.hp        = float(hp)
        self.attack    = attack
        self.defense   = defense
        self.xp_reward = xp_reward

    @property
    def is_alive(self):
        return self.hp > 0

    def take_damage(self, amount):
        actual = max(0, amount - self.defense)
        self.hp = max(0, self.hp - actual)
        return actual

    def heal(self, amount):
        healed = min(amount, self.max_hp - self.hp)
        self.hp += healed
        return healed


# ─── Items ────────────────────────────────────────────────────────────────────

class Item:
    def __init__(self, x, y, char, colour, name):
        self.x      = float(x * TILE_SIZE + TILE_SIZE // 2)
        self.y      = float(y * TILE_SIZE + TILE_SIZE // 2)
        self.char   = char
        self.colour = colour
        self.name   = name

    def use(self, user, game_log):
        raise NotImplementedError


class HealthPotion(Item):
    def __init__(self, x, y, heal_amount=25):
        super().__init__(x, y, '!', COL_POTION, 'Health Potion')
        self.heal_amount = heal_amount

    def use(self, user, game_log):
        healed = user.fighter.heal(self.heal_amount)
        if healed > 0:
            game_log.add(f"You drink the potion and recover {int(healed)} HP.",
                         COL_MSG_GREEN)
        else:
            game_log.add("You drink the potion but are already at full HP.",
                         COL_MSG_GRAY)
        return True


class Weapon(Item):
    def __init__(self, x, y, name, attack_bonus, char='/', colour=COL_SWORD):
        super().__init__(x, y, char, colour, name)
        self.attack_bonus = attack_bonus

    def use(self, user, game_log):
        game_log.add(f"You equip the {self.name} (+{self.attack_bonus} ATK).",
                     COL_MSG_YELLOW)
        user.fighter.attack += self.attack_bonus
        return True


class Armour(Item):
    def __init__(self, x, y, name, defense_bonus, char=']', colour=COL_SHIELD):
        super().__init__(x, y, char, colour, name)
        self.defense_bonus = defense_bonus

    def use(self, user, game_log):
        game_log.add(f"You equip the {self.name} (+{self.defense_bonus} DEF).",
                     COL_MSG_YELLOW)
        user.fighter.defense += self.defense_bonus
        return True


# ─── Player ───────────────────────────────────────────────────────────────────

class Player:
    RADIUS = PLAYER_RADIUS

    def __init__(self, tile_x, tile_y):
        # Pixel-space position (centre of sprite)
        self.x = float(tile_x * TILE_SIZE + TILE_SIZE // 2)
        self.y = float(tile_y * TILE_SIZE + TILE_SIZE // 2)
        self.angle   = 0.0          # radians, facing direction (mouse aim)
        self.fighter = Fighter(PLAYER_MAX_HP, PLAYER_ATTACK, PLAYER_DEFENSE)
        self.inventory  = []
        self.xp         = 0
        self.level      = 1
        self.xp_to_level = 50
        self.floor      = 1
        self.kills      = 0
        self._fire_cooldown = 0.0
        # Invincibility frames after being hit
        self._iframes   = 0.0

    @property
    def tile_x(self):
        return int(self.x) // TILE_SIZE

    @property
    def tile_y(self):
        return int(self.y) // TILE_SIZE

    def update(self, keys, mouse_world_pos, tiles, dt):
        """Update movement and aim. Returns list of new Orb objects."""
        # ── Aim ──────────────────────────────────────────────────────────────
        dx = mouse_world_pos[0] - self.x
        dy = mouse_world_pos[1] - self.y
        self.angle = math.atan2(dy, dx)

        # ── Movement ─────────────────────────────────────────────────────────
        import pygame
        vx, vy = 0.0, 0.0
        if keys[pygame.K_w] or keys[pygame.K_UP]:    vy -= 1
        if keys[pygame.K_s] or keys[pygame.K_DOWN]:  vy += 1
        if keys[pygame.K_a] or keys[pygame.K_LEFT]:  vx -= 1
        if keys[pygame.K_d] or keys[pygame.K_RIGHT]: vx += 1

        length = math.hypot(vx, vy)
        if length > 0:
            vx /= length
            vy /= length
            self.x, self.y = _move_with_collision(
                tiles, self.x, self.y,
                vx * PLAYER_SPEED, vy * PLAYER_SPEED,
                self.RADIUS, dt)

        # ── Cooldowns ────────────────────────────────────────────────────────
        self._fire_cooldown = max(0.0, self._fire_cooldown - dt)
        self._iframes       = max(0.0, self._iframes - dt)

        return []   # firing handled in game_state on mouse click

    def try_fire(self):
        """Returns an Orb if fire cooldown allows, else None."""
        if self._fire_cooldown <= 0:
            self._fire_cooldown = PLAYER_FIRE_RATE
            ox = self.x + math.cos(self.angle) * (self.RADIUS + ORB_RADIUS + 2)
            oy = self.y + math.sin(self.angle) * (self.RADIUS + ORB_RADIUS + 2)
            return Orb(ox, oy, self.angle, self.fighter.attack,
                       owner_is_player=True, colour=COL_ORB_PLAYER)
        return None

    def take_hit(self, damage):
        if self._iframes > 0:
            return 0
        actual = self.fighter.take_damage(damage)
        self._iframes = 0.4
        return actual

    def gain_xp(self, amount, game_log):
        self.xp += amount
        while self.xp >= self.xp_to_level:
            self.xp -= self.xp_to_level
            self.level += 1
            self.xp_to_level = int(self.xp_to_level * 1.5)
            self.fighter.max_hp += 10
            self.fighter.hp = min(self.fighter.hp + 10, self.fighter.max_hp)
            self.fighter.attack += 2
            game_log.add(f"Level up! You are now level {self.level}!",
                         COL_MSG_YELLOW)


# ─── Enemy base ───────────────────────────────────────────────────────────────

class Enemy:
    RADIUS = ENEMY_RADIUS

    # AI states
    IDLE    = 'idle'
    PATROL  = 'patrol'
    CHASE   = 'chase'
    STRAFE  = 'strafe'

    def __init__(self, tile_x, tile_y, char, colour, name,
                 hp, attack, defense, xp_reward,
                 speed_mult=1.0, sight_px=None, fire_rate=None):
        self.x     = float(tile_x * TILE_SIZE + TILE_SIZE // 2)
        self.y     = float(tile_y * TILE_SIZE + TILE_SIZE // 2)
        self.angle = 0.0
        self.char  = char
        self.colour = colour
        self.name  = name
        self.fighter = Fighter(hp, attack, defense, xp_reward)
        self.speed   = ENEMY_SPEED_BASE * speed_mult
        self.sight_px = sight_px or ENEMY_SIGHT_PX
        self.fire_rate = fire_rate or ENEMY_FIRE_RATE

        self._state          = self.IDLE
        self._fire_cooldown  = random.uniform(0, self.fire_rate)
        self._state_timer    = 0.0
        self._patrol_target  = None
        self._stray_angle    = 0.0

    @property
    def tile_x(self): return int(self.x) // TILE_SIZE
    @property
    def tile_y(self): return int(self.y) // TILE_SIZE

    def _dist_to_player(self, player):
        return math.hypot(self.x - player.x, self.y - player.y)

    def _has_los(self, player, tiles, steps=20):
        """Simple line-of-sight check by stepping along the ray."""
        dx = player.x - self.x
        dy = player.y - self.y
        dist = math.hypot(dx, dy)
        if dist == 0:
            return True
        sx, sy = dx / dist, dy / dist
        step = dist / steps
        for i in range(1, steps):
            cx = self.x + sx * step * i
            cy = self.y + sy * step * i
            if _is_wall(tiles, cx, cy):
                return False
        return True

    def update(self, player, tiles, dt):
        """Update AI and movement. Returns list of new Orb objects if firing."""
        if not self.fighter.is_alive:
            return []

        dist  = self._dist_to_player(player)
        has_los = dist < self.sight_px and self._has_los(player, tiles)

        # ── State transitions ─────────────────────────────────────────────────
        self._state_timer -= dt
        if has_los:
            # Switch between chasing and strafing
            if self._state != self.CHASE and self._state != self.STRAFE:
                self._state = self.CHASE
                self._state_timer = random.uniform(1.5, 3.0)
            if self._state_timer <= 0:
                if self._state == self.CHASE:
                    self._state = self.STRAFE
                    self._stray_angle = random.choice([-1, 1])
                    self._state_timer = random.uniform(0.8, 1.6)
                else:
                    self._state = self.CHASE
                    self._state_timer = random.uniform(1.5, 3.0)
        else:
            if self._state in (self.CHASE, self.STRAFE):
                self._state = self.PATROL
                self._state_timer = random.uniform(2.0, 4.0)
            elif self._state == self.IDLE and self._state_timer <= 0:
                self._state = self.PATROL
                self._state_timer = random.uniform(2.0, 4.0)
                self._patrol_target = None

        # ── Movement ─────────────────────────────────────────────────────────
        vx, vy = 0.0, 0.0

        if self._state == self.CHASE:
            dx = player.x - self.x
            dy = player.y - self.y
            d  = math.hypot(dx, dy)
            if d > 60:   # don't crowd player
                vx, vy = dx / d, dy / d
            self.angle = math.atan2(dy, dx)

        elif self._state == self.STRAFE:
            dx = player.x - self.x
            dy = player.y - self.y
            d  = math.hypot(dx, dy)
            self.angle = math.atan2(dy, dx)
            # Perpendicular movement
            perp_x = -dy / d * self._stray_angle
            perp_y =  dx / d * self._stray_angle
            # Maintain distance
            if d > 160:
                vx = dx / d * 0.5 + perp_x * 0.5
                vy = dy / d * 0.5 + perp_y * 0.5
            elif d < 80:
                vx = -dx / d * 0.5 + perp_x * 0.5
                vy = -dy / d * 0.5 + perp_y * 0.5
            else:
                vx, vy = perp_x, perp_y

        elif self._state == self.PATROL:
            if self._patrol_target is None or \
               math.hypot(self.x - self._patrol_target[0],
                          self.y - self._patrol_target[1]) < 8:
                # Pick a new random nearby floor tile
                for _ in range(20):
                    ang = random.uniform(0, math.pi * 2)
                    dist_try = random.uniform(40, 120)
                    tx = self.x + math.cos(ang) * dist_try
                    ty = self.y + math.sin(ang) * dist_try
                    if not _is_wall(tiles, tx, ty):
                        self._patrol_target = (tx, ty)
                        break

            if self._patrol_target:
                dx = self._patrol_target[0] - self.x
                dy = self._patrol_target[1] - self.y
                d  = math.hypot(dx, dy)
                if d > 4:
                    vx, vy = dx / d, dy / d
                    self.angle = math.atan2(dy, dx)

        # Apply movement
        length = math.hypot(vx, vy)
        if length > 0:
            vx /= length
            vy /= length
            self.x, self.y = _move_with_collision(
                tiles, self.x, self.y,
                vx * self.speed, vy * self.speed,
                self.RADIUS, dt)

        # ── Firing ───────────────────────────────────────────────────────────
        self._fire_cooldown -= dt
        new_orbs = []
        if has_los and self._fire_cooldown <= 0:
            self._fire_cooldown = self.fire_rate + random.uniform(-0.2, 0.2)
            # Aim slightly towards player with small inaccuracy
            aim_angle = math.atan2(player.y - self.y, player.x - self.x)
            aim_angle += random.uniform(-0.15, 0.15)
            ox = self.x + math.cos(aim_angle) * (self.RADIUS + ORB_RADIUS + 2)
            oy = self.y + math.sin(aim_angle) * (self.RADIUS + ORB_RADIUS + 2)
            new_orbs.append(Orb(ox, oy, aim_angle, self.fighter.attack,
                                owner_is_player=False, colour=COL_ORB_ENEMY))
        return new_orbs


class Goblin(Enemy):
    def __init__(self, tx, ty):
        super().__init__(tx, ty, 'g', COL_GOBLIN, 'Goblin',
                         hp=30, attack=8, defense=0, xp_reward=10,
                         speed_mult=1.2, sight_px=250, fire_rate=2.0)


class Orc(Enemy):
    def __init__(self, tx, ty):
        super().__init__(tx, ty, 'o', COL_ORC, 'Orc',
                         hp=60, attack=14, defense=2, xp_reward=20,
                         speed_mult=0.9, sight_px=280, fire_rate=1.6)


class Troll(Enemy):
    def __init__(self, tx, ty):
        super().__init__(tx, ty, 'T', COL_TROLL, 'Troll',
                         hp=120, attack=22, defense=4, xp_reward=40,
                         speed_mult=0.6, sight_px=220, fire_rate=2.5)


class Skeleton(Enemy):
    def __init__(self, tx, ty):
        super().__init__(tx, ty, 's', COL_SKELETON, 'Skeleton',
                         hp=40, attack=12, defense=1, xp_reward=15,
                         speed_mult=1.0, sight_px=350, fire_rate=1.4)


# ─── Spawning ─────────────────────────────────────────────────────────────────

def spawn_entities(rooms, floor_number):
    enemies = []
    items   = []

    max_enemies_per_room = min(2 + floor_number // 2, 5)

    if floor_number == 1:
        enemy_pool = [Goblin, Goblin, Goblin, Skeleton]
    elif floor_number <= 3:
        enemy_pool = [Goblin, Goblin, Orc, Orc, Skeleton, Skeleton]
    elif floor_number <= 6:
        enemy_pool = [Goblin, Orc, Orc, Skeleton, Skeleton, Troll]
    else:
        enemy_pool = [Orc, Skeleton, Troll, Troll]

    for room in rooms[1:]:
        n_enemies = random.randint(0, max_enemies_per_room)
        for _ in range(n_enemies):
            tx = random.randint(room.x1 + 1, room.x2 - 2)
            ty = random.randint(room.y1 + 1, room.y2 - 2)
            if not any(int(e.x)//TILE_SIZE == tx and
                       int(e.y)//TILE_SIZE == ty for e in enemies):
                cls = random.choice(enemy_pool)
                enemies.append(cls(tx, ty))

        n_items = random.randint(0, 2)
        for _ in range(n_items):
            tx = random.randint(room.x1 + 1, room.x2 - 2)
            ty = random.randint(room.y1 + 1, room.y2 - 2)
            roll = random.random()
            if roll < 0.6:
                items.append(HealthPotion(tx, ty))
            elif roll < 0.8:
                bonus = random.randint(1, 2 + floor_number)
                items.append(Weapon(tx, ty, f'+{bonus} Staff', bonus))
            else:
                bonus = random.randint(1, 1 + floor_number)
                items.append(Armour(tx, ty, f'+{bonus} Robe', bonus))

    return enemies, items