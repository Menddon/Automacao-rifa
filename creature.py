import math
import random

import pygame

from dna import DNA


class Creature:
    """A living organism in the simulation with DNA-driven behavior."""

    def __init__(self, x, y, dna=None, generation=0):
        self.x = x
        self.y = y
        self.dna = dna or DNA()
        self.generation = generation
        self.energy = self.max_energy * 0.5
        self.alive = True
        self.age = 0
        # Movement direction (unit vector)
        angle = random.uniform(0, 2 * math.pi)
        self.dx = math.cos(angle)
        self.dy = math.sin(angle)

    # -- Derived properties from DNA ------------------------------------------

    @property
    def max_energy(self):
        return self.dna.get("size") * 20

    @property
    def effective_speed(self):
        """Bigger creatures pay a speed penalty."""
        base = self.dna.get("speed")
        size_factor = 1.0 - (self.dna.get("size") / 15.0) * 0.3
        return base * max(0.3, size_factor)

    @property
    def radius(self):
        return max(2, int(self.dna.get("size")))

    @property
    def repro_threshold(self):
        """High metabolism allows reproducing at lower energy fraction."""
        meta = self.dna.get("metabolism")
        fraction = 0.80 - meta * 0.15  # range: 0.65 .. 0.785
        return self.max_energy * fraction

    # -- Main update -----------------------------------------------------------

    def update(self, world):
        if not self.alive:
            return

        self.age += 1

        # Base metabolism energy drain
        meta_cost = self.dna.get("metabolism") * self.dna.get("size") * 0.03
        self.energy -= meta_cost

        # Decide where to move
        target = self._find_target(world)
        if target:
            tx, ty = target
            ddx = tx - self.x
            ddy = ty - self.y
            dist = math.sqrt(ddx * ddx + ddy * ddy)
            if dist > 1:
                self.dx = ddx / dist
                self.dy = ddy / dist
        else:
            # Random walk: occasional direction change
            if random.random() < 0.03:
                angle = random.uniform(0, 2 * math.pi)
                self.dx = math.cos(angle)
                self.dy = math.sin(angle)

        # Move
        spd = self.effective_speed
        self.x += self.dx * spd
        self.y += self.dy * spd

        # Movement energy cost
        move_cost = spd * self.dna.get("size") * 0.015
        self.energy -= move_cost

        # Bounce off walls
        self._bounce(world)

        # Age-based death (increasing chance after age 2500)
        if self.age > 2500:
            if random.random() < (self.age - 2500) * 0.00008:
                self.die(world)
                return

        # Starvation
        if self.energy <= 0:
            self.die(world)
            return

        # Try to eat nearby food / corpses
        self._eat(world)

        # Try to attack smaller creatures (if aggressive)
        if self.dna.get("aggression") > 0.4:
            self._attack(world)

        # Try to reproduce
        if self.energy > self.repro_threshold:
            self._reproduce(world)

    # -- Behaviour helpers -----------------------------------------------------

    def _find_target(self, world):
        vision = self.dna.get("vision_radius")
        vision_sq = vision * vision

        # Priority 1: flee from threats if peaceful
        if self.dna.get("aggression") < 0.3:
            flee_target = self._check_threats(world, vision, vision_sq)
            if flee_target:
                return flee_target

        best = None
        best_dist_sq = vision_sq

        # Look for food
        for food in world.food_items:
            dsq = (food[0] - self.x) ** 2 + (food[1] - self.y) ** 2
            if dsq < best_dist_sq:
                best_dist_sq = dsq
                best = (food[0], food[1])

        # Look for corpses
        for corpse in world.corpses:
            dsq = (corpse[0] - self.x) ** 2 + (corpse[1] - self.y) ** 2
            if dsq < best_dist_sq:
                best_dist_sq = dsq
                best = (corpse[0], corpse[1])

        # Aggressive creatures hunt smaller prey
        if self.dna.get("aggression") > 0.5:
            my_size = self.dna.get("size")
            for c in world.creatures:
                if c is self or not c.alive:
                    continue
                if c.dna.get("size") < my_size * 0.85:
                    dsq = (c.x - self.x) ** 2 + (c.y - self.y) ** 2
                    if dsq < best_dist_sq:
                        best_dist_sq = dsq
                        best = (c.x, c.y)

        return best

    def _check_threats(self, world, vision, vision_sq):
        """Return a flee-target position if a threatening creature is nearby."""
        threat_range_sq = (vision * 0.7) ** 2
        my_size = self.dna.get("size")
        for c in world.creatures:
            if c is self or not c.alive:
                continue
            if c.dna.get("aggression") > 0.5 and c.dna.get("size") > my_size:
                ddx = c.x - self.x
                ddy = c.y - self.y
                dsq = ddx * ddx + ddy * ddy
                if dsq < threat_range_sq and dsq > 0.01:
                    dist = math.sqrt(dsq)
                    # Flee in opposite direction
                    return (
                        self.x - (ddx / dist) * vision,
                        self.y - (ddy / dist) * vision,
                    )
        return None

    def _eat(self, world):
        eat_range = self.radius + 3
        eat_range_sq = eat_range * eat_range

        # Eat food
        for food in world.food_items:
            dsq = (food[0] - self.x) ** 2 + (food[1] - self.y) ** 2
            if dsq < eat_range_sq:
                if food in world.food_items:
                    self.energy = min(self.max_energy, self.energy + food[2])
                    world.food_items.remove(food)
                return

        # Eat corpses
        for corpse in world.corpses:
            dsq = (corpse[0] - self.x) ** 2 + (corpse[1] - self.y) ** 2
            if dsq < eat_range_sq:
                if corpse in world.corpses:
                    self.energy = min(self.max_energy, self.energy + corpse[2])
                    world.corpses.remove(corpse)
                return

    def _attack(self, world):
        my_size = self.dna.get("size")
        attack_range = self.radius + 5
        attack_range_sq = attack_range * attack_range

        for c in world.creatures:
            if c is self or not c.alive:
                continue
            dsq = (c.x - self.x) ** 2 + (c.y - self.y) ** 2
            combined_r = attack_range + c.radius
            if dsq < combined_r * combined_r:
                if my_size > c.dna.get("size") * 0.8:
                    gain = c.energy * 0.7
                    self.energy = min(self.max_energy, self.energy + gain)
                    c.die(world)
                    return

    def _reproduce(self, world):
        if len(world.creatures) + len(world.new_creatures) >= world.max_creatures:
            return

        cost = self.max_energy * 0.5
        self.energy -= cost

        child_dna = self.dna.mutate()
        ox = random.uniform(-20, 20)
        oy = random.uniform(-20, 20)
        child = Creature(
            self.x + ox, self.y + oy, child_dna, self.generation + 1
        )
        child.energy = cost * 0.8
        world.new_creatures.append(child)

    def _bounce(self, world):
        r = self.radius
        if self.x < r:
            self.x = r
            self.dx = abs(self.dx)
        elif self.x > world.width - r:
            self.x = world.width - r
            self.dx = -abs(self.dx)
        if self.y < r:
            self.y = r
            self.dy = abs(self.dy)
        elif self.y > world.height - r:
            self.y = world.height - r
            self.dy = -abs(self.dy)

    def die(self, world):
        if not self.alive:
            return
        self.alive = False
        energy_val = self.dna.get("size") * 5
        world.corpses.append((self.x, self.y, energy_val, 500))

    # -- Drawing ---------------------------------------------------------------

    def draw(self, surface, selected=False):
        pos = (int(self.x), int(self.y))
        r = self.radius
        color = self.dna.color

        # Vision radius ring when selected
        if selected:
            vis_color = (color[0] // 3, color[1] // 3, color[2] // 3)
            pygame.draw.circle(
                surface, vis_color, pos, int(self.dna.get("vision_radius")), 1
            )

        # Body
        pygame.draw.circle(surface, color, pos, r)

        # Aggression indicator: red outline
        if self.dna.get("aggression") > 0.5:
            pygame.draw.circle(surface, (255, 50, 50), pos, r + 1, 1)

        # Energy bar
        bar_w = r * 2
        bar_h = 2
        ratio = max(0, self.energy / self.max_energy)
        bx = pos[0] - r
        by = pos[1] - r - 5
        pygame.draw.rect(surface, (50, 50, 50), (bx, by, bar_w, bar_h))
        green = int(255 * ratio)
        red = 255 - green
        pygame.draw.rect(
            surface, (red, green, 0), (bx, by, int(bar_w * ratio), bar_h)
        )
