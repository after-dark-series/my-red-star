"""A page is one canvas; render calls paint it immediately in execution order."""
from __future__ import annotations

from contextvars import ContextVar

from PIL import Image

from .object import RenderObject, identifier, number

DEFAULT_PAGE_SIZE = (1748, 2480)
_ACTIVE_PAGE: ContextVar[Page | None] = ContextVar("active_render_page", default=None)


def current_page() -> Page:
    page = _ACTIVE_PAGE.get()
    if page is None:
        raise RuntimeError("No active Page; use 'with Page(...)' or pass page=... to render()")
    return page


class Page:
    def __init__(self, id: str = "page", size=DEFAULT_PAGE_SIZE, dpi=300, *, frame_windows=None):
        self.id = identifier(id)
        if (not isinstance(size, (list, tuple)) or len(size) != 2
                or any(isinstance(v, bool) or not isinstance(v, int) or v <= 0 for v in size)):
            raise ValueError("Page size must contain two positive integers")
        self.dpi = number(dpi, "dpi")
        if self.dpi <= 0:
            raise ValueError("dpi must be positive")
        self.size = tuple(size)
        self.canvas = Image.new("RGBA", self.size, (255, 255, 255, 255))
        self.drawn_objects: list[RenderObject] = []
        self.frame_windows = frame_windows
        self._finished = False
        self._context_tokens = ContextVar("page_context_tokens", default=())

    def __enter__(self) -> Page:
        token = _ACTIVE_PAGE.set(self)
        self._context_tokens.set((*self._context_tokens.get(), token))
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        tokens = self._context_tokens.get()
        if not tokens:
            raise RuntimeError("Page context exit has no matching entry")
        _ACTIVE_PAGE.reset(tokens[-1])
        self._context_tokens.set(tokens[:-1])
        if exc_type is None and len(tokens) == 1:
            self.finish()
        return False

    def finish(self):
        if not self._finished:
            from .filmstrip import apply
            from .print import ROOT
            apply(self.canvas, self.drawn_objects, ROOT, self.frame_windows)
            self._finished = True
        return self

    def draw(self, obj: RenderObject) -> Page:
        if not isinstance(obj, RenderObject):
            raise TypeError("Page.draw expects a RenderObject")
        if obj.disabled:
            return self
        self._finished = False
        snapshot = obj.instance(obj.id)
        # Imported lazily so authoring primitives do not depend on CLI startup.
        from .print import render_object

        # Descriptions may replace artwork, but must not erase an already drawn
        # frame (including its antialiased border). Later frames paint normally.
        frame_mask = None
        previous = None
        if snapshot.description_enabled:
            frames = [item for item in self.drawn_objects
                      if not item.description_enabled
                      and item.is_frame]
            if frames:
                frame_pixels = Image.new("RGBA", self.size)
                for frame in frames:
                    render_object(frame_pixels, frame)
                frame_mask = frame_pixels.getchannel("A").point(lambda a: 255 if a else 0)
                previous = self.canvas.copy()
        render_object(self.canvas, snapshot)
        if frame_mask is not None:
            self.canvas.paste(previous, (0, 0), frame_mask)
        self.drawn_objects.append(snapshot)
        return self
