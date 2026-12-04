"""Pixel-level checks for immediate drawing of independent canon instances."""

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


renderer = importlib.import_module("render.print")
object_model = importlib.import_module("render.object")


class ObjectRenderTests(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory(prefix="canon-object-render-")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        (self.root / "04_objects").mkdir()
        for module in (renderer, object_model):
            root_patch = patch.object(module, "ROOT", self.root)
            root_patch.start()
            self.addCleanup(root_patch.stop)

    def png(self, name: str, color: tuple[int, int, int, int], size=(8, 8)) -> str:
        path = f"04_objects/{name}.png"
        Image.new("RGBA", size, color).save(self.root / path)
        return path

    def obj(self, name: str, path: str) -> RenderObject:
        return RenderObject(name).set_png(path)

    def draw(self, objects, size=(32, 16)) -> Image.Image:
        page = Page(size=size)
        page.canvas.paste((0, 0, 0, 0), (0, 0, *size))
        for obj in objects:
            obj.render(page)
        return page.canvas

    def test_png_only_draws_immediately_at_native_size_and_top_left(self) -> None:
        path = self.png("native", (255, 0, 0, 255))
        with Page(size=(32, 16)) as page:
            obj = RenderObject("native")
            result = obj.set_png(path).render()
            self.assertIs(result, obj)
            self.assertEqual(page.canvas.getpixel((0, 0)), (255, 0, 0, 255))
            self.assertEqual(page.canvas.getpixel((7, 7)), (255, 0, 0, 255))
            self.assertEqual(page.canvas.getpixel((8, 0)), (255, 255, 255, 255))
            self.assertEqual([item.id for item in page.drawn_objects], ["native"])

    def test_duplicate_asset_strokes_both_contribute_even_for_same_object(self) -> None:
        path = self.png("translucent", (255, 0, 0, 128))
        for same_object in (False, True):
            with self.subTest(same_object=same_object), Page(size=(16, 16)) as page:
                page.canvas.paste((0, 0, 0, 0), (0, 0, 16, 16))
                first = self.obj("first", path).set_position(2, 2)
                first.render()
                self.assertEqual(page.canvas.getpixel((4, 4)), (255, 0, 0, 128))
                second = first if same_object else first.instance("second")
                second.render()
                self.assertEqual(page.canvas.getpixel((4, 4)), (255, 0, 0, 192))
                self.assertEqual(len(page.drawn_objects), 2)

    def test_draw_sequence_preserves_call_order_and_skips_disabled_objects(self) -> None:
        red = self.png("red", (255, 0, 0, 255))
        blue = self.png("blue", (0, 0, 255, 255))
        with Page(size=(16, 16)) as page:
            self.obj("red-first", red).render()
            self.assertEqual(page.canvas.getpixel((3, 3)), (255, 0, 0, 255))
            self.obj("blue-second", blue).render()
            RenderObject("disabled-without-png").setDisabled().render()
            self.obj("disabled-missing-png", "04_objects/missing.png").setDisabled(True).render()
            self.obj("disabled-red", red).setDisabled().render()
            self.assertEqual(page.canvas.getpixel((3, 3)), (0, 0, 255, 255))
            self.assertEqual([obj.id for obj in page.drawn_objects], ["red-first", "blue-second"])

    def test_setDisabled_is_chainable_and_can_reenable_the_same_object(self) -> None:
        red = self.png("red", (255, 0, 0, 255))
        obj = self.obj("red", red)
        with Page(size=(24, 8)) as page:
            obj.render()
            self.assertIs(obj.setDisabled(), obj)
            self.assertIs(obj.set_position(8, 0).render(), obj)
            self.assertEqual(page.canvas.getpixel((9, 1)), (255, 255, 255, 255))
            self.assertEqual(len(page.drawn_objects), 1)

            self.assertIs(obj.setDisabled(False), obj)
            obj.render()
            self.assertEqual(page.canvas.getpixel((1, 1)), (255, 0, 0, 255))
            self.assertEqual(page.canvas.getpixel((9, 1)), (255, 0, 0, 255))
            self.assertEqual(len(page.drawn_objects), 2)
            self.assertEqual(page.drawn_objects[0].to_metadata()["position"], [0, 0])
            self.assertEqual(page.drawn_objects[1].to_metadata()["position"], [8, 0])

    def test_instances_inherit_disabled_state_and_toggle_independently(self) -> None:
        red = self.png("red", (255, 0, 0, 255))
        original = self.obj("original", red).setDisabled()
        clone = original.instance("clone").set_position(8, 0)
        sibling = original.instance("sibling").set_position(16, 0)
        with Page(size=(24, 8)) as page:
            original.render()
            clone.render()
            sibling.render()
            self.assertEqual(page.drawn_objects, [])

            clone.setDisabled(False).render()
            original.render()
            sibling.render()
            self.assertEqual(page.canvas.getpixel((1, 1)), (255, 255, 255, 255))
            self.assertEqual(page.canvas.getpixel((9, 1)), (255, 0, 0, 255))
            self.assertEqual(page.canvas.getpixel((17, 1)), (255, 255, 255, 255))

            clone.setDisabled().set_position(16, 0).render()
            original.setDisabled(False).render()
            sibling.render()
            self.assertEqual(page.canvas.getpixel((1, 1)), (255, 0, 0, 255))
            self.assertEqual(page.canvas.getpixel((17, 1)), (255, 255, 255, 255))
            self.assertEqual([obj.id for obj in page.drawn_objects], ["clone", "original"])

    def test_instance_and_draw_snapshots_preserve_earlier_pixels(self) -> None:
        path = self.png("cloned", (0, 255, 0, 255))
        original = self.obj("original", path).set_position(2, 2)
        original.set_properties(review={"labels": ["original"]})
        clone = original.instance("clone").set_position(18, 2)
        clone.set_properties(review={"labels": ["clone"]})
        snapshot = clone.to_metadata()
        snapshot["position"][0] = 1000
        snapshot["review"]["labels"].append("external mutation")
        with Page(size=(32, 16)) as page:
            original.render()
            clone.render()
            clone.set_position(1000, 1000)
            self.assertEqual(page.canvas.getpixel((4, 4)), (0, 255, 0, 255))
            self.assertEqual(page.canvas.getpixel((20, 4)), (0, 255, 0, 255))
            self.assertEqual(page.drawn_objects[1].to_metadata()["position"], [18, 2])
        self.assertEqual(original.to_metadata()["review"], {"labels": ["original"]})
        self.assertEqual(clone.to_metadata()["review"], {"labels": ["clone"]})

    def test_instance_scale_and_blur_change_only_its_pixels(self) -> None:
        source = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
        source.paste((0, 0, 0, 255), (2, 2, 8, 14))
        source.paste((255, 255, 255, 255), (8, 2, 14, 14))
        path = "04_objects/contrast.png"
        source.save(self.root / path)
        original_bytes = (self.root / path).read_bytes()
        template = self.obj("template", path)
        defaults = template.to_metadata()
        left = template.instance("left").set_position(2, 2)
        right = template.instance("right").set_position(44, 2)
        before = self.draw([left, right], size=(64, 36))
        left.set_scale(2)
        sharp_scaled = self.draw([left], size=(64, 36))
        self.assertIs(left.set_blur(2), left)
        after = self.draw([left, right], size=(64, 36))
        blurred_left = self.draw([left], size=(64, 36))

        right_bounds = (44, 2, 60, 18)
        self.assertEqual(before.crop(right_bounds).tobytes(), after.crop(right_bounds).tobytes())
        self.assertNotEqual(before.crop((0, 0, 36, 36)).tobytes(), after.crop((0, 0, 36, 36)).tobytes())
        self.assertNotEqual(sharp_scaled.getpixel((16, 14)), blurred_left.getpixel((16, 14)))
        self.assertEqual(sharp_scaled.getchannel("A").tobytes(), blurred_left.getchannel("A").tobytes())
        self.assertEqual(template.to_metadata(), defaults)
        self.assertEqual((self.root / path).read_bytes(), original_bytes)
        fresh = self.obj("fresh", path)
        self.assertEqual(self.draw([fresh], size=source.size).tobytes(), source.tobytes())

    def test_invalid_canon_paths_fail_with_actionable_message(self) -> None:
        for path in ("/tmp/actor.png", "04_objects/../actor.png", "canon/actor.png",
                     "03_composition/../actor.png", "exports/actor.png"):
            with self.subTest(path=path):
                with self.assertRaisesRegex((ValueError, RuntimeError), r"04_objects|relative|\.\."):
                    RenderObject("invalid").set_png(path)

    def test_composition_symlink_escape_is_rejected_at_selection_and_render(self) -> None:
        folder = self.root / "03_composition/storyboard/001"
        folder.mkdir(parents=True)
        outside = self.root / "outside.png"
        Image.new("RGBA", (8, 8), "blue").save(outside)
        target = folder / "P1W1.png"
        target.symlink_to(outside)
        with self.assertRaisesRegex(ValueError, "escapes 03_composition"):
            self.obj("escape", "03_composition/storyboard/001/P1W1.png")
        target.unlink()
        Image.new("RGBA", (8, 8), "red").save(target)
        obj = self.obj("changed-after-selection", "03_composition/storyboard/001/P1W1.png")
        target.unlink()
        target.symlink_to(outside)
        with self.assertRaisesRegex(RuntimeError, "must be inside"):
            self.draw([obj])

    def test_missing_asset_names_the_missing_png(self) -> None:
        missing = self.obj("missing", "04_objects/missing-actor.png")
        with self.assertRaisesRegex((OSError, RuntimeError), r"missing-actor\.png"):
            self.draw([missing])

    def test_object_without_png_fails_before_recording_a_draw(self) -> None:
        with Page(size=(16, 16)) as page:
            before = page.canvas.tobytes()
            with self.assertRaisesRegex((ValueError, RuntimeError), r"PNG|set_png"):
                RenderObject("unset").render()
            self.assertEqual(page.canvas.tobytes(), before)
            self.assertEqual(page.drawn_objects, [])

    def test_effect_metadata_is_inline_and_copied(self) -> None:
        path = self.png("effect", (0, 0, 0, 0))
        obj = self.obj("effect", path)
        effect = {"strength": 2, "creases": [{"radius": 3}]}
        obj.set_properties(effect="corner_crumple", corner_crumple=effect)
        effect["creases"][0]["radius"] = 999
        self.assertEqual(obj.to_metadata()["corner_crumple"]["creases"][0]["radius"], 3)

    def test_corner_crumple_requires_inline_configuration(self) -> None:
        path = self.png("effect", (0, 0, 0, 0))
        obj = self.obj("effect", path).set_properties(effect="corner_crumple")
        with Page(size=(16, 16)) as page:
            original = page.canvas.tobytes()
            with self.assertRaisesRegex(RuntimeError, "requires an inline corner_crumple"):
                obj.render()
            self.assertEqual(page.canvas.tobytes(), original)
            self.assertEqual(page.drawn_objects, [])

    def test_inline_corner_crumple_changes_only_the_clipped_region(self) -> None:
        path = self.png("effect", (0, 0, 0, 0))
        config = {"creases": [{
            "line": [[8, 8], [24, 24]], "center": [16, 16],
            "radius_px": 12, "sigma_px": 3, "displacement_px": 2, "light_px": 30,
        }]}
        with Page(size=(32, 32)) as page:
            page.canvas.paste((100, 100, 100, 255), (0, 0, 32, 32))
            before = page.canvas.copy()
            (self.obj("effect", path).set_properties(effect="corner_crumple", corner_crumple=config)
             .set_clip([8, 8, 24, 24]).render())
            self.assertNotEqual(page.canvas.crop((8, 8, 24, 24)).tobytes(), before.crop((8, 8, 24, 24)).tobytes())
            for y in range(32):
                for x in range(32):
                    if not (8 <= x < 24 and 8 <= y < 24):
                        self.assertEqual(page.canvas.getpixel((x, y)), before.getpixel((x, y)))


if __name__ == "__main__":
    unittest.main()
