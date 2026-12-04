"""Slicer preserves registration, pixel ownership and native sampling limits."""

import json
from pathlib import Path
import subprocess
import tempfile
import unittest

from PIL import Image, ImageDraw

from scripts.slicer import edge_mask, fit_native, seam


REPO = Path(__file__).resolve().parents[2]


class SlicerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.source = self.root / "source.png"
        self.work = self.root / "tiles"
        image = Image.new("RGBA", (48, 36))
        draw = ImageDraw.Draw(image)
        draw.rectangle((2, 3, 22, 20), fill="white")
        draw.rectangle((20, 16, 44, 30), fill=(120, 30, 80, 255))
        draw.line((3, 4, 42, 28), fill="black", width=2)
        image.save(self.source)

    def command(self, *args, success=True):
        result = subprocess.run([str(REPO / ".venv/bin/python"), "scripts/slicer.py", *map(str, args)],
                                cwd=REPO, capture_output=True, text=True)
        self.assertEqual(result.returncode == 0, success, result.stdout + result.stderr)
        return result

    def prepare(self, factor=1):
        self.command("prepare", "--source", self.source, "--work", self.work,
                     "--factor", factor, "--columns", 4, "--rows", 3, "--overlap", 2)
        for path in self.work.glob("*-reference.png"):
            path.with_name(path.name.replace("-reference", "-raw")).write_bytes(path.read_bytes())

    def test_make_entry_and_exact_round_trip_with_transparent_margins(self):
        self.prepare()
        result = subprocess.run(["make", "slicer", f"SLICER_ARGS=assemble --work {self.work}"],
                                cwd=REPO, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        with Image.open(self.work / "assembled.png") as output, Image.open(self.source) as source:
            self.assertEqual(output.size, source.size)
            self.assertEqual(output.tobytes(), source.tobytes())
        report = json.loads((self.work / "assembled.json").read_text())
        self.assertTrue(all(t["silhouette_iou"] == 1 for t in report["tiles"]))
        self.assertEqual(len(report["output_sha256"]), 64)

    def test_too_small_native_result_leaves_no_output(self):
        self.prepare(factor=2)
        result = self.command("assemble", "--work", self.work, success=False)
        self.assertIn("refusing upscale", result.stderr)
        self.assertFalse((self.work / "assembled.png").exists())
        result = self.command("assemble", "--work", self.work, "--alpha", "source", success=False)
        self.assertIn("refusing upscale", result.stderr)

    def test_source_alpha_keeps_white_interiors_and_original_exterior(self):
        image = Image.new("RGBA", (48, 36))
        ImageDraw.Draw(image).rectangle((6, 5, 40, 30), fill="white")
        image.save(self.source)
        self.prepare()
        # Simulate native pencil responses that accidentally erase white fill.
        for raw_path in self.work.glob("*-raw.png"):
            with Image.open(raw_path) as reference:
                raw = Image.new("RGBA", reference.size)
            ImageDraw.Draw(raw).line((0, 2, raw.width-1, 2), fill="black", width=1)
            raw.save(raw_path)
        self.command("assemble", "--work", self.work, "--alpha", "source")
        with Image.open(self.work/"assembled.png") as output, Image.open(self.source) as source:
            self.assertEqual(output.getchannel("A").tobytes(), source.getchannel("A").tobytes())
            self.assertEqual(output.getpixel((20, 20)), (255, 255, 255, 255))
            self.assertEqual(output.getpixel((0, 0)), (0, 0, 0, 0))
        report = json.loads((self.work/"assembled.json").read_text())
        self.assertEqual(report["alpha"], "source")
        self.assertTrue(any(t["generated_silhouette_iou"] < .5 for t in report["tiles"]))

    def test_source_fill_retains_native_overshoots_and_fills_erased_interiors(self):
        image = Image.new("RGBA", (48, 36))
        ImageDraw.Draw(image).rectangle((6, 5, 40, 30), fill="white")
        image.save(self.source)
        self.command("prepare", "--source", self.source, "--work", self.work,
                     "--factor", 1, "--columns", 1, "--rows", 1, "--overlap", 4)
        reference = Image.open(self.work/"r1c1-reference.png")
        raw = Image.new("RGBA", reference.size)
        ImageDraw.Draw(raw).line((1, 4, raw.width-2, 4), fill="black")
        raw.save(self.work/"r1c1-raw.png")
        self.command("assemble", "--work", self.work, "--alpha", "source-fill")
        with Image.open(self.work/"assembled.png") as result:
            self.assertEqual(result.getpixel((3, 5)), (0, 0, 0, 255))
            self.assertEqual(result.getpixel((20, 20)), (255, 255, 255, 255))
            self.assertEqual(result.getpixel((0, 0)), (0, 0, 0, 0))

    def test_changed_source_and_missing_tile_are_rejected(self):
        self.prepare()
        raw = next(self.work.glob("*-raw.png"))
        raw.unlink()
        self.command("assemble", "--work", self.work, success=False)
        Image.new("RGBA", (48, 36), "red").save(self.source)
        result = self.command("assemble", "--work", self.work, success=False)
        self.assertIn("Source changed", result.stderr)

    def test_uniform_downsample_and_padding(self):
        patch, record = fit_native(Image.new("RGBA", (25, 20), "white"), (10, 10))
        self.assertEqual(record["fitted_size"], [10, 8])
        self.assertEqual(patch.getchannel("A").getbbox(), (0, 1, 10, 9))
        with self.assertRaises(ValueError):
            fit_native(Image.new("RGBA", (8, 20)), (10, 10))

    def test_minimum_error_seam_and_four_side_ownership(self):
        old = Image.new("RGBA", (9, 12), "black")
        new = Image.new("RGBA", old.size, "white")
        ImageDraw.Draw(new).line((2, 0, 2, 11), fill="black")
        mask = seam(old, new)
        for y in range(12):
            self.assertEqual(mask.getpixel((1, y)), 0)
            self.assertEqual(mask.getpixel((2, y)), 255)
        a = Image.new("RGBA", (20, 20), "black")
        b = Image.new("RGBA", (20, 20), "white")
        mask = edge_mask(a, b, (6, 6, 6, 6))
        for point in [(0, 10), (19, 10), (10, 0), (10, 19)]:
            self.assertEqual(mask.getpixel(point), 0, point)
        self.assertEqual(mask.getpixel((10, 10)), 255)

    def test_repair_preserves_canvas_outside_box_and_edge_ring(self):
        base = self.root / "base.png"
        patch = self.root / "patch.png"
        output = self.root / "repaired.png"
        Image.new("RGBA", (40, 40), "white").save(base)
        Image.new("RGBA", (40, 40), "black").save(patch)
        self.command("repair", "--input", base, "--image", patch, "--output", output,
                     "--box", 10, 10, 30, 30, "--band", 5)
        with Image.open(output) as result:
            self.assertEqual(result.getpixel((20, 20)), (0, 0, 0, 255))
            for point in [(0, 0), (9, 20), (10, 20), (29, 20), (20, 10), (20, 29), (30, 20)]:
                self.assertEqual(result.getpixel(point), (255, 255, 255, 255))
        before = output.read_bytes()
        self.command("repair", "--input", base, "--image", patch, "--output", output,
                     "--box", 10, 10, 30, 30, "--band", 5, success=False)
        self.assertEqual(output.read_bytes(), before)

    def test_white_repair_cannot_fill_transparent_exterior(self):
        patch = self.root / "patch.png"
        Image.new("RGBA", (100, 100), "white").save(patch)
        result = self.command("repair", "--input", self.source, "--image", patch,
                              "--output", self.root / "result.png", "--box", 0, 0, 20, 20,
                              "--band", 4, "--alpha", "white", success=False)
        self.assertIn("opaque subject", result.stderr)


if __name__ == "__main__":
    unittest.main()
