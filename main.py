"""
Darwinian Evolution Simulator
=============================
A 2D simulation where creatures with mutable DNA compete for food,
hunt each other, reproduce with mutations, and evolve over generations.

Controls:
  Space     - Pause / Resume
  F         - Toggle 10x speed
  +/-       - Increase / Decrease food spawn rate
  Click     - Select a creature to inspect its DNA
  Esc       - Quit

Run:
  python main.py
"""

import sys

import pygame

from world import World
from ui import UI

# Layout
WORLD_W = 800
WORLD_H = 700
PANEL_W = 400
SCREEN_W = WORLD_W + PANEL_W
SCREEN_H = WORLD_H
FPS = 60


def main():
    pygame.init()
    screen = pygame.display.set_mode((SCREEN_W, SCREEN_H))
    pygame.display.set_caption("Darwinian Evolution Simulator")
    clock = pygame.time.Clock()

    world = World(WORLD_W, WORLD_H)
    world.spawn_initial(40)

    ui = UI(WORLD_W, PANEL_W, SCREEN_H)
    ui.init_fonts()

    running = True

    while running:
        # -- Events ------------------------------------------------------------
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            elif event.type == pygame.MOUSEBUTTONDOWN:
                ui.handle_click(event.pos[0], event.pos[1], world)

            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_SPACE:
                    ui.paused = not ui.paused
                elif event.key == pygame.K_f:
                    ui.fast_mode = not ui.fast_mode
                elif event.key == pygame.K_PLUS or event.key == pygame.K_EQUALS:
                    world.food_spawn_rate = min(20, world.food_spawn_rate + 1)
                elif event.key == pygame.K_MINUS:
                    world.food_spawn_rate = max(0, world.food_spawn_rate - 1)
                elif event.key == pygame.K_ESCAPE:
                    running = False

        # -- Update ------------------------------------------------------------
        if not ui.paused:
            steps = 10 if ui.fast_mode else 1
            for _ in range(steps):
                world.update()
                # Auto-repopulate on extinction
                if len(world.creatures) == 0:
                    world.spawn_initial(20)

        # -- Draw --------------------------------------------------------------
        # World background
        screen.fill((10, 15, 10))

        # Subtle grid
        grid_color = (18, 22, 18)
        for gx in range(0, WORLD_W, 50):
            pygame.draw.line(screen, grid_color, (gx, 0), (gx, WORLD_H))
        for gy in range(0, WORLD_H, 50):
            pygame.draw.line(screen, grid_color, (0, gy), (WORLD_W, gy))

        # Food (green dots)
        for food in world.food_items:
            pygame.draw.circle(
                screen, (40, 170, 40), (int(food[0]), int(food[1])), 3
            )

        # Corpses (brown dots)
        for corpse in world.corpses:
            cx, cy = int(corpse[0]), int(corpse[1])
            pygame.draw.circle(screen, (110, 75, 45), (cx, cy), 4)
            pygame.draw.circle(screen, (80, 50, 30), (cx, cy), 4, 1)

        # Creatures
        for creature in world.creatures:
            selected = creature is ui.selected_creature
            creature.draw(screen, selected)

        # UI panel
        ui.draw(screen, world)

        # Paused overlay indicator
        if ui.paused:
            pause_font = pygame.font.SysFont("monospace", 28, bold=True)
            txt = pause_font.render("PAUSED", True, (255, 255, 255))
            rect = txt.get_rect(center=(WORLD_W // 2, 30))
            bg = pygame.Surface((rect.width + 20, rect.height + 10), pygame.SRCALPHA)
            bg.fill((0, 0, 0, 150))
            screen.blit(bg, (rect.x - 10, rect.y - 5))
            screen.blit(txt, rect)

        pygame.display.flip()
        clock.tick(FPS)

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()
