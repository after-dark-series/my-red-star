"""Generation stores the stage-04 composition PNG and its separate API audit."""

import base64
from contextlib import redirect_stdout
from io import BytesIO, StringIO
import json
import os
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from PIL import Image
import yaml

import importlib.util
import sys
spec = importlib.util.spec_from_file_location(
    "graphic_novel_image_generator", Path(__file__).resolve().parents[1] / "images.py")
generator = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = generator
spec.loader.exec_module(generator)


class OpenAIOutputTests(unittest.TestCase):
    def test_client_import_uses_sdk_without_shadowing_local_generator(self):
        script_dir = Path(generator.__file__).resolve().parent
        with patch.object(sys, "path", [str(script_dir), *sys.path]):
            original_path = list(sys.path)
            client_class = generator.import_openai_client()
            self.assertEqual(sys.path, original_path)
        sdk_path = Path(sys.modules["openai"].__file__).resolve()
        self.assertFalse(sdk_path.is_relative_to(script_dir))
        with client_class(api_key="test-only-not-sent") as client:
            self.assertTrue(callable(client.images.generate))

    def test_generation_saves_fitted_png_and_response_audit(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            manifest = root / "03_windows/001/P1W1.yaml"
            manifest.parent.mkdir(parents=True)
            manifest.write_text(yaml.safe_dump({"P1W1": {
                "Output": "/my-red-star/03_composition/storyboard/001/P1W1.png",
                "Window": {"Type": "S", "Anchor": "top_left", "Clip": [0, 0, 64, 48],
                           "Position": {"X": 0, "Y": 0},
                           "Size": {"Width": 64, "Height": 48}},
                "Objects": [{"Name": "Water", "Description": "Calm gray water.",
                             "Box": {"X": 0, "Y": 0, "Width": 64, "Height": 48}}],
                "Composition": ["Water fills the scene."],
            }}))
            raw = BytesIO()
            Image.new("RGB", (128, 96), (90, 90, 90)).save(raw, format="PNG")
            client = Mock()
            client.images.generate.return_value = SimpleNamespace(data=[SimpleNamespace(
                b64_json=base64.b64encode(raw.getvalue()).decode("ascii")
            )])
            env = {"OPENAI_PAGE": "1", "OPENAI_WINDOW": "1",
                   "OPENAI_API_KEY": "test-only", "OPENAI_IMAGE_MODEL": "test-model"}
            with patch.object(generator, "ROOT", root), patch.dict(os.environ, env, clear=True), \
                 patch.object(generator, "import_openai_client", return_value=Mock(return_value=client)), \
                 redirect_stdout(StringIO()):
                generator.main([])
            output = root / "03_composition/storyboard/001/P1W1.png"
            with Image.open(output) as png:
                self.assertEqual(png.size, (128, 96))
                self.assertEqual(png.mode, "RGBA")
                self.assertEqual(png.getpixel((32, 24)), (90, 90, 90, 255))
            self.assertEqual(list(output.parent.iterdir()), [output])
            audit = json.loads((root / "cache/openai/P1W1/storyboard/P1W1.response.json").read_text())
            self.assertEqual(audit["output_png"], str(output.relative_to(root)))
            self.assertEqual(audit["output_png_sha256"], generator.sha256_file(output))
            self.assertEqual((root / audit["raw_response"]).read_bytes(), raw.getvalue())
            client.images.generate.assert_called_once()
            usage=json.loads((root/'orchestrator/usage.json').read_text())
            self.assertEqual(sum(m['calls'] for m in usage['months'].values()),1)

    def test_dry_run_selects_both_pages_of_each_spread_without_node(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            for page, spread in ((1, "001"), (2, "002_003"), (3, "002_003"),
                                 (6, "006_007"), (7, "006_007"), (100, "100_101")):
                with self.subTest(page=page):
                    entry = f"P{page}W2"
                    manifest = root / "03_windows" / spread / f"{entry}.yaml"
                    manifest.parent.mkdir(parents=True, exist_ok=True)
                    source = root / "04_objects/water/storyboard/reference.png"
                    source.parent.mkdir(parents=True, exist_ok=True)
                    Image.new("RGBA", (64, 48), "white").save(source)
                    manifest.write_text(yaml.safe_dump({entry: {
                        "Output": f"/my-red-star/03_composition/storyboard/{spread}/{entry}.png",
                        "Window": {"Type": "S", "Anchor": "top_left", "Clip": [0, 0, 64, 48],
                                   "Position": {"X": 0, "Y": 0},
                                   "Size": {"Width": 64, "Height": 48}},
                        "Objects": [{"Name": "Water", "Description": "Calm gray water.",
                                     "Source": "/my-red-star/04_objects/water/storyboard/reference.png",
                                     "Box": {"X": 0, "Y": 0, "Width": 64, "Height": 48}}],
                        "Composition": ["Water fills the scene."],
                    }}))
                    env = {"OPENAI_PAGE": str(page), "OPENAI_WINDOW": "2"}
                    with patch.object(generator, "ROOT", root), patch.dict(os.environ, env, clear=True), \
                         patch.object(generator, "import_openai_client") as client_import, \
                         redirect_stdout(StringIO()):
                        generator.main(["--dry-run"])
                    client_import.assert_not_called()
                    request = json.loads((root / f"cache/openai/{entry}/storyboard/{entry}.request.json").read_text())
                    self.assertEqual(request["manifest"], str(manifest.relative_to(root)))
                    self.assertFalse((root / f"03_composition/storyboard/{spread}/{entry}.png").exists())

    def test_missing_manifest_and_yml_report_new_pipeline_path(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(generator, "ROOT", Path(tmp)):
            expected = Path(tmp) / "03_windows/006_007/P6W3.yaml"
            with self.assertRaisesRegex(generator.AppError, "03_windows/006_007/P6W3.yaml"):
                generator.window_manifest_path(6, 3)
            expected.parent.mkdir(parents=True)
            expected.with_suffix(".yml").write_text("{}")
            with self.assertRaisesRegex(generator.AppError, r"must use the \.yaml extension"):
                generator.window_manifest_path(6, 3)


if __name__ == "__main__":
    unittest.main()
