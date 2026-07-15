# Headless Codex digest

This minimal demo inserts Codex CLI into a small programmatic workflow:

```text
live web research -> structured JSON -> deterministic HTML timeline
```

The example tracks recent AI data-center infrastructure developments. Change
`config/digest.json` to reuse the pattern for another topic.

## Setup

```powershell
cd D:\posts\codex_CLI
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

The runner uses the current Codex login. Check it with:

```powershell
codex login status
```

## Notebook

```powershell
.\.venv\Scripts\python.exe -m jupyter lab codex_headless_digest.ipynb
```

The notebook shows the shell invocation and executes the same argument list
through Python `subprocess`.

## Standalone runner

Preview the command without calling Codex:

```powershell
.\.venv\Scripts\python.exe run_digest.py --dry-run
```

Run the workflow for today or a fixed date:

```powershell
.\.venv\Scripts\python.exe run_digest.py
.\.venv\Scripts\python.exe run_digest.py --as-of 2026-07-12
```

Each run overwrites the same small output surface:

```text
outputs/
  research_prompt.txt
  run.jsonl
  codex.stderr.log
  brief.json
  digest.html
```

`run.jsonl` is retained so the notebook and article can inspect headless execution
events, tool activity, errors, and token usage. `codex.stderr.log` remains a local
diagnostic file and is ignored by Git. A scheduler, Task Scheduler, or CI job can
invoke `run_digest.py` periodically.
