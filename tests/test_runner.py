import json
import os
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch

from jsonschema import validate

from run_digest import DEFAULT_CONFIG, build_command, prepare_run


ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests" / "fixtures" / "sample_brief.json"
SCHEMA = ROOT / "schemas" / "evidence_brief.schema.json"


class RunnerTests(unittest.TestCase):
    def test_command_uses_search_gpt_56_sol_and_medium_reasoning(self) -> None:
        config = json.loads(DEFAULT_CONFIG.read_text(encoding="utf-8"))
        command = build_command(Path("codex"), Path("schema.json"), Path("brief.json"), config)

        self.assertLess(command.index("--search"), command.index("exec"))
        self.assertEqual(command[command.index("--model") + 1], "gpt-5.6-sol")
        self.assertIn('model_reasoning_effort="medium"', command)
        self.assertEqual(command[-1], "-")

    def test_prepare_run_is_side_effect_free(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            output_root = Path(temporary_directory) / "outputs"
            with patch.dict(os.environ, {"CODEX_BIN": sys.executable}):
                run = prepare_run(DEFAULT_CONFIG, date(2026, 7, 12), output_root)

            self.assertEqual(run["window_start"], "2026-06-13")
            self.assertEqual(run["window_end"], "2026-07-12")
            self.assertFalse(run["output_dir"].exists())
            self.assertEqual(run["brief_file"], output_root.resolve() / "brief.json")

    def test_fixture_matches_the_output_schema(self) -> None:
        fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))
        schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
        validate(instance=fixture, schema=schema)


if __name__ == "__main__":
    unittest.main()
