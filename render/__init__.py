"""Public authoring API: draw image objects directly on the active page."""
from typing import Protocol, Self, runtime_checkable

from .object import RenderObject
from .frame import FrameBox
from .page import DEFAULT_PAGE_SIZE, Page, current_page


@runtime_checkable
class Renderable(Protocol):
    """An object that can paint itself on an explicit or active canvas."""

    def render(self, page: Page | None = None) -> Self: ...


__all__ = ["Page", "RenderObject", "FrameBox", "Renderable", "current_page", "DEFAULT_PAGE_SIZE"]
