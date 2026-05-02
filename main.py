"""
main.py — Real-time dungeon crawler entry point.
Async main loop required for Pygbag (WebAssembly) compatibility.

Controls
--------
  WASD / Arrow keys   — move
  Mouse               — aim
  Left click / Space  — fire orb
  Hold to rapid-fire  — hold left mouse button
  1-5                 — use inventory item
  R                   — restart (game over / win screen)
  Q / Escape          — quit
"""

import sys
import os
import asyncio
import pygame

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from core.constants  import *
from core.game_state import GameState
from ui.renderer     import Renderer


async def main():
    pygame.init()
    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
    pygame.display.set_caption(TITLE)
    pygame.mouse.set_visible(True)
    clock    = pygame.time.Clock()
    gs       = GameState()
    renderer = Renderer(screen)

    item_keys = {
        pygame.K_1: 0, pygame.K_2: 1, pygame.K_3: 2,
        pygame.K_4: 3, pygame.K_5: 4,
    }

    mouse_held = False

    while True:
        dt = clock.tick(FPS) / 1000.0
        dt = min(dt, 0.05)   # clamp so big lag spikes don't tunnel entities

        mouse_fired = False

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()

            elif event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_q, pygame.K_ESCAPE):
                    pygame.quit()
                    sys.exit()
                elif event.key == pygame.K_r:
                    gs.restart()
                elif event.key == pygame.K_SPACE:
                    mouse_fired = True
                elif event.key in item_keys:
                    gs.use_item(item_keys[event.key])

            elif event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1:
                    mouse_held  = True
                    mouse_fired = True

            elif event.type == pygame.MOUSEBUTTONUP:
                if event.button == 1:
                    mouse_held = False

        # Rapid fire while holding mouse button
        if mouse_held:
            mouse_fired = True

        keys      = pygame.key.get_pressed()
        mouse_pos = pygame.mouse.get_pos()

        gs.update(keys, mouse_pos, mouse_fired, dt)

        renderer.render(gs)
        if gs.game_over:
            renderer.render_game_over()
        elif gs.victory:
            renderer.render_victory()

        pygame.display.flip()
        await asyncio.sleep(0)   # yields control to browser each frame


asyncio.run(main())