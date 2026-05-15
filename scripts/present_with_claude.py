#!/usr/bin/env python3
# Purpose: Bridge a Codex discovery pack to Claude for read-only follow-up and Markdown output.
# Module:  present-with-claude / scripts

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

DEFAULT_EFFORT = "medium"
DEFAULT_TIMEOUT_SECONDS = 300


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Send a Codex discovery pack to Claude and persist all handoff artifacts.",
    )
    parser.add_argument(
        "--input",
        required=True,
        help="Path to a Markdown discovery pack, or '-' to read from stdin.",
    )
    parser.add_argument(
        "--output",
        help="Optional path for Claude's Markdown output. Defaults to <run-dir>/claude-output.md.",
    )
    parser.add_argument(
        "--base-dir",
        default=os.environ.get("PRESENT_WITH_CLAUDE_BASE_DIR"),
        help="Base directory for run artifacts. Defaults to $TMPDIR/codex-present-with-claude.",
    )
    parser.add_argument(
        "--model",
        default=os.environ.get("PRESENT_WITH_CLAUDE_MODEL"),
        help="Optional Claude model alias or full model name. Omit to use the Claude CLI default model.",
    )
    parser.add_argument(
        "--effort",
        default=os.environ.get("PRESENT_WITH_CLAUDE_EFFORT", DEFAULT_EFFORT),
        choices=("low", "medium", "high", "max"),
        help=f"Claude effort level. Defaults to {DEFAULT_EFFORT!r}.",
    )
    parser.add_argument(
        "--max-budget-usd",
        default=os.environ.get("PRESENT_WITH_CLAUDE_MAX_BUDGET_USD"),
        help="Optional Claude CLI max budget in USD.",
    )
    parser.add_argument(
        "--timeout-seconds",
        type=int,
        default=int(
            os.environ.get(
                "PRESENT_WITH_CLAUDE_TIMEOUT_SECONDS", DEFAULT_TIMEOUT_SECONDS
            )
        ),
        help=f"Claude subprocess timeout. Defaults to {DEFAULT_TIMEOUT_SECONDS}.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Write prompt artifacts and metadata without invoking Claude.",
    )
    return parser.parse_args()


def read_handoff(input_arg: str) -> str:
    if input_arg == "-":
        return sys.stdin.read()

    input_path = Path(input_arg).expanduser()
    return input_path.read_text(encoding="utf-8")


def make_run_dir(base_dir_arg: str | None) -> Path:
    base_dir = Path(base_dir_arg or os.environ.get("TMPDIR", "/tmp")).expanduser()
    if base_dir.name != "codex-present-with-claude":
        base_dir = base_dir / "codex-present-with-claude"

    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    run_dir = base_dir / f"{timestamp}-{os.getpid()}"
    run_dir.mkdir(parents=True, exist_ok=False)
    return run_dir


def build_claude_prompt(handoff: str) -> str:
    return f"""You are Claude receiving a Codex codebase investigation handoff.

Codex has already inspected the repository and produced the discovery pack below. Your task is to turn it into a clear final Markdown explanation for the user. You may perform targeted read-only follow-up exploration of the repository if it helps verify wording, diagrams, or file references.

Rules:
- Treat the discovery pack as the primary source of truth. It is the artifact of a deep investigation.
- If you inspect files or run commands, keep it read-only.
- Do not edit files, write files, install packages, start servers, run tests that mutate state, or run destructive commands.

Presentation:
- Prefer first principle thinking to present. But with right example analogies when they make the explanation easier to understand.
- Prefer using good ascii diagrams when they make architecture, state, or flow easier to understand.
- Preserve file paths, command names, invariants, and caveats precisely. But present in an easy to understand way.
- When talking about key concepts, define them clearly and concisely first.
- Explain this clearly in Markdown.
- Say "Codex found" when you need to attribute Codex's discovery work, or state facts directly.
- Keep the answer easy to understand.
- Return a complete final Markdown answer, not a draft.
- Return only the final Markdown answer, with no wrapper, no preface, no revision notes, and no commentary about this prompt.

Discovery pack:

{handoff.rstrip()}
"""


def build_claude_command(args: argparse.Namespace) -> list[str]:
    command = [
        "claude",
        "--print",
        "--output-format",
        "text",
        "--effort",
        args.effort,
        "--permission-mode",
        "dontAsk",
    ]
    if args.model:
        command.extend(["--model", args.model])
    if args.max_budget_usd:
        command.extend(["--max-budget-usd", str(args.max_budget_usd)])
    return command


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )


def main() -> int:
    args = parse_args()
    started = time.monotonic()
    run_dir = make_run_dir(args.base_dir)
    handoff = read_handoff(args.input)

    handoff_path = run_dir / "handoff.md"
    prompt_path = run_dir / "claude-prompt.md"
    stderr_path = run_dir / "claude-stderr.txt"
    run_json_path = run_dir / "run.json"
    output_path = (
        Path(args.output).expanduser() if args.output else run_dir / "claude-output.md"
    )

    handoff_path.write_text(handoff, encoding="utf-8")
    prompt = build_claude_prompt(handoff)
    prompt_path.write_text(prompt, encoding="utf-8")

    command = build_claude_command(args)
    payload: dict[str, Any] = {
        "ok": False,
        "dry_run": args.dry_run,
        "run_dir": str(run_dir),
        "handoff_path": str(handoff_path),
        "claude_prompt_path": str(prompt_path),
        "claude_output_path": str(output_path),
        "claude_stderr_path": str(stderr_path),
        "run_json_path": str(run_json_path),
        "model": args.model or "claude-cli-default",
        "effort": args.effort,
        "command": command,
        "started_at": datetime.now(timezone.utc).isoformat(),
    }

    if args.dry_run:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text("", encoding="utf-8")
        payload.update(
            {
                "ok": True,
                "returncode": None,
                "elapsed_seconds": round(time.monotonic() - started, 3),
            }
        )
        write_json(run_json_path, payload)
        sys.stdout.write(json.dumps(payload, indent=2, sort_keys=True) + "\n")
        return 0

    if shutil.which("claude") is None:
        stderr_path.write_text(
            "claude executable not found on PATH\n", encoding="utf-8"
        )
        payload.update(
            {
                "error": "claude executable not found on PATH",
                "elapsed_seconds": round(time.monotonic() - started, 3),
            }
        )
        write_json(run_json_path, payload)
        sys.stdout.write(json.dumps(payload, indent=2, sort_keys=True) + "\n")
        return 127

    try:
        completed = subprocess.run(
            command,
            input=prompt,
            text=True,
            capture_output=True,
            timeout=args.timeout_seconds,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        stderr_path.write_text(str(exc), encoding="utf-8")
        payload.update(
            {
                "error": f"claude timed out after {args.timeout_seconds} seconds",
                "elapsed_seconds": round(time.monotonic() - started, 3),
            }
        )
        write_json(run_json_path, payload)
        sys.stdout.write(json.dumps(payload, indent=2, sort_keys=True) + "\n")
        return 124

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(completed.stdout, encoding="utf-8")
    stderr_path.write_text(completed.stderr, encoding="utf-8")
    payload.update(
        {
            "ok": completed.returncode == 0,
            "returncode": completed.returncode,
            "elapsed_seconds": round(time.monotonic() - started, 3),
            "stdout_bytes": len(completed.stdout.encode("utf-8")),
            "stderr_bytes": len(completed.stderr.encode("utf-8")),
        }
    )
    if completed.returncode != 0:
        payload["error"] = "claude returned a non-zero exit status"
        combined_preview = (completed.stdout + "\n" + completed.stderr).strip()
        if combined_preview:
            payload["error_output_preview"] = combined_preview[:500]

    write_json(run_json_path, payload)
    sys.stdout.write(json.dumps(payload, indent=2, sort_keys=True) + "\n")
    return 0 if completed.returncode == 0 else completed.returncode


if __name__ == "__main__":
    raise SystemExit(main())
