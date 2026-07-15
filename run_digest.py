"""Run a small headless Codex research workflow."""

import argparse
import json
import os
import shutil
import subprocess
from datetime import date, timedelta
from pathlib import Path

from jsonschema import validate

from render_digest import render_digest


ROOT = Path(__file__).resolve().parent
DEFAULT_CONFIG = ROOT / "config" / "digest.json"
DEFAULT_OUTPUT_ROOT = ROOT / "outputs"


def find_codex() -> Path:
    """Look for CODEX_BIN, the Windows standalone app, then PATH."""

    if os.environ.get("CODEX_BIN"):
        return Path(os.environ["CODEX_BIN"])

    if os.environ.get("LOCALAPPDATA"):
        standalone = (
            Path(os.environ["LOCALAPPDATA"])
            / "Programs"
            / "OpenAI"
            / "Codex"
            / "bin"
            / "codex.exe"
        )
        if standalone.exists():
            return standalone

    on_path = shutil.which("codex")
    if on_path:
        return Path(on_path)

    raise FileNotFoundError("Codex CLI was not found. Set CODEX_BIN or add codex to PATH.")


def build_command(codex: Path, schema: Path, brief: Path, config: dict) -> list[str]:
    """Build the one command used by the notebook and standalone runner."""

    return [
        str(codex),
        "--search",
        "exec",
        "--model",
        config["model"],
        "-c",
        f'model_reasoning_effort="{config["reasoning_effort"]}"',
        "--ephemeral",
        "--sandbox",
        "read-only",
        "--skip-git-repo-check",
        "--json",
        "--output-schema",
        str(schema),
        "-o",
        str(brief),
        "-",
    ]


def prepare_run(config_path: Path, as_of: date, output_root: Path) -> dict:
    """Load the small config and prepare the dated prompt, paths, and command."""

    config_path = config_path.resolve()
    config = json.loads(config_path.read_text(encoding="utf-8"))
    prompt_path = (config_path.parent / config["prompt_path"]).resolve()
    schema_path = (config_path.parent / config["schema_path"]).resolve()

    window_end = as_of
    window_start = as_of - timedelta(days=config["lookback_days"] - 1)

    prompt = prompt_path.read_text(encoding="utf-8")
    values = {
        "{{TOPIC}}": config["topic"],
        "{{WINDOW_START}}": window_start.isoformat(),
        "{{WINDOW_END}}": window_end.isoformat(),
        "{{MAX_EVENTS}}": str(config["max_events"]),
    }
    for marker, value in values.items():
        prompt = prompt.replace(marker, value)

    output_dir = output_root.resolve()
    brief = output_dir / "brief.json"
    schema = json.loads(schema_path.read_text(encoding="utf-8"))

    return {
        "config": config,
        "schema": schema,
        "prompt": prompt,
        "window_start": window_start.isoformat(),
        "window_end": window_end.isoformat(),
        "output_dir": output_dir,
        "prompt_file": output_dir / "research_prompt.txt",
        "trace_file": output_dir / "run.jsonl",
        "log_file": output_dir / "codex.stderr.log",
        "brief_file": brief,
        "html_file": output_dir / "digest.html",
        "command": build_command(find_codex(), schema_path, brief, config),
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Build an AI data-center news digest.")
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--as-of", type=date.fromisoformat, default=date.today())
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
    parser.add_argument("--dry-run", action="store_true")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    run = prepare_run(args.config, args.as_of, args.output_root)

    if args.dry_run:
        print(f"Window: {run['window_start']} to {run['window_end']}")
        print(subprocess.list2cmdline(run["command"]))
        print(f"Final JSON: {run['brief_file']}")
        return

    run["output_dir"].mkdir(parents=True, exist_ok=True)
    run["brief_file"].unlink(missing_ok=True)
    run["html_file"].unlink(missing_ok=True)
    run["prompt_file"].write_text(run["prompt"], encoding="utf-8")

    with run["trace_file"].open("w", encoding="utf-8") as trace, run[
        "log_file"
    ].open("w", encoding="utf-8") as log:
        subprocess.run(
            run["command"],
            input=run["prompt"],
            cwd=ROOT,
            text=True,
            encoding="utf-8",
            stdout=trace,
            stderr=log,
            shell=False,
            timeout=run["config"]["timeout_seconds"],
            check=True,
        )

    brief = json.loads(run["brief_file"].read_text(encoding="utf-8"))
    validate(instance=brief, schema=run["schema"])
    render_digest(brief, run["html_file"])

    print(f"Brief: {run['brief_file']}")
    print(f"HTML:  {run['html_file']}")


if __name__ == "__main__":
    main()
