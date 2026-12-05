"""2D lidar: rays against the inflated hitboxes."""

import math


def _hit(world, shape, ox, oy, dx, dy):
    """Distance along a ray to the inflated box, or None (slab test)."""
    c, s = math.cos(-shape.yaw), math.sin(-shape.yaw)
    rx, ry = ox - shape.x, oy - shape.y
    lox, loy = rx * c - ry * s, rx * s + ry * c
    ldx, ldy = dx * c - dy * s, dx * s + dy * c
    m = world.margin(shape)
    t_min, t_max = 0.0, math.inf
    for o, d, h in ((lox, ldx, shape.half_x + m), (loy, ldy, shape.half_y + m)):
        if abs(d) < 1e-12:
            if abs(o) > h:
                return None
            continue
        t1, t2 = (-h - o) / d, (h - o) / d
        if t1 > t2:
            t1, t2 = t2, t1
        t_min, t_max = max(t_min, t1), min(t_max, t2)
        if t_min > t_max:
            return None
    return t_min


# Only the front matters for driving: 120 degrees by default.
FRONT_FOV = math.radians(120)


def scan(world, x, y, yaw, rays=72, fov=FRONT_FOV, max_range=20.0):
    """Ranges for `rays` beams centred on `yaw`; max_range where nothing hit.

    Pass fov=2*pi for a full circle.

    Shapes farther than max_range are rejected before the ray loop.
    """
    near = [s for s in world.shapes
            if math.hypot(s.x - x, s.y - y)
            - math.hypot(s.half_x, s.half_y) - world.margin(s) <= max_range]
    ranges = []
    for i in range(rays):
        if fov >= 2 * math.pi:
            a = yaw + fov * i / rays  # full circle: no duplicate end beam
        elif rays == 1:
            a = yaw
        else:
            a = yaw - fov / 2 + fov * i / (rays - 1)
        dx, dy = math.cos(a), math.sin(a)
        best = max_range
        for shape in near:
            t = _hit(world, shape, x, y, dx, dy)
            if t is not None and t < best:
                best = t
        ranges.append(best)
    return ranges
