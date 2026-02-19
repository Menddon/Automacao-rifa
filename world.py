import random

from creature import Creature


class World:
    """The 2D environment where creatures live, eat, reproduce, and die."""

    MAX_HISTORY = 500  # Max data points kept for graphs

    def __init__(self, width, height):
        self.width = width
        self.height = height

        self.creatures: list[Creature] = []
        self.new_creatures: list[Creature] = []
        self.food_items: list[tuple] = []  # (x, y, energy)
        self.corpses: list[tuple] = []  # (x, y, energy, decay_timer)

        self.food_spawn_rate = 3  # food items per tick
        self.max_food = 150
        self.max_creatures = 150
        self.tick = 0
        self.generation_counter = 0

        self.history: dict[str, list] = {
            "population": [],
            "avg_speed": [],
            "avg_vision": [],
            "avg_size": [],
            "avg_aggression": [],
            "tick": [],
        }
        self.history_interval = 30  # record every N ticks

    def spawn_initial(self, count=40):
        for _ in range(count):
            x = random.uniform(20, self.width - 20)
            y = random.uniform(20, self.height - 20)
            self.creatures.append(Creature(x, y))

    def spawn_food(self):
        for _ in range(self.food_spawn_rate):
            if len(self.food_items) < self.max_food:
                x = random.uniform(10, self.width - 10)
                y = random.uniform(10, self.height - 10)
                energy = random.uniform(15, 35)
                self.food_items.append((x, y, energy))

    def update(self):
        self.tick += 1

        # Spawn food
        self.spawn_food()

        # Shuffle creature order to reduce update-ordering bias
        random.shuffle(self.creatures)

        # Update every creature
        self.new_creatures = []
        for creature in self.creatures:
            creature.update(self)

        # Integrate newborns
        self.creatures.extend(self.new_creatures)

        # Remove dead
        self.creatures = [c for c in self.creatures if c.alive]

        # Decay corpses
        surviving_corpses = []
        for x, y, energy, timer in self.corpses:
            if timer > 1:
                surviving_corpses.append((x, y, energy, timer - 1))
        self.corpses = surviving_corpses

        # Record historical data
        if self.tick % self.history_interval == 0 and self.creatures:
            self._record_history()

        # Track max generation
        if self.creatures:
            self.generation_counter = max(
                c.generation for c in self.creatures
            )

    def _record_history(self):
        n = len(self.creatures)
        if n == 0:
            return

        self.history["population"].append(n)
        self.history["avg_speed"].append(
            sum(c.dna.get("speed") for c in self.creatures) / n
        )
        self.history["avg_vision"].append(
            sum(c.dna.get("vision_radius") for c in self.creatures) / n
        )
        self.history["avg_size"].append(
            sum(c.dna.get("size") for c in self.creatures) / n
        )
        self.history["avg_aggression"].append(
            sum(c.dna.get("aggression") for c in self.creatures) / n
        )
        self.history["tick"].append(self.tick)

        # Trim history
        for key in self.history:
            if len(self.history[key]) > self.MAX_HISTORY:
                self.history[key] = self.history[key][-self.MAX_HISTORY :]

    def get_creature_at(self, x, y):
        """Return the creature closest to (x,y) if within click range."""
        best = None
        best_dsq = float("inf")
        for c in self.creatures:
            dsq = (c.x - x) ** 2 + (c.y - y) ** 2
            threshold = (c.radius + 5) ** 2
            if dsq < threshold and dsq < best_dsq:
                best_dsq = dsq
                best = c
        return best
