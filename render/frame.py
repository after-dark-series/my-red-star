"""Page-local frame geometry shared by PNG placement and artwork clipping.

This is an authoring value, not a drawing container. Render order still comes
from explicit RenderObject.render() calls in the page source.
"""
from dataclasses import dataclass

from .object import coordinates, polygon


@dataclass(frozen=True)
class FrameBox:
    position: tuple[int, int]
    size: tuple[int, int]
    insets: tuple[int, int, int, int]  # left, top, right, bottom
    local_polygon: tuple[tuple[float, float], ...] | None = None

    def __post_init__(self):
        coordinates(self.position, 2, "frame position")
        coordinates(self.size, 2, "frame size")
        coordinates(self.insets, 4, "frame insets")
        if any(isinstance(v, bool) or not isinstance(v, int) or v < 0
               for v in (*self.size, *self.insets)):
            raise ValueError("Frame size and insets must be non-negative integers")
        l, t, r, b = self.insets
        if self.size[0] <= l + r or self.size[1] <= t + b:
            raise ValueError("Frame must have a positive aperture")
        polygon(self.local_polygon)

    @property
    def clip(self):
        x, y = self.position
        w, h = self.size
        l, t, r, b = self.insets
        return [x + l, y + t, x + w - r, y + h - b]

    @property
    def clip_polygon(self):
        if self.local_polygon is None:
            return None
        x, y = self.position
        return [[x + px, y + py] for px, py in self.local_polygon]
