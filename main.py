"""
main.py — Entry point for the roguelike.

Controls
--------
  Arrow keys / WASD / numpad  — move / attack
  1-5                          — use inventory item
  R                            — restart (on game over / win)
  Q / Escape                   — quit
"""

import sys
import os
import pygame

# Allow imports from the project root
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from core.constants  import *
from core.game_state import GameState
from ui.renderer     import Renderer


def main():
    pygame.init()
    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
    pygame.display.set_caption(TITLE)
    clock    = pygame.time.Clock()
    gs       = GameState()
    renderer = Renderer(screen)

    # Direction mapping
    move_keys = {
        pygame.K_UP:     ( 0, -1), pygame.K_w:    ( 0, -1), pygame.K_KP8: ( 0, -1),
        pygame.K_DOWN:   ( 0,  1), pygame.K_s:    ( 0,  1), pygame.K_KP2: ( 0,  1),
        pygame.K_LEFT:   (-1,  0), pygame.K_a:    (-1,  0), pygame.K_KP4: (-1,  0),
        pygame.K_RIGHT:  ( 1,  0), pygame.K_d:    ( 1,  0), pygame.K_KP6: ( 1,  0),
        # Diagonals (numpad)
        pygame.K_KP7: (-1, -1), pygame.K_KP9: ( 1, -1),
        pygame.K_KP1: (-1,  1), pygame.K_KP3: ( 1,  1),
    }

    item_keys = {
        pygame.K_1: 0, pygame.K_2: 1, pygame.K_3: 2,
        pygame.K_4: 3, pygame.K_5: 4,
    }

    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            elif event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_q, pygame.K_ESCAPE):
                    running = False

                elif event.key == pygame.K_r:
                    gs.restart()

                elif event.key in move_keys and not gs.game_over and not gs.victory:
                    dx, dy = move_keys[event.key]
                    gs.handle_player_move(dx, dy)

                elif event.key in item_keys and not gs.game_over and not gs.victory:
                    gs.use_item(item_keys[event.key])

        renderer.render(gs)

        if gs.game_over:
            renderer.render_game_over()
        elif gs.victory:
            renderer.render_victory()

        pygame.display.flip()
        clock.tick(FPS)

    pygame.quit()
    sys.exit()


if __name__ == '__main__':
    main()
