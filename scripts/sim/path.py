"""Checkpoints: fixed points, and points attached to a moving shape."""

import math

SLOTS = ("behind", "left", "right")


class Attached:
    """A checkpoint that follows a shape, in a slot around it.

    The gap is measured from the raw hitbox and is never smaller than the
    shape's safety margin, so the goal is always outside the inflated box.
    """

    def __init__(self, shape, standoff=1.0, slot="behind", car_half_len=0.3,
                 car_half_width=0.2):
        assert slot in SLOTS, slot
        self.shape, self.standoff, self.slot = shape, standoff, slot
        self.car_half_len, self.car_half_width = car_half_len, car_half_width

    def point(self, world, x=None, y=None):
        """The slot point; given the car's position, a staging point first
        when the car is behind the shape and must move sideways to a side slot."""
        s = self.shape
        gap = max(self.standoff, world.margin(s))
        if self.slot == "behind":
            lx, ly = -(s.half_x + gap + self.car_half_len), 0.0
        else:
            side = 1.0 if self.slot == "left" else -1.0
            lx, ly = 0.0, side * (s.half_y + gap + self.car_half_width)
        c, n = math.cos(s.yaw), math.sin(s.yaw)
        if x is not None and self.slot != "behind":
            cx = (x - s.x) * c + (y - s.y) * n
            cy = -(x - s.x) * n + (y - s.y) * c
            clear = -(s.half_x + world.margin(s) + 0.3)
            if cx < clear and abs(cy - ly) > 0.4:
                # Slide over while still behind the inflated box, then catch up.
                lx = min(cx + 1.5, clear)
        return s.x + lx * c - ly * n, s.y + lx * n + ly * c


class Path:
    """A list of checkpoints (x, y tuples or Attached), visited in order."""

    def __init__(self, checkpoints, loop=False, reach=0.5):
        self.checkpoints = list(checkpoints)
        self.loop, self.reach, self.index = loop, reach, 0

    def add(self, checkpoint):
        """Append a checkpoint; a finished path resumes towards it."""
        self.checkpoints.append(checkpoint)

    @property
    def finished(self):
        return self.index >= len(self.checkpoints)

    @property
    def current(self):
        return None if self.finished else self.checkpoints[self.index]

    def goal(self, world, x, y):
        """The point to drive to now, advancing past reached fixed points.

        An attached checkpoint is never "reached": it is followed.
        """
        while not self.finished:
            cp = self.current
            if isinstance(cp, Attached):
                return cp.point(world, x, y)
            if math.hypot(cp[0] - x, cp[1] - y) > self.reach:
                return cp
            self.index += 1
            if self.loop and self.finished:
                self.index = 0
        return None
