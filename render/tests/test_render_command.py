"""Run the render wrapper with isolated defaults and the system Bash."""

from __future__ import annotations

import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[2]


class RenderCommandTests(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory(prefix="render-command-")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve() / "fixture repo"
        for directory in ("scripts", "artifacts", ".venv/bin", "caller"):
            (self.root / directory).mkdir(parents=True)
        self.wrapper = self.root / "scripts/render.sh"
        shutil.copyfile(REPO_ROOT / "scripts/render.sh", self.wrapper)
        self.saved = {
            "RENDER_SOURCE": "render",
            "RENDER_OUTPUT": "print-saved",
            "RENDER_PAGE": "page3",
            "PAGE_WIDTH_MM": "148",
            "PAGE_HEIGHT_MM": "210",
            "DPI": "300",
            "BLEED": "false",
            "UNRELATED_CONFIG": "saved-default",
        }
        env_text = "".join(f"{key}={value}\n" for key, value in self.saved.items())
        env_text += "DUMMY_PRIVATE_VALUE=private-sentinel-not-for-output\n"
        (self.root / "artifacts/.env").write_text(env_text, encoding="utf-8")
        python = self.root / ".venv/bin/python"
        python.write_text(
            "#!/bin/sh\n"
            'if [ "${1-}" = "-c" ]; then exit 0; fi\n'
            'if [ "$#" -ne 2 ] || [ "$1" != "-m" ] || [ "$2" != "orchestrator.render" ]; then\n'
            '  printf "%s\\n" "Unexpected renderer invocation" >&2; exit 9\n'
            "fi\n"
            + "".join(
                f"printf '%s=%s\\n' '{key}' \"${{{key}-}}\"\n"
                for key in self.saved
            )
            + 'printf "CWD=%s\\n" "$PWD"\n',
            encoding="utf-8",
        )
        python.chmod(0o755)

    def run_wrapper(self, overrides: dict[str, str] | None = None) -> dict[str, str]:
        result = subprocess.run(
            ["/bin/bash", str(self.wrapper)],
            cwd=self.root / "caller",
            env={"PATH": "/usr/bin:/bin", **(overrides or {})},
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, "")
        self.assertNotIn("private-sentinel-not-for-output", result.stdout)
        return dict(line.split("=", 1) for line in result.stdout.splitlines())

    def test_no_overrides_loads_saved_defaults_and_changes_to_repo_root(self) -> None:
        # Bash 3.2 with nounset must also accept an empty override array.
        actual = self.run_wrapper()

        self.assertEqual(actual, {**self.saved, "CWD": str(self.root)})

    def test_explicit_render_overrides_win_without_preserving_unrelated_values(self) -> None:
        overrides = {
            "RENDER_PAGE": "page8",
            "RENDER_OUTPUT": "exports/print preview",
            "RENDER_SOURCE": "custom-render",
            "UNRELATED_CONFIG": "caller-value-must-not-win",
        }

        actual = self.run_wrapper(overrides)

        expected = {**self.saved, **overrides, "CWD": str(self.root)}
        expected["UNRELATED_CONFIG"] = self.saved["UNRELATED_CONFIG"]
        self.assertEqual(actual, expected)


if __name__ == "__main__":
    unittest.main()
