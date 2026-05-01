"""
Renderer — pixel-space entities, mouse-aim player, orb trails, minimap.
"""

import math
import pygame
from core.constants import *

PANEL_X       = VIEWPORT_W * TILE_SIZE
PANEL_WIDTH   = SCREEN_WIDTH - PANEL_X
MAP_HEIGHT_PX = VIEWPORT_H * TILE_SIZE
MSG_HEIGHT    = SCREEN_HEIGHT - MAP_HEIGHT_PX


class Renderer:
    def __init__(self, surface):
        self.surface = surface
        pygame.font.init()

        try:
            self.tile_font  = pygame.font.Font(
                pygame.font.match_font('couriernew,courier,monospace'),
                TILE_SIZE - 4)
        except Exception:
            self.tile_font  = pygame.font.SysFont('monospace', TILE_SIZE - 4)

        try:
            self.ui_font    = pygame.font.Font(
                pygame.font.match_font('segoeui,arial,sans'), 16)
            self.ui_font_lg = pygame.font.Font(
                pygame.font.match_font('segoeui,arial,sans'), 20)
        except Exception:
            self.ui_font    = pygame.font.SysFont('sans', 16)
            self.ui_font_lg = pygame.font.SysFont('sans', 20)

        self._glyph_cache = {}

    # ── Helpers ───────────────────────────────────────────────────────────────

    def _glyph(self, char, colour):
        key = (char, colour)
        if key not in self._glyph_cache:
            self._glyph_cache[key] = self.tile_font.render(char, True, colour)
        return self._glyph_cache[key]

    def _draw_bar(self, x, y, w, h, value, maximum, fg, bg, label=''):
        pygame.draw.rect(self.surface, bg,  (x, y, w, h))
        fill = int(w * max(0, value) / maximum) if maximum > 0 else 0
        if fill > 0:
            pygame.draw.rect(self.surface, fg, (x, y, fill, h))
        pygame.draw.rect(self.surface, LIGHT_GRAY, (x, y, w, h), 1)
        if label:
            txt = self.ui_font.render(label, True, WHITE)
            self.surface.blit(txt, (x + 4, y + (h - txt.get_height()) // 2))

    def _world_to_screen(self, wx, wy, cam_px):
        return wx - cam_px[0], wy - cam_px[1]

    # ── Main render ───────────────────────────────────────────────────────────

    def render(self, gs):
        self.surface.fill(BLACK)
        cam_px = gs.camera_px
        self._draw_map(gs, cam_px)
        self._draw_items(gs, cam_px)
        self._draw_orbs(gs, cam_px)
        self._draw_enemies(gs, cam_px)
        self._draw_player(gs, cam_px)
        self._draw_panel(gs)
        self._draw_messages(gs)

    # ── Map ───────────────────────────────────────────────────────────────────

    def _draw_map(self, gs, cam_px):
        cam_tx, cam_ty = gs.camera
        visible  = gs.visible_tiles
        explored = gs.explored_tiles
        tiles    = gs.tiles

        for ty in range(VIEWPORT_H):
            for tx in range(VIEWPORT_W):
                wx = cam_tx + tx
                wy = cam_ty + ty
                if wx < 0 or wx >= MAP_WIDTH or wy < 0 or wy >= MAP_HEIGHT:
                    continue
                if (wx, wy) not in explored:
                    continue

                sx = tx * TILE_SIZE
                sy = ty * TILE_SIZE
                tile   = tiles[wy, wx]
                in_fov = (wx, wy) in visible

                if tile == TILE_WALL:
                    col  = COL_WALL_LIT if in_fov else COL_WALL_DARK
                    char = '#'
                elif tile == TILE_STAIRS_DOWN:
                    col  = COL_STAIRS if in_fov else (80, 70, 120)
                    char = '>'
                else:
                    col  = COL_FLOOR_LIT if in_fov else COL_FLOOR_DARK
                    char = '.'

                bg = (35, 30, 25) if in_fov else (15, 12, 10)
                pygame.draw.rect(self.surface, bg,
                                 (sx, sy, TILE_SIZE, TILE_SIZE))
                glyph = self._glyph(char, col)
                self.surface.blit(glyph,
                    (sx + (TILE_SIZE - glyph.get_width())  // 2,
                     sy + (TILE_SIZE - glyph.get_height()) // 2))

    # ── Items ─────────────────────────────────────────────────────────────────

    def _draw_items(self, gs, cam_px):
        for item in gs.items:
            tx = int(item.x) // TILE_SIZE
            ty = int(item.y) // TILE_SIZE
            if (tx, ty) not in gs.visible_tiles:
                continue
            sx, sy = self._world_to_screen(item.x, item.y, cam_px)
            if not (0 <= sx < PANEL_X and 0 <= sy < MAP_HEIGHT_PX):
                continue
            g = self._glyph(item.char, item.colour)
            self.surface.blit(g, (sx - g.get_width()//2,
                                  sy - g.get_height()//2))

    # ── Orbs ─────────────────────────────────────────────────────────────────

    def _draw_orbs(self, gs, cam_px):
        for orb in gs.orbs:
            sx, sy = self._world_to_screen(orb.x, orb.y, cam_px)

            # Draw trail
            for i, (tx, ty) in enumerate(orb.trail):
                tsx, tsy = self._world_to_screen(tx, ty, cam_px)
                alpha = int(180 * (i / max(len(orb.trail), 1)))
                radius = max(1, ORB_RADIUS - (len(orb.trail) - i))
                trail_col = tuple(int(c * alpha / 180) for c in orb.colour)
                if 0 <= tsx < PANEL_X and 0 <= tsy < MAP_HEIGHT_PX:
                    pygame.draw.circle(self.surface, trail_col,
                                       (int(tsx), int(tsy)), radius)

            # Draw orb core
            if 0 <= sx < PANEL_X and 0 <= sy < MAP_HEIGHT_PX:
                # Outer glow
                glow_surf = pygame.Surface((ORB_RADIUS*4, ORB_RADIUS*4),
                                           pygame.SRCALPHA)
                glow_col  = orb.colour + (60,)
                pygame.draw.circle(glow_surf, glow_col,
                                   (ORB_RADIUS*2, ORB_RADIUS*2), ORB_RADIUS*2)
                self.surface.blit(glow_surf,
                                  (int(sx) - ORB_RADIUS*2,
                                   int(sy) - ORB_RADIUS*2))
                # Core
                pygame.draw.circle(self.surface, orb.colour,
                                   (int(sx), int(sy)), ORB_RADIUS)
                pygame.draw.circle(self.surface, WHITE,
                                   (int(sx), int(sy)), max(1, ORB_RADIUS//2))

    # ── Enemies ───────────────────────────────────────────────────────────────

    def _draw_enemies(self, gs, cam_px):
        for enemy in gs.enemies:
            if not enemy.fighter.is_alive:
                continue
            tx = int(enemy.x) // TILE_SIZE
            ty = int(enemy.y) // TILE_SIZE
            if (tx, ty) not in gs.visible_tiles:
                continue
            sx, sy = self._world_to_screen(enemy.x, enemy.y, cam_px)
            if not (0 <= sx < PANEL_X and 0 <= sy < MAP_HEIGHT_PX):
                continue

            r = enemy.RADIUS
            # Body
            pygame.draw.circle(self.surface, enemy.colour, (int(sx), int(sy)), r)
            # Direction nub
            nx = int(sx + math.cos(enemy.angle) * r)
            ny = int(sy + math.sin(enemy.angle) * r)
            pygame.draw.circle(self.surface, WHITE, (nx, ny), max(2, r//3))
            # HP bar above
            bar_w = r * 2
            hp_frac = enemy.fighter.hp / enemy.fighter.max_hp
            pygame.draw.rect(self.surface, (80, 20, 20),
                             (int(sx) - r, int(sy) - r - 6, bar_w, 4))
            pygame.draw.rect(self.surface, (200, 60, 60),
                             (int(sx) - r, int(sy) - r - 6,
                              int(bar_w * hp_frac), 4))

    # ── Player ────────────────────────────────────────────────────────────────

    def _draw_player(self, gs, cam_px):
        p  = gs.player
        sx, sy = self._world_to_screen(p.x, p.y, cam_px)
        r = p.RADIUS

        # Flicker white when invincible frames active
        col = WHITE if p._iframes > 0 and int(p._iframes * 10) % 2 == 0 \
              else COL_PLAYER

        # Body circle
        pygame.draw.circle(self.surface, col, (int(sx), int(sy)), r)

        # Direction indicator — a line and a small circle at the front
        front_x = int(sx + math.cos(p.angle) * (r + 5))
        front_y = int(sy + math.sin(p.angle) * (r + 5))
        pygame.draw.line(self.surface, WHITE,
                         (int(sx), int(sy)), (front_x, front_y), 2)
        pygame.draw.circle(self.surface, WHITE, (front_x, front_y), 3)

    # ── Side panel ────────────────────────────────────────────────────────────

    def _draw_panel(self, gs):
        pygame.draw.rect(self.surface, COL_PANEL_BG,
                         (PANEL_X, 0, PANEL_WIDTH, MAP_HEIGHT_PX))
        pygame.draw.line(self.surface, MID_GRAY,
                         (PANEL_X, 0), (PANEL_X, MAP_HEIGHT_PX), 2)

        p  = gs.player
        f  = p.fighter
        px = PANEL_X + 12
        py = 12

        def label(text, colour=LIGHT_GRAY, big=False):
            nonlocal py
            font = self.ui_font_lg if big else self.ui_font
            surf = font.render(text, True, colour)
            self.surface.blit(surf, (px, py))
            py += surf.get_height() + 4

        label("DUNGEON CRAWLER", WHITE, big=True)
        py += 6
        pygame.draw.line(self.surface, MID_GRAY,
                         (PANEL_X + 8, py), (SCREEN_WIDTH - 8, py), 1)
        py += 8

        label(f"Floor {p.floor}", COL_STAIRS)
        label(f"Level {p.level}", WHITE)
        py += 4

        label("HP", LIGHT_GRAY)
        self._draw_bar(px, py, PANEL_WIDTH - 24, 18,
                       f.hp, f.max_hp, COL_HP_BAR_FG, COL_HP_BAR_BG,
                       f'{int(f.hp)} / {f.max_hp}')
        py += 24

        label("XP", LIGHT_GRAY)
        self._draw_bar(px, py, PANEL_WIDTH - 24, 18,
                       p.xp, p.xp_to_level, COL_XP_BAR_FG, COL_XP_BAR_BG,
                       f'{p.xp} / {p.xp_to_level}')
        py += 28

        pygame.draw.line(self.surface, MID_GRAY,
                         (PANEL_X + 8, py), (SCREEN_WIDTH - 8, py), 1)
        py += 8

        label("Stats", COL_MSG_YELLOW)
        label(f"ATK  {f.attack:>3}", WHITE)
        label(f"DEF  {f.defense:>3}", WHITE)
        label(f"Kills {p.kills:>3}", WHITE)
        py += 8

        pygame.draw.line(self.surface, MID_GRAY,
                         (PANEL_X + 8, py), (SCREEN_WIDTH - 8, py), 1)
        py += 8
        label("Inventory (1-5 to use)", COL_MSG_YELLOW)
        if not p.inventory:
            label("  Empty", LIGHT_GRAY)
        for i, item in enumerate(p.inventory[:5]):
            label(f"  {i+1}. {item.name}", WHITE)

        self._draw_minimap(gs, PANEL_X + 8, MAP_HEIGHT_PX - 175,
                           PANEL_WIDTH - 16, 165)

    # ── Minimap ───────────────────────────────────────────────────────────────

    def _draw_minimap(self, gs, mx, my, mw, mh):
        pygame.draw.rect(self.surface, (10, 8, 8), (mx, my, mw, mh))
        pygame.draw.rect(self.surface, MID_GRAY,   (mx, my, mw, mh), 1)

        lbl = self.ui_font.render("Map", True, COL_MSG_YELLOW)
        self.surface.blit(lbl, (mx + 4, my + 3))
        my += lbl.get_height() + 6
        mh -= lbl.get_height() + 6

        tile_px_w = mw / MAP_WIDTH
        tile_px_h = mh / MAP_HEIGHT
        explored  = gs.explored_tiles
        visible   = gs.visible_tiles
        tiles     = gs.tiles

        for (wx, wy) in explored:
            tile   = tiles[wy, wx]
            in_fov = (wx, wy) in visible
            if tile == TILE_WALL:
                col = (70, 60, 50) if in_fov else (40, 35, 30)
            elif tile == TILE_STAIRS_DOWN:
                col = COL_STAIRS
            else:
                col = (130, 115, 90) if in_fov else (70, 62, 50)
            rx = int(mx + wx * tile_px_w)
            ry = int(my + wy * tile_px_h)
            pygame.draw.rect(self.surface, col,
                             (rx, ry, max(1, int(tile_px_w)),
                              max(1, int(tile_px_h))))

        # Enemies in view
        for enemy in gs.enemies:
            if enemy.fighter.is_alive and \
               (enemy.tile_x, enemy.tile_y) in visible:
                ex = int(mx + enemy.tile_x * tile_px_w)
                ey = int(my + enemy.tile_y * tile_px_h)
                pygame.draw.rect(self.surface, (220, 60, 60),
                                 (ex, ey, max(2, int(tile_px_w)),
                                  max(2, int(tile_px_h))))

        # Stairs
        sx, sy = gs.stairs_pos
        if (sx, sy) in explored:
            pygame.draw.rect(self.surface, COL_STAIRS,
                             (int(mx + sx * tile_px_w),
                              int(my + sy * tile_px_h),
                              max(2, int(tile_px_w)),
                              max(2, int(tile_px_h))))

        # Player
        ppx = int(mx + gs.player.tile_x * tile_px_w)
        ppy = int(my + gs.player.tile_y * tile_px_h)
        dot = max(3, int(tile_px_w * 1.5))
        pygame.draw.rect(self.surface, COL_PLAYER,
                         (ppx - dot//2, ppy - dot//2, dot, dot))

        # Viewport rect
        cam_x, cam_y = gs.camera
        pygame.draw.rect(self.surface, (180, 180, 180),
                         (int(mx + cam_x * tile_px_w),
                          int(my + cam_y * tile_px_h),
                          int(VIEWPORT_W * tile_px_w),
                          int(VIEWPORT_H * tile_px_h)), 1)

    # ── Message log ──────────────────────────────────────────────────────────

    def _draw_messages(self, gs):
        msg_y = MAP_HEIGHT_PX
        pygame.draw.rect(self.surface, (15, 13, 10),
                         (0, msg_y, SCREEN_WIDTH, MSG_HEIGHT))
        pygame.draw.line(self.surface, MID_GRAY,
                         (0, msg_y), (SCREEN_WIDTH, msg_y), 2)
        for i, (text, colour) in enumerate(gs.message_log.last(4)):
            surf = self.ui_font.render(text, True, colour)
            self.surface.blit(surf, (8, msg_y + 6 + i * 22))

    # ── Overlays ─────────────────────────────────────────────────────────────

    def render_game_over(self):
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 180))
        self.surface.blit(overlay, (0, 0))
        big   = pygame.font.SysFont('monospace', 64, bold=True)
        small = pygame.font.SysFont('monospace', 28)
        t1 = big.render("YOU DIED",  True, (200, 40,  40))
        t2 = small.render("R to restart  |  Q to quit", True, LIGHT_GRAY)
        cx, cy = SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2
        self.surface.blit(t1, t1.get_rect(center=(cx, cy - 40)))
        self.surface.blit(t2, t2.get_rect(center=(cx, cy + 30)))

    def render_victory(self):
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 180))
        self.surface.blit(overlay, (0, 0))
        big   = pygame.font.SysFont('monospace', 56, bold=True)
        small = pygame.font.SysFont('monospace', 28)
        t1 = big.render("YOU ESCAPED!",  True, (80, 200, 240))
        t2 = small.render("R to restart  |  Q to quit", True, LIGHT_GRAY)
        cx, cy = SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2
        self.surface.blit(t1, t1.get_rect(center=(cx, cy - 40)))
        self.surface.blit(t2, t2.get_rect(center=(cx, cy + 30)))