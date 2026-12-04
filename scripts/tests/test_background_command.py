"""Background cleanup uses explicit asset paths independently of page settings."""

import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from PIL import Image


REPO = Path(__file__).resolve().parents[2]


class BackgroundCommandTests(unittest.TestCase):
    def test_make_background_cleans_relative_and_absolute_paths(self):
        for absolute in (False, True):
            with self.subTest(absolute=absolute), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                source = root / "04_objects/example/storyboard/pose.png"
                output = root / "exports/pose-clean.png"
                source.parent.mkdir(parents=True)
                original = Image.new("RGBA", (20, 20), (0, 255, 0, 255))
                original.paste((80, 80, 80, 255), (6, 6, 14, 14))
                original.save(source)
                source_bytes = source.read_bytes()
                env = os.environ.copy()
                env.update(
                    PROJECT_ROOT=str(root),
                    BACKGROUND_INPUT_IMAGE=str(source if absolute else source.relative_to(root)),
                    BACKGROUND_OUTPUT_IMAGE=str(output if absolute else output.relative_to(root)),
                )
                result = subprocess.run(
                    ["make", "background"], cwd=REPO, env=env,
                    capture_output=True, text=True,
                )
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                with Image.open(output) as cleaned:
                    self.assertEqual(cleaned.mode, "RGBA")
                    self.assertEqual(cleaned.size, original.size)
                    self.assertEqual(cleaned.getpixel((0, 0)), (0, 0, 0, 0))
                    self.assertEqual(cleaned.getpixel((10, 10)), (80, 80, 80, 255))
                self.assertEqual(source.read_bytes(), source_bytes)


if __name__ == "__main__":
    unittest.main()
