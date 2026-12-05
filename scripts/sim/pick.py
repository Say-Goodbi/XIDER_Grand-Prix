"""Pointing: where a ray from the host meets the floor."""


def ground_hit(pointer, height=0.0):
    """Host-space (x, z) where the pointer ray crosses the plane y=height.

    None when there is no ray, or it does not go down to the plane.
    """
    if not pointer.valid or abs(pointer.dir_y) < 1e-6:
        return None
    t = (height - pointer.origin_y) / pointer.dir_y
    if t <= 0:
        return None
    return pointer.origin_x + t * pointer.dir_x, pointer.origin_z + t * pointer.dir_z


class Clicks:
    """Turns held-down buttons into one event per press."""

    def __init__(self):
        self._was = {}

    def pressed(self, name, down):
        was, self._was[name] = self._was.get(name, False), down
        return down and not was
