"""Exercise the real source loader, active canvas, and saved page together."""

from __future__ import annotations

import importlib
import os
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image

from importlib import import_module
current_page = import_module("render").current_page


renderer = importlib.import_module("render.print")
object_model = importlib.import_module("render.object")


class PageSourceTests(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory(prefix="page-source-")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        for directory in ("04_objects/watercolor", "04_objects/storyboard", "render"):
            (self.root / directory).mkdir(parents=True)
        for name, color in (("watercolor/red", (255, 0, 0, 255)), ("storyboard/blue", (0, 0, 255, 255))):
            Image.new("RGBA", (6, 4), color).save(self.root / f"04_objects/{name}.png")
            (self.root / f"04_objects/{name}.json").write_text("not placement JSON", encoding="utf-8")
        self.source = self.root / "render/page1.py"
        self.output = self.root / "06_print/page1.png"
        for module in (renderer, object_model):
            override = patch.object(module, "ROOT", self.root)
            override.start()
            self.addCleanup(override.stop)
        # The source loader may prepend its root; keep that change inside this test.
        search_path = patch.object(sys, "path", sys.path.copy())
        search_path.start()
        self.addCleanup(search_path.stop)
        environment = patch.dict(os.environ, {
            "RENDER_PAGE": "page1",
            "RENDER_OUTPUT": "06_print",
            "PAGE_WIDTH_MM": "25.4",
            "PAGE_HEIGHT_MM": "25.4",
            "DPI": "72",
            "BLEED": "true",
        }, clear=True)
        environment.start()
        self.addCleanup(environment.stop)

    def write_source(self, source: str) -> None:
        self.source.write_text(textwrap.dedent(source), encoding="utf-8")

    def test_global_page_selection_ignores_old_node_and_supports_custom_source(self):
        self.write_source('''
            from importlib import import_module
            RenderObject = import_module("render").RenderObject
            PAGE_SIZE = (10, 8)
            def draw():
                RenderObject("red").set_png("04_objects/watercolor/red.png").render()
        ''')
        custom = self.root / "custom-render"
        custom.mkdir()
        self.source.rename(custom / "page1.py")
        with patch.dict(os.environ, {"RENDER_SOURCE": "custom-render", "RENDER_NODE": "does-not-exist"}):
            output, drawn = renderer.render_page()
        self.assertEqual(output, self.output)
        self.assertEqual([obj.id for obj in drawn], ["red"])
        self.assertFalse((custom / "does-not-exist").exists())

    def test_page_selector_cannot_execute_runtime_modules_or_escape_source(self):
        for name in ("page", "print", "object", "page-1", "page00", "page01", "../page1", "node1/page1",
                     "page0_envelope", "page0_envelope_text", "page1_envelope", "page00_envelope", "page0_envelope/../page1"):
            with self.subTest(name=name), self.assertRaisesRegex(RuntimeError, "Invalid page name"):
                renderer.load_page(name)

    def test_source_controls_geometry_and_all_draws_regardless_of_stale_stage_environment(self) -> None:
        self.write_source('''
            from importlib import import_module
            RenderObject = import_module("render").RenderObject
            current_page = import_module("render").current_page

            PAGE_SIZE = (19, 13)
            DPI = 144

            def draw():
                RenderObject("red-watercolor").set_png("04_objects/watercolor/red.png").render()
                assert current_page().canvas.getpixel((1, 1)) == (255, 0, 0, 255)
                (RenderObject("blue-storyboard").set_png("04_objects/storyboard/blue.png")
                 .set_position(2, 0).render())
                RenderObject("disabled-without-png").setDisabled().render()
        ''')
        expected_pixels = None
        for stage in (None, "storyboard", "final", "mixed", "invalid"):
            with self.subTest(RENDER_STAGE=stage), patch.dict(os.environ):
                if stage is None:
                    os.environ.pop("RENDER_STAGE", None)
                else:
                    os.environ["RENDER_STAGE"] = stage
                output, drawn = renderer.render_page()

                self.assertEqual(output, self.output)
                self.assertEqual([obj.id for obj in drawn], ["red-watercolor", "blue-storyboard"])
                with Image.open(output) as page:
                    self.assertEqual(page.size, (19, 13))
                    self.assertAlmostEqual(page.info["dpi"][0], 144, delta=0.02)
                    self.assertAlmostEqual(page.info["dpi"][1], 144, delta=0.02)
                    self.assertEqual(page.getpixel((0, 1)), (255, 0, 0, 255))
                    self.assertEqual(page.getpixel((3, 1)), (0, 0, 255, 255))
                    self.assertEqual(page.getpixel((18, 12)), (255, 255, 255, 255))
                    if expected_pixels is None:
                        expected_pixels = page.tobytes()
                    self.assertEqual(page.tobytes(), expected_pixels)

    def test_composition_and_object_sources_share_placement_clipping_and_paint_order(self) -> None:
        composition = self.root / "03_composition/storyboard/001/P1W1.png"
        composition.parent.mkdir(parents=True)
        Image.new("RGBA", (8, 6), (100, 50, 150, 255)).save(composition)
        original = composition.read_bytes()
        self.write_source('''
            from importlib import import_module
            RenderObject = import_module("render").RenderObject
            PAGE_SIZE = (20, 15)
            DPI = 300
            def draw():
                # P1W1: Complete scene, followed by an independent object.
                (RenderObject("P1W1-composition")
                 .set_png("03_composition/storyboard/001/P1W1.png")
                 .set_position(2, 3).set_clip([3, 4, 6, 7]).render())
                (RenderObject("red-object")
                 .set_png("04_objects/watercolor/red.png")
                 .set_position(5, 5).render())
        ''')
        output, drawn = renderer.render_page()
        self.assertEqual([obj.id for obj in drawn], ["P1W1-composition", "red-object"])
        with Image.open(output) as page:
            self.assertEqual(page.getpixel((2, 3)), (255, 255, 255, 255))
            self.assertEqual(page.getpixel((3, 4)), (100, 50, 150, 255))
            self.assertEqual(page.getpixel((5, 5)), (255, 0, 0, 255))
            self.assertEqual(page.getpixel((6, 4)), (255, 255, 255, 255))
        self.assertEqual(composition.read_bytes(), original)

    def test_source_without_geometry_constants_uses_page_defaults(self) -> None:
        self.write_source('''
            from importlib import import_module
            RenderObject = import_module("render").RenderObject

            def draw():
                RenderObject("native").set_png("04_objects/watercolor/red.png").render()
        ''')

        output, drawn = renderer.render_page()

        self.assertEqual([obj.id for obj in drawn], ["native"])
        with Image.open(output) as page:
            self.assertEqual(page.size, (1748, 2480))
            self.assertAlmostEqual(page.info["dpi"][0], 300, delta=0.02)
            self.assertAlmostEqual(page.info["dpi"][1], 300, delta=0.02)
            self.assertEqual(page.getpixel((0, 0)), (255, 0, 0, 255))
            self.assertEqual(page.getpixel((6, 0)), (255, 255, 255, 255))

    def test_failed_draw_preserves_existing_output_and_releases_page_context(self) -> None:
        self.output.parent.mkdir()
        Image.new("RGBA", (3, 3), (0, 255, 0, 255)).save(self.output)
        original_output = self.output.read_bytes()
        self.write_source('''
            from importlib import import_module
            RenderObject = import_module("render").RenderObject

            PAGE_SIZE = (9, 9)

            def draw():
                RenderObject("partial").set_png("04_objects/watercolor/red.png").render()
                raise RuntimeError("source-draw-failed")
        ''')

        with self.assertRaisesRegex(RuntimeError, "source-draw-failed"):
            renderer.render_page()

        self.assertEqual(self.output.read_bytes(), original_output)
        with self.assertRaisesRegex(RuntimeError, r"Page|context|active"):
            current_page()

    def test_output_defaults_to_stage07_and_accepts_explicit_preview_directory(self) -> None:
        self.write_source('''
            from importlib import import_module
            RenderObject = import_module("render").RenderObject
            PAGE_SIZE = (10, 8)
            def draw():
                RenderObject("red").set_png("04_objects/watercolor/red.png").render()
        ''')
        expected_pixels = None
        for setting, directory in ((None, "06_print"), ("", "06_print"),
                                   ("exports/custom preview", "exports/custom preview")):
            with self.subTest(RENDER_OUTPUT=setting), patch.dict(os.environ):
                if setting is None:
                    os.environ.pop("RENDER_OUTPUT", None)
                else:
                    os.environ["RENDER_OUTPUT"] = setting
                output, _ = renderer.render_page()
                self.assertEqual(output, self.root / directory / "page1.png")
                with Image.open(output) as page:
                    self.assertEqual(page.getpixel((0, 0)), (255, 0, 0, 255))
                    if expected_pixels is None:
                        expected_pixels = page.tobytes()
                    self.assertEqual(page.tobytes(), expected_pixels)
        self.assertFalse((self.root / "print").exists())

if __name__ == "__main__":
    unittest.main()
