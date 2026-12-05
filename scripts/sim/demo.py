"""The follow demo: a car follows a bicycle past a virtual obstacle."""

import math

from .car import Car
from .controller import Controller
from .path import SLOTS, Attached, Path
from .world import Shape, World

VIEWS = ("both", "truth", "sensed")
CYCLE = 22.0  # seconds before the scene restarts
ORIGIN = (-4.0, -1.5, -9.0)  # sim origin in host space (x, floor, z); the default desktop camera sits at 0,0,0 looking down -Z


class Demo:
    def __init__(self):
        self.view = "both"
        self.reset()

    def reset(self):
        self.age = 0.0
        self.world = World()
        self.rider = self.world.add(
            Shape(1, "bicycle", 4.0, 0.0, half_x=0.9, half_y=0.3, vx=1.0))
        self.obstacle = self.world.add(
            Shape(2, "static", 2.5, 0.0, half_x=0.4, half_y=0.4))
        self.car = Car(x=-1.0, y=0.0)
        self.checkpoints = []
        path = Path([Attached(self.rider, standoff=1.0, slot="behind")])
        self.controller = Controller(self.world, self.car, path)

    def step(self, dt):
        dt = min(dt, 0.1)  # a long frame must not blow up the integration
        self.age += dt
        if self.age > CYCLE and not self.checkpoints:  # never wipe a drawing
            self.reset()
        self.world.step(dt)
        self.controller.step(dt)

    def add_checkpoint(self, host_x, host_z):
        """Add a fixed checkpoint (host-space floor point); the car switches
        from following the rider to the drawn path."""
        ox, _, oz = ORIGIN
        point = (host_x - ox, host_z - oz)
        if not self.checkpoints:
            self.controller.path = Path([])  # leave the rider
            self.world.shapes.remove(self.rider)  # the rider rides away
        self.checkpoints.append(point)
        self.controller.path.add(point)

    def add_obstacle(self, host_x, host_z):
        ox, _, oz = ORIGIN
        self.world.add(Shape(100 + len(self.world.shapes), "static",
                             host_x - ox, host_z - oz, half_x=0.4, half_y=0.4))

    def cycle_view(self):
        """both -> truth (what exists) -> sensed (what the lidar sees)."""
        self.view = VIEWS[(VIEWS.index(self.view) + 1) % len(VIEWS)]

    def cycle_slot(self):
        """Move the car's slot around the rider: behind, left, right."""
        cp = self.controller.path.current
        if isinstance(cp, Attached):
            cp.slot = SLOTS[(SLOTS.index(cp.slot) + 1) % len(SLOTS)]

    @property
    def status(self):
        return self.controller.status

    def draw(self, draw_box, floor_y=ORIGIN[1]):
        """Call draw_box(x, y, z, yaw, sx, sy, sz, r, g, b) for every box."""
        ox, _, oz = ORIGIN
        oy = floor_y

        def box(shape_x, shape_y, theta, sx, sy, sz, height, color):
            draw_box(ox + shape_x, oy + height / 2, oz + shape_y, -theta,
                     sx, height, sz, *color)

        box(0, 0, 0, 40, 0, 40, 0.02, (60, 60, 70))
        for s in self.world.shapes if self.view != "sensed" else ():
            if s is self.rider:
                height, color = 1.7, (80, 160, 240)
            else:
                height, color = 0.8, (240, 200, 60)
            box(s.x, s.y, s.yaw, 2 * s.half_x, 0, 2 * s.half_y, height, color)
        for i, (x, y) in enumerate(self.checkpoints):
            reached = i < self.controller.path.index
            box(x, y, 0, 0.3, 0, 0.3, 0.05,
                (120, 120, 120) if reached else (255, 255, 255))
        c = self.car
        box(c.x, c.y, c.yaw, 0.6, 0, 0.4, 0.3, (230, 80, 60))
        # The lidar hits, as small boxes.
        if self.view == "truth":
            return
        half = self.controller.fov / 2
        n = len(self.controller.ranges)
        for i, r in enumerate(self.controller.ranges):
            if r < self.controller.max_range:
                a = c.yaw - half + 2 * half * i / (n - 1)
                box(c.x + r * math.cos(a), c.y + r * math.sin(a), 0,
                    0.08, 0, 0.08, 0.08, (90, 240, 120))
