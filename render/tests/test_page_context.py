"""Context routing must draw now and restore the caller after exit or failure."""

from __future__ import annotations

import importlib
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image

from importlib import import_module
Page = import_module("render").Page
RenderObject = import_module("render").RenderObject


class PageContextTests(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory(prefix="page-context-")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        (self.root / "04_objects").mkdir()
        for name, color in (("red", (255, 0, 0, 255)), ("blue", (0, 0, 255, 255))):
            Image.new("RGBA", (4, 4), color).save(self.root / f"04_objects/{name}.png")
        for name in ("render.print", "render.object"):
            root_patch = patch.object(importlib.import_module(name), "ROOT", self.root)
            root_patch.start()
            self.addCleanup(root_patch.stop)

    def obj(self, name: str, color: str = "red") -> RenderObject:
        return RenderObject(name).set_png(f"04_objects/{color}.png")

    def test_explicit_target_draws_outside_context_and_does_not_replace_active_page(self) -> None:
        target = Page("target", size=(16, 16))
        self.obj("outside").render(target)
        self.assertEqual(target.canvas.getpixel((1, 1)), (255, 0, 0, 255))

        with Page("active", size=(16, 16)) as active:
            self.obj("explicit", "blue").set_position(4, 0).render(target)
            self.obj("implicit").set_position(8, 0).render()
            self.assertEqual(active.canvas.getpixel((9, 1)), (255, 0, 0, 255))
            self.assertEqual(active.canvas.getpixel((5, 1)), (255, 255, 255, 255))
            self.assertEqual(target.canvas.getpixel((5, 1)), (0, 0, 255, 255))
            self.assertEqual(target.canvas.getpixel((9, 1)), (255, 255, 255, 255))
            self.assertEqual([obj.id for obj in active.drawn_objects], ["implicit"])
        self.assertEqual([obj.id for obj in target.drawn_objects], ["outside", "explicit"])

    def test_nested_context_restores_outer_canvas(self) -> None:
        with Page("outer", size=(16, 16)) as outer:
            self.obj("outer-before").render()
            with Page("inner", size=(16, 16)) as inner:
                self.obj("inner", "blue").render()
                self.assertEqual(inner.canvas.getpixel((1, 1)), (0, 0, 255, 255))
                self.assertEqual(outer.canvas.getpixel((1, 1)), (255, 0, 0, 255))
            self.obj("outer-after").set_position(8, 0).render()
            self.assertEqual(outer.canvas.getpixel((9, 1)), (255, 0, 0, 255))
            self.assertEqual(inner.canvas.getpixel((9, 1)), (255, 255, 255, 255))
            self.assertEqual([obj.id for obj in outer.drawn_objects], ["outer-before", "outer-after"])

    def test_exception_restores_parent_and_leaves_no_active_page_after_outer_exit(self) -> None:
        with Page("outer", size=(16, 16)) as outer:
            with self.assertRaisesRegex(RuntimeError, "deliberate failure"):
                with Page("inner", size=(16, 16)) as inner:
                    self.obj("inner", "blue").render()
                    raise RuntimeError("deliberate failure")
            self.obj("restored").render()
            self.assertEqual(outer.canvas.getpixel((1, 1)), (255, 0, 0, 255))
            self.assertEqual(inner.canvas.getpixel((1, 1)), (0, 0, 255, 255))
        with self.assertRaisesRegex(RuntimeError, r"Page|context|active"):
            self.obj("after-exit").render()

    def test_failed_top_level_draw_resets_context_and_does_not_leak_canvas(self) -> None:
        failed = Page("failed", size=(16, 16))
        with self.assertRaisesRegex((ValueError, RuntimeError), r"PNG|set_png"):
            with failed:
                RenderObject("missing-png").render()
        self.assertEqual(failed.drawn_objects, [])
        self.assertEqual(failed.canvas.getpixel((1, 1)), (255, 255, 255, 255))
        with self.assertRaisesRegex(RuntimeError, r"Page|context|active"):
            self.obj("no-active-page").render()
        with Page("recovery", size=(16, 16)) as recovery:
            self.obj("recovery").render()
            self.assertEqual(recovery.canvas.getpixel((1, 1)), (255, 0, 0, 255))
            self.assertEqual(failed.canvas.getpixel((1, 1)), (255, 255, 255, 255))


if __name__ == "__main__":
    unittest.main()
