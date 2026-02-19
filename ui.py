import pygame


class UI:
    """Side panel with stats, gene graphs, creature inspector, and controls."""

    BG = (25, 25, 35)
    TEXT = (180, 180, 200)
    TEXT_DIM = (130, 130, 150)
    TEXT_BRIGHT = (220, 220, 240)
    DIVIDER = (60, 60, 80)
    GRAPH_BG = (15, 15, 25)
    GRAPH_BORDER = (50, 50, 60)

    GRAPH_CONFIGS = [
        ("population", "Population", (200, 200, 200), (0, 150)),
        ("avg_speed", "Avg Speed", (100, 180, 255), (0.5, 3.0)),
        ("avg_vision", "Avg Vision", (100, 255, 140), (30, 150)),
        ("avg_size", "Avg Size", (255, 200, 100), (3, 15)),
        ("avg_aggression", "Avg Aggression", (255, 100, 100), (0, 1)),
    ]

    def __init__(self, panel_x, panel_width, screen_height):
        self.panel_x = panel_x
        self.panel_width = panel_width
        self.screen_height = screen_height

        self.font = None
        self.small_font = None
        self.title_font = None

        self.selected_creature = None
        self.paused = False
        self.fast_mode = False
        self.buttons: dict[str, pygame.Rect] = {}

    def init_fonts(self):
        self.title_font = pygame.font.SysFont("monospace", 18, bold=True)
        self.font = pygame.font.SysFont("monospace", 14)
        self.small_font = pygame.font.SysFont("monospace", 11)

        bx = self.panel_x + 10
        by = self.screen_height - 50
        self.buttons = {
            "pause": pygame.Rect(bx, by, 110, 35),
            "fast": pygame.Rect(bx + 120, by, 110, 35),
            "food_up": pygame.Rect(bx + 240, by, 55, 35),
            "food_down": pygame.Rect(bx + 305, by, 55, 35),
        }

    # -- Event handling --------------------------------------------------------

    def handle_click(self, x, y, world):
        pos = (x, y)

        for name, rect in self.buttons.items():
            if rect.collidepoint(pos):
                if name == "pause":
                    self.paused = not self.paused
                elif name == "fast":
                    self.fast_mode = not self.fast_mode
                elif name == "food_up":
                    world.food_spawn_rate = min(20, world.food_spawn_rate + 1)
                elif name == "food_down":
                    world.food_spawn_rate = max(0, world.food_spawn_rate - 1)
                return

        # Click in world area -> select creature
        if x < self.panel_x:
            self.selected_creature = world.get_creature_at(x, y)

    # -- Drawing ---------------------------------------------------------------

    def draw(self, surface, world):
        # Panel background
        panel = pygame.Rect(self.panel_x, 0, self.panel_width, self.screen_height)
        pygame.draw.rect(surface, self.BG, panel)
        pygame.draw.line(
            surface, self.DIVIDER,
            (self.panel_x, 0), (self.panel_x, self.screen_height), 2,
        )

        x = self.panel_x + 12
        y = 10

        # Title
        y = self._text(surface, self.title_font, "EVOLUTION SIMULATOR", x, y, self.TEXT_BRIGHT)
        y += 6

        # Stats block
        alive = len(world.creatures)
        stats = [
            f"Tick: {world.tick}",
            f"Population: {alive}",
            f"Max Generation: {world.generation_counter}",
            f"Food on map: {len(world.food_items)}",
            f"Corpses: {len(world.corpses)}",
            f"Food rate: {world.food_spawn_rate}/tick",
        ]
        for s in stats:
            y = self._text(surface, self.font, s, x, y, self.TEXT)
        y += 8

        # Graphs
        graph_w = self.panel_width - 30
        graph_h = 38

        if world.history["tick"]:
            for key, label, color, (vmin, vmax) in self.GRAPH_CONFIGS:
                data = world.history[key]
                if not data:
                    continue

                # Label + current value
                cur = f"{data[-1]:.2f}" if isinstance(data[-1], float) else str(data[-1])
                y = self._text(
                    surface, self.small_font,
                    f"{label}: {cur}", x, y, color,
                )

                # Graph background
                gr = pygame.Rect(x, y, graph_w, graph_h)
                pygame.draw.rect(surface, self.GRAPH_BG, gr)
                pygame.draw.rect(surface, self.GRAPH_BORDER, gr, 1)

                # Plot line
                if len(data) > 1:
                    points = self._graph_points(data, x, y, graph_w, graph_h, vmin, vmax)
                    if len(points) > 1:
                        pygame.draw.lines(surface, color, False, points, 2)

                y += graph_h + 6

        # Selected creature info
        sel = self.selected_creature
        if sel and sel.alive:
            y += 2
            pygame.draw.line(
                surface, self.DIVIDER,
                (x, y), (x + graph_w, y),
            )
            y += 6
            y = self._text(surface, self.font, "SELECTED CREATURE", x, y, self.TEXT_BRIGHT)
            y += 2

            info_lines = [
                f"Generation: {sel.generation}",
                f"Age: {sel.age}",
                f"Energy: {sel.energy:.1f} / {sel.max_energy:.1f}",
                "",
                "-- DNA --",
                f"  Speed:      {sel.dna.get('speed'):.2f}",
                f"  Vision:     {sel.dna.get('vision_radius'):.1f}",
                f"  Size:       {sel.dna.get('size'):.2f}",
                f"  Metabolism:  {sel.dna.get('metabolism'):.2f}",
                f"  Aggression:  {sel.dna.get('aggression'):.2f}",
            ]
            for line in info_lines:
                y = self._text(surface, self.small_font, line, x, y, self.TEXT_DIM)

            # Color swatch
            pygame.draw.rect(surface, sel.dna.color, (x + 2, y, 24, 12))
            pygame.draw.rect(surface, self.GRAPH_BORDER, (x + 2, y, 24, 12), 1)
            r, g, b = sel.dna.color
            self._text(
                surface, self.small_font,
                f"  Color: ({r}, {g}, {b})", x + 30, y, self.TEXT_DIM,
            )
        elif sel and not sel.alive:
            self.selected_creature = None

        # Buttons
        self._draw_btn(
            surface, self.buttons["pause"],
            "RESUME" if self.paused else "PAUSE",
            (70, 120, 70) if self.paused else (70, 70, 110),
        )
        self._draw_btn(
            surface, self.buttons["fast"],
            "10x ON" if self.fast_mode else "10x OFF",
            (130, 100, 60) if self.fast_mode else (70, 70, 100),
        )
        self._draw_btn(surface, self.buttons["food_up"], "Food+", (50, 90, 50))
        self._draw_btn(surface, self.buttons["food_down"], "Food-", (90, 50, 50))

        # Keyboard hints
        hint_y = self.screen_height - 70
        hints = "Space=Pause  F=Fast  +/-=Food  Esc=Quit"
        self._text(surface, self.small_font, hints, x, hint_y, (80, 80, 100))

    # -- Helpers ---------------------------------------------------------------

    @staticmethod
    def _graph_points(data, gx, gy, gw, gh, vmin, vmax):
        """Convert a data series to pixel coordinates for the graph rect."""
        n = len(data)
        # Downsample if too many points
        step = max(1, n // gw)
        sampled = data[::step]
        m = len(sampled)

        points = []
        for i, val in enumerate(sampled):
            px = gx + int(i / max(m - 1, 1) * gw)
            norm = (val - vmin) / (vmax - vmin) if vmax != vmin else 0.5
            norm = max(0.0, min(1.0, norm))
            py = gy + gh - int(norm * gh)
            points.append((px, py))
        return points

    def _text(self, surface, font, text, x, y, color):
        """Render a line of text and return the y after it."""
        surf = font.render(text, True, color)
        surface.blit(surf, (x, y))
        return y + surf.get_height() + 1

    def _draw_btn(self, surface, rect, label, color):
        pygame.draw.rect(surface, color, rect, border_radius=5)
        pygame.draw.rect(surface, (140, 140, 160), rect, 1, border_radius=5)
        txt = self.small_font.render(label, True, self.TEXT_BRIGHT)
        surface.blit(txt, txt.get_rect(center=rect.center))
