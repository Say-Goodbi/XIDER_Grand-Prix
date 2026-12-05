"""Shapes the car senses, and the margins that inflate them."""

import math

# Live-editable: change a value and the next scan uses it.
DEFAULT_MARGINS = {"person": 0.5, "bicycle": 0.7, "static": 0.3}


class Shape:
    """An oriented box on the ground. Half sizes are along its own axes."""

    def __init__(self, ident, cls, x, y, yaw=0.0, half_x=0.5, half_y=0.5,
                 vx=0.0, vy=0.0):
        self.ident = ident
        self.cls = cls
        self.x, self.y, self.yaw = x, y, yaw
        self.half_x, self.half_y = half_x, half_y
        self.vx, self.vy = vx, vy

    def step(self, dt):
        self.x += self.vx * dt
        self.y += self.vy * dt


class World:
    def __init__(self):
        self.shapes = []
        self.margins = dict(DEFAULT_MARGINS)

    def add(self, shape):
        self.shapes.append(shape)
        return shape

    def margin(self, shape):
        return self.margins.get(shape.cls, self.margins["static"])

    def step(self, dt):
        for shape in self.shapes:
            shape.step(dt)

    def inflated_distance(self, shape, px, py):
        """Gap from a point to the inflated box; negative inside it."""
        c, s = math.cos(-shape.yaw), math.sin(-shape.yaw)
        dx, dy = px - shape.x, py - shape.y
        lx, ly = dx * c - dy * s, dx * s + dy * c
        m = self.margin(shape)
        qx = abs(lx) - (shape.half_x + m)
        qy = abs(ly) - (shape.half_y + m)
        return math.hypot(max(qx, 0.0), max(qy, 0.0)) + min(max(qx, qy), 0.0)
