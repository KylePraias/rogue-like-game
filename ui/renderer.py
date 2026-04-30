"""
Renderer: draws everything to the pygame display surface.

Layout
------
  [ MAP VIEWPORT          ] [ SIDE PANEL ]
  [ 960 x 704             ] [ 320 x 704  ]
  ─────────────────────────────────────────
  [ MESSAGE LOG (full width, 96px tall)   ]
"""

import pygame
from core.constants import *


PANEL_X      = VIEWPORT_W * TILE_SIZE          # 960
PANEL_WIDTH  = SCREEN_WIDTH - PANEL_X          # 320
MAP_HEIGHT_PX = VIEWPORT_H * TILE_SIZE         # 704
MSG_HEIGHT   = SCREEN_HEIGHT - MAP_HEIGHT_PX   # 96


class Renderer:
    def __init__(self, surface: pygame.Surface):
        self.surface = surface
        pygame.font.init()

        # Tile font (monospace for map characters)
        try:
            self.tile_font = pygame.font.Font(
                pygame.font.match_font('couriernew,courier,monospace'), TILE_SIZE - 4)
        except Exception:
            self.tile_font = pygame.font.SysFont('monospace', TILE_SIZE - 4)

        # UI font
        try:
            self.ui_font   = pygame.font.Font(
                pygame.font.match_font('segoeui,arial,sans'), 16)
            self.ui_font_lg = pygame.font.Font(
                pygame.font.match_font('segoeui,arial,sans'), 20)
        except Exception:
            self.ui_font    = pygame.font.SysFont('sans', 16)
            self.ui_font_lg = pygame.font.SysFont('sans', 20)

        # Pre-render tile glyphs cache
        self._glyph_cache = {}

    # ── Glyph helpers ─────────────────────────────────────────────────────────

    def _glyph(self, char, colour, font=None):
        key = (char, colour)
        if key not in self._glyph_cache:
            f = font or self.tile_font
            self._glyph_cache[key] = f.render(char, True, colour)
        return self._glyph_cache[key]

    # ── Bar drawing ───────────────────────────────────────────────────────────

    def _draw_bar(self, x, y, w, h, value, maximum, fg, bg, label=''):
        pygame.draw.rect(self.surface, bg,  (x, y, w, h))
        fill = int(w * value / maximum) if maximum > 0 else 0
        if fill > 0:
            pygame.draw.rect(self.surface, fg, (x, y, fill, h))
        pygame.draw.rect(self.surface, LIGHT_GRAY, (x, y, w, h), 1)
        if label:
            txt = self.ui_font.render(label, True, WHITE)
            self.surface.blit(txt, (x + 4, y + (h - txt.get_height()) // 2))

    # ── Main render ───────────────────────────────────────────────────────────

    def render(self, game_state):
        self.surface.fill(BLACK)
        self._draw_map(game_state)
        self._draw_entities(game_state)
        self._draw_panel(game_state)
        self._draw_messages(game_state)

    # ── Map ───────────────────────────────────────────────────────────────────

    def _draw_map(self, gs):
        cam_x, cam_y = gs.camera
        tiles     = gs.tiles
        visible   = gs.visible_tiles
        explored  = gs.explored_tiles

        for ty in range(VIEWPORT_H):
            for tx in range(VIEWPORT_W):
                wx = cam_x + tx   # world tile coords
                wy = cam_y + ty

                if wx < 0 or wx >= MAP_WIDTH or wy < 0 or wy >= MAP_HEIGHT:
                    continue

                screen_x = tx * TILE_SIZE
                screen_y = ty * TILE_SIZE

                tile = tiles[wy, wx]
                in_fov   = (wx, wy) in visible
                explored_tile = (wx, wy) in explored

                if not explored_tile:
                    continue   # void / unseen

                if tile == TILE_WALL:
                    col = COL_WALL_LIT if in_fov else COL_WALL_DARK
                    char = '#'
                elif tile == TILE_STAIRS_DOWN:
                    col = COL_STAIRS if in_fov else (80, 70, 120)
                    char = '>'
                else:
                    col = COL_FLOOR_LIT if in_fov else COL_FLOOR_DARK
                    char = '.'

                # Draw tile background
                bg = (35, 30, 25) if in_fov else (15, 12, 10)
                pygame.draw.rect(self.surface, bg,
                                 (screen_x, screen_y, TILE_SIZE, TILE_SIZE))
                glyph = self._glyph(char, col)
                self.surface.blit(glyph,
                    (screen_x + (TILE_SIZE - glyph.get_width())  // 2,
                     screen_y + (TILE_SIZE - glyph.get_height()) // 2))

    # ── Entities ─────────────────────────────────────────────────────────────

    def _draw_entities(self, gs):
        cam_x, cam_y = gs.camera
        visible = gs.visible_tiles

        # Draw items first, then enemies, then player on top
        draw_order = gs.items + [e for e in gs.enemies if e.fighter.is_alive] \
                     + [gs.player]

        for entity in draw_order:
            wx, wy = entity.x, entity.y
            if (wx, wy) not in visible:
                continue
            tx = wx - cam_x
            ty = wy - cam_y
            if tx < 0 or tx >= VIEWPORT_W or ty < 0 or ty >= VIEWPORT_H:
                continue
            sx = tx * TILE_SIZE
            sy = ty * TILE_SIZE
            glyph = self._glyph(entity.char, entity.colour)
            self.surface.blit(glyph,
                (sx + (TILE_SIZE - glyph.get_width())  // 2,
                 sy + (TILE_SIZE - glyph.get_height()) // 2))

    # ── Side panel ────────────────────────────────────────────────────────────

    def _draw_panel(self, gs):
        panel_rect = (PANEL_X, 0, PANEL_WIDTH, MAP_HEIGHT_PX)
        pygame.draw.rect(self.surface, COL_PANEL_BG, panel_rect)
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

        # HP bar
        label("HP", LIGHT_GRAY)
        self._draw_bar(px, py, PANEL_WIDTH - 24, 18,
                       f.hp, f.max_hp,
                       COL_HP_BAR_FG, COL_HP_BAR_BG,
                       f'{f.hp} / {f.max_hp}')
        py += 24

        # XP bar
        label("XP", LIGHT_GRAY)
        self._draw_bar(px, py, PANEL_WIDTH - 24, 18,
                       p.xp, p.xp_to_level,
                       COL_XP_BAR_FG, COL_XP_BAR_BG,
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

        # Inventory
        pygame.draw.line(self.surface, MID_GRAY,
                         (PANEL_X + 8, py), (SCREEN_WIDTH - 8, py), 1)
        py += 8
        label("Inventory (press 1-5 to use)", COL_MSG_YELLOW)
        if not p.inventory:
            label("  Empty", LIGHT_GRAY)
        for i, item in enumerate(p.inventory[:5]):
            label(f"  {i+1}. {item.name}", WHITE)

        # Minimap at bottom of panel
        self._draw_minimap(gs, PANEL_X + 8, MAP_HEIGHT_PX - 175,
                           PANEL_WIDTH - 16, 165)

    # ── Minimap ───────────────────────────────────────────────────────────────

    def _draw_minimap(self, gs, mx, my, mw, mh):
        """
        Draw a minimap inside the rectangle (mx, my, mw, mh).
        Each world tile maps to a small pixel block.
        Only explored tiles are shown.
        """
        # Background + border
        pygame.draw.rect(self.surface, (10, 8, 8), (mx, my, mw, mh))
        pygame.draw.rect(self.surface, MID_GRAY,   (mx, my, mw, mh), 1)

        # Label
        label_surf = self.ui_font.render("Map", True, COL_MSG_YELLOW)
        self.surface.blit(label_surf, (mx + 4, my + 3))
        my    += label_surf.get_height() + 6
        mh    -= label_surf.get_height() + 6

        # How many pixels per tile — fit the full map into the minimap area
        tile_px_w = mw / MAP_WIDTH
        tile_px_h = mh / MAP_HEIGHT

        explored = gs.explored_tiles
        visible  = gs.visible_tiles
        tiles    = gs.tiles

        # Draw tiles
        for (wx, wy) in explored:
            tile = tiles[wy, wx]
            in_fov = (wx, wy) in visible

            if tile == TILE_WALL:
                col = (70, 60, 50) if in_fov else (40, 35, 30)
            elif tile == TILE_STAIRS_DOWN:
                col = COL_STAIRS
            else:
                col = (130, 115, 90) if in_fov else (70, 62, 50)

            rx = int(mx + wx * tile_px_w)
            ry = int(my + wy * tile_px_h)
            rw = max(1, int(tile_px_w))
            rh = max(1, int(tile_px_h))
            pygame.draw.rect(self.surface, col, (rx, ry, rw, rh))

        # Draw living enemies as red dots
        for enemy in gs.enemies:
            if enemy.fighter.is_alive and (enemy.x, enemy.y) in visible:
                ex = int(mx + enemy.x * tile_px_w)
                ey = int(my + enemy.y * tile_px_h)
                pygame.draw.rect(self.surface, (220, 60, 60),
                                 (ex, ey, max(2, int(tile_px_w)),
                                  max(2, int(tile_px_h))))

        # Draw stairs marker (always visible once explored)
        sx, sy = gs.stairs_pos
        if (sx, sy) in explored:
            rx = int(mx + sx * tile_px_w)
            ry = int(my + sy * tile_px_h)
            pygame.draw.rect(self.surface, COL_STAIRS,
                             (rx, ry, max(2, int(tile_px_w)),
                              max(2, int(tile_px_h))))

        # Draw player as bright white dot (always on top)
        px_screen = int(mx + gs.player.x * tile_px_w)
        py_screen = int(my + gs.player.y * tile_px_h)
        dot_size  = max(3, int(tile_px_w * 1.5))
        pygame.draw.rect(self.surface, COL_PLAYER,
                         (px_screen - dot_size // 2,
                          py_screen - dot_size // 2,
                          dot_size, dot_size))

        # Draw viewport boundary so player knows what they're looking at
        cam_x, cam_y = gs.camera
        vx = int(mx + cam_x * tile_px_w)
        vy = int(my + cam_y * tile_px_h)
        vw = int(VIEWPORT_W * tile_px_w)
        vh = int(VIEWPORT_H * tile_px_h)
        pygame.draw.rect(self.surface, (180, 180, 180), (vx, vy, vw, vh), 1)

    # ── Message log ──────────────────────────────────────────────────────────

    def _draw_messages(self, gs):
        msg_y = MAP_HEIGHT_PX
        pygame.draw.rect(self.surface, (15, 13, 10),
                         (0, msg_y, SCREEN_WIDTH, MSG_HEIGHT))
        pygame.draw.line(self.surface, MID_GRAY,
                         (0, msg_y), (SCREEN_WIDTH, msg_y), 2)

        messages = gs.message_log.last(4)
        line_h   = 22
        for i, (text, colour) in enumerate(messages):
            surf = self.ui_font.render(text, True, colour)
            self.surface.blit(surf, (8, msg_y + 6 + i * line_h))

    # ── Game over / win overlays ──────────────────────────────────────────────

    def render_game_over(self):
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 180))
        self.surface.blit(overlay, (0, 0))
        big = pygame.font.SysFont('monospace', 64, bold=True)
        small = pygame.font.SysFont('monospace', 28)
        t1 = big.render("YOU DIED", True, (200, 40, 40))
        t2 = small.render("Press R to restart or Q to quit", True, LIGHT_GRAY)
        cx = SCREEN_WIDTH  // 2
        cy = SCREEN_HEIGHT // 2
        self.surface.blit(t1, t1.get_rect(center=(cx, cy - 40)))
        self.surface.blit(t2, t2.get_rect(center=(cx, cy + 30)))

    def render_victory(self):
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 180))
        self.surface.blit(overlay, (0, 0))
        big   = pygame.font.SysFont('monospace', 56, bold=True)
        small = pygame.font.SysFont('monospace', 28)
        t1 = big.render("YOU ESCAPED!", True, (80, 200, 240))
        t2 = small.render("Press R to restart or Q to quit", True, LIGHT_GRAY)
        cx = SCREEN_WIDTH  // 2
        cy = SCREEN_HEIGHT // 2
        self.surface.blit(t1, t1.get_rect(center=(cx, cy - 40)))
        self.surface.blit(t2, t2.get_rect(center=(cx, cy + 30)))