"""
Entity system.

Entity          — base class (position, symbol, colour)
  Fighter       — mixin for anything that can fight
  Actor         — entity that takes turns (player, enemies)
    Player
    Enemy (Goblin, Orc, Troll, Skeleton)
  Item
    HealthPotion
    Weapon
    Armour
"""

import random
from core.constants import *


# ─── Fighter mixin ────────────────────────────────────────────────────────────

class Fighter:
    def __init__(self, hp, attack, defense, xp_reward=0):
        self.max_hp    = hp
        self.hp        = hp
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


# ─── Base Entity ──────────────────────────────────────────────────────────────

class Entity:
    def __init__(self, x, y, char, colour, name, blocks=False):
        self.x      = x
        self.y      = y
        self.char   = char
        self.colour = colour
        self.name   = name
        self.blocks = blocks   # does this entity block movement?

    @property
    def pos(self):
        return (self.x, self.y)


# ─── Items ────────────────────────────────────────────────────────────────────

class Item(Entity):
    def __init__(self, x, y, char, colour, name):
        super().__init__(x, y, char, colour, name, blocks=False)

    def use(self, user, game_log):
        raise NotImplementedError


class HealthPotion(Item):
    def __init__(self, x, y, heal_amount=10):
        super().__init__(x, y, '!', COL_POTION, 'Health Potion')
        self.heal_amount = heal_amount

    def use(self, user, game_log):
        healed = user.fighter.heal(self.heal_amount)
        if healed > 0:
            game_log.add(f"You drink the potion and recover {healed} HP.",
                         COL_MSG_GREEN)
        else:
            game_log.add("You drink the potion but are already at full HP.",
                         COL_MSG_GRAY)
        return True   # consumed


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


# ─── Actor (anything that takes turns) ───────────────────────────────────────

class Actor(Entity):
    def __init__(self, x, y, char, colour, name, hp, attack, defense,
                 xp_reward=0):
        super().__init__(x, y, char, colour, name, blocks=True)
        self.fighter   = Fighter(hp, attack, defense, xp_reward)
        self.inventory = []

    def move(self, dx, dy, tiles, entities):
        nx, ny = self.x + dx, self.y + dy
        # Check bounds and wall collision
        if nx < 0 or nx >= MAP_WIDTH or ny < 0 or ny >= MAP_HEIGHT:
            return False
        from core.constants import TILE_WALL
        if tiles[ny, nx] == TILE_WALL:
            return False
        # Check blocking entities (dead enemies no longer block)
        for e in entities:
            if e is not self and e.blocks and e.x == nx and e.y == ny:
                # If it's a fighter that's dead, it doesn't block
                if hasattr(e, 'fighter') and not e.fighter.is_alive:
                    continue
                return False
        self.x, self.y = nx, ny
        return True

    def attack_target(self, target, game_log):
        dmg = max(1, self.fighter.attack + random.randint(-2, 2))
        actual = target.fighter.take_damage(dmg)
        return actual


# ─── Player ───────────────────────────────────────────────────────────────────

class Player(Actor):
    def __init__(self, x, y):
        super().__init__(x, y, '@', COL_PLAYER, 'Player',
                         hp=PLAYER_MAX_HP,
                         attack=PLAYER_ATTACK,
                         defense=PLAYER_DEFENSE)
        self.xp          = 0
        self.level       = 1
        self.xp_to_level = 50
        self.floor       = 1
        self.kills       = 0

    def gain_xp(self, amount, game_log):
        self.xp += amount
        if self.xp >= self.xp_to_level:
            self.xp -= self.xp_to_level
            self.level += 1
            self.xp_to_level = int(self.xp_to_level * 1.5)
            self.fighter.max_hp += 5
            self.fighter.hp = min(self.fighter.hp + 5, self.fighter.max_hp)
            self.fighter.attack  += 1
            game_log.add(f"Level up! You are now level {self.level}!",
                         COL_MSG_YELLOW)


# ─── Enemies ──────────────────────────────────────────────────────────────────

class Enemy(Actor):
    """Base enemy with A* chase AI."""

    # AI states
    STATE_IDLE    = 'idle'
    STATE_CHASING = 'chasing'

    def __init__(self, x, y, char, colour, name, hp, attack, defense,
                 xp_reward, sight_range=8):
        super().__init__(x, y, char, colour, name, hp, attack, defense,
                         xp_reward)
        self.state       = self.STATE_IDLE
        self.sight_range = sight_range
        self._path       = []

    def take_turn(self, player, tiles, entities, visible_tiles, game_log):
        if not self.fighter.is_alive:
            return

        # Wake up if player is visible
        if (self.x, self.y) in visible_tiles:
            self.state = self.STATE_CHASING

        if self.state == self.STATE_IDLE:
            # Wander randomly
            if random.random() < 0.3:
                dx, dy = random.choice([(-1,0),(1,0),(0,-1),(0,1)])
                self.move(dx, dy, tiles, entities)
            return

        # Chasing: try to attack if adjacent, otherwise pathfind
        dist = max(abs(self.x - player.x), abs(self.y - player.y))
        if dist <= 1:
            dmg = self.attack_target(player, game_log)
            if dmg > 0:
                game_log.add(
                    f"The {self.name} hits you for {dmg} damage!",
                    COL_MSG_RED)
            else:
                game_log.add(
                    f"The {self.name} attacks but misses!",
                    COL_MSG_GRAY)
        else:
            # Recompute path every few turns or when path is empty
            if not self._path or random.random() < 0.2:
                from core.pathfinding import astar
                occupied = {(e.x, e.y) for e in entities
                            if e is not self and e.blocks
                            and not (hasattr(e, 'fighter') and not e.fighter.is_alive)}

                def passable(x, y):
                    from core.constants import TILE_WALL
                    if tiles[y, x] == TILE_WALL:
                        return False
                    if (x, y) in occupied and (x, y) != (player.x, player.y):
                        return False
                    return True

                self._path = astar(tiles, (self.x, self.y),
                                   (player.x, player.y), passable)
                if self._path and self._path[0] == (self.x, self.y):
                    self._path.pop(0)   # remove start node

            if self._path:
                nx, ny = self._path[0]
                dx, dy = nx - self.x, ny - self.y
                moved = self.move(dx, dy, tiles, entities)
                if moved:
                    self._path.pop(0)


class Goblin(Enemy):
    def __init__(self, x, y):
        super().__init__(x, y, 'g', COL_GOBLIN, 'Goblin',
                         hp=8, attack=4, defense=0, xp_reward=10,
                         sight_range=8)


class Orc(Enemy):
    def __init__(self, x, y):
        super().__init__(x, y, 'o', COL_ORC, 'Orc',
                         hp=16, attack=7, defense=1, xp_reward=20,
                         sight_range=7)


class Troll(Enemy):
    def __init__(self, x, y):
        super().__init__(x, y, 'T', COL_TROLL, 'Troll',
                         hp=30, attack=10, defense=3, xp_reward=40,
                         sight_range=6)


class Skeleton(Enemy):
    def __init__(self, x, y):
        super().__init__(x, y, 's', COL_SKELETON, 'Skeleton',
                         hp=12, attack=6, defense=1, xp_reward=15,
                         sight_range=10)


# ─── Spawning helpers ─────────────────────────────────────────────────────────

def spawn_entities(rooms, floor_number):
    """
    Given a list of rooms and the current floor, return lists of
    (enemies, items) to place in the dungeon.
    """
    enemies = []
    items   = []

    # Scale difficulty with floor
    max_enemies_per_room = min(2 + floor_number // 2, 5)
    max_items_per_room   = 2

    # Enemy pool with weights — goblins common early, harder enemies ramp up
    if floor_number == 1:
        enemy_pool = [Goblin, Goblin, Goblin, Skeleton]
    elif floor_number <= 3:
        enemy_pool = [Goblin, Goblin, Orc, Orc, Skeleton, Skeleton]
    elif floor_number <= 6:
        enemy_pool = [Goblin, Orc, Orc, Skeleton, Skeleton, Troll]
    else:
        enemy_pool = [Orc, Skeleton, Troll, Troll]

    # Skip the first room (player spawn)
    for room in rooms[1:]:
        num_enemies = random.randint(0, max_enemies_per_room)
        for _ in range(num_enemies):
            x = random.randint(room.x1 + 1, room.x2 - 2)
            y = random.randint(room.y1 + 1, room.y2 - 2)
            # Don't stack entities
            if not any(e.x == x and e.y == y for e in enemies):
                cls = random.choice(enemy_pool)
                enemies.append(cls(x, y))

        num_items = random.randint(0, max_items_per_room)
        for _ in range(num_items):
            x = random.randint(room.x1 + 1, room.x2 - 2)
            y = random.randint(room.y1 + 1, room.y2 - 2)
            roll = random.random()
            if roll < 0.6:
                items.append(HealthPotion(x, y))
            elif roll < 0.8:
                bonus = random.randint(1, 2 + floor_number)
                items.append(Weapon(x, y, f'+{bonus} Sword', bonus))
            else:
                bonus = random.randint(1, 1 + floor_number)
                items.append(Armour(x, y, f'+{bonus} Shield', bonus))

    return enemies, items