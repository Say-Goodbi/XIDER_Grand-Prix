"""The follow demo: a car follows a bicycle past a virtual obstacle."""

import math

from .car import Car
from .controller import Controller
from .path import Attached, Path
from .world import Shape, World

CYCLE = 22.0  # seconds before the scene restarts
ORIGIN = (-6.0, 0.0, -4.0)  # where the sim origin sits in the host's space


class Demo:
    def __init__(self):
        self.reset()

    def reset(self):
        self.age = 0.0
        self.world = World()
        self.rider = self.world.add(
            Shape(1, "bicycle", 3.0, 0.0, half_x=0.9, half_y=0.3, vx=1.0))
        self.obstacle = self.world.add(
            Shape(2, "static", 4.5, 0.0, half_x=0.4, half_y=0.4))
        self.car = Car(x=0.5, y=0.0)
        path = Path([Attached(self.rider, standoff=1.0, slot="behind")])
        self.controller = Controller(self.world, self.car, path)

    def step(self, dt):
        dt = min(dt, 0.1)  # a long frame must not blow up the integration
        self.age += dt
        if self.age > CYCLE:
            self.reset()
        self.world.step(dt)
        self.controller.step(dt)

    @property
    def status(self):
        return self.controller.status

    def draw(self, draw_box):
        """Call draw_box(x, y, z, yaw, sx, sy, sz, r, g, b) for every box."""
        ox, oy, oz = ORIGIN

        def box(shape_x, shape_y, theta, sx, sy, sz, height, color):
            draw_box(ox + shape_x, oy + height / 2, oz + shape_y, -theta,
                     sx, height, sz, *color)

        box(0, 0, 0, 40, 0, 40, 0.02, (60, 60, 70))
        for s, height, color in (
                (self.rider, 1.7, (80, 160, 240)),
                (self.obstacle, 0.8, (240, 200, 60))):
            box(s.x, s.y, s.yaw, 2 * s.half_x, 0, 2 * s.half_y, height, color)
        c = self.car
        box(c.x, c.y, c.yaw, 0.6, 0, 0.4, 0.3, (230, 80, 60))
        # The lidar hits, as small boxes.
        half = self.controller.fov / 2
        n = len(self.controller.ranges)
        for i, r in enumerate(self.controller.ranges):
            if r < self.controller.max_range:
                a = c.yaw - half + 2 * half * i / (n - 1)
                box(c.x + r * math.cos(a), c.y + r * math.sin(a), 0,
                    0.08, 0, 0.08, 0.08, (90, 240, 120))
