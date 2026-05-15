---
name: present-with-claude
description: Use this skill only when the user explicitly asks to present, explain, diagram, or polish Codex's codebase discovery with Claude, especially prompts containing "$present-with-claude", "@present-with-claude", "present with Claude", "explain with Claude", or "Claude as presentation layer" or simply "explain clearly". Codex must do the primary investigation, then Claude may do read-only follow-up polished presentation and produce the final explanation with clear Markdown and ASCII diagrams.
---

# Present With Claude

Use this skill when the user wants Codex to investigate a codebase question, then hand the finished discovery to Claude for final explanation and ASCII diagrams.

The division of labor is the core invariant:

- Codex owns the primary exploration, evidence, codebase judgment, and handoff quality.
- Claude receives Codex's discovery pack and may do read-only follow-up exploration before producing the final Markdown answer.
- Claude's successful output is the final answer, not a draft. Codex should copy it verbatim, or with just minor adjustments on some terms if Claude is making minor errors.
- Claude owns the presentation layer, especially ASCII diagrams. Codex must not redraw, simplify, compress, or replace Claude's diagrams. Preserve them verbatim unless a diagram contains a major evidence contradiction or safety issue.

## Workflow

1. Remove the trigger phrase from the user request and deeply investigate the real question normally.
2. Use repository tools as needed. Read code, docs, tests, and command output yourself before handing off.
3. Build a concise discovery pack for Claude. Include enough evidence for Claude to explain the answer and enough context for targeted read-only follow-up:

```markdown
# Codex Discovery Pack

## Original user request

<the user's question after removing the trigger phrase>

## Audience and goal

<what the user is trying to understand or decide>

## Executive answer

<Codex's direct answer in 3-8 bullets>

## Evidence

- `<file-or-command>`: <important fact>
- `<file-or-command>`: <important fact>

## Important mechanics

<the main flow, state machine, call graph, or behavior to explain>

## Caveats

<uncertainties, unverified assumptions, edge cases, or things not checked>
```

4. Send the discovery pack to Claude through the bundled script:

```bash
python3 scripts/present_with_claude.py --input -
```

Paste the discovery pack to stdin. The script writes a JSON result that includes `claude_output_path`.

5. Read `claude_output_path` and return that Markdown verbatim as the entire final response. Do not prepend commentary, append notes, summarize it, shorten it, polish it, call it a draft, or rerun Claude merely because the output is long or has a wording/style preference. Preserve Claude's ASCII diagrams exactly; if minor terminology fixes are necessary, make the smallest localized text edit possible without changing diagram structure, spacing, or expressive layout.
6. If the Claude call fails, the output file is empty, or the output contains an obvious safety issue or major evidence contradiction, do not silently rewrite Claude's answer. Tell the user briefly what happened, then either provide the Codex discovery answer yourself or rerun with a corrected discovery pack and include the temporary run directory for inspection.

## Script Notes

The bridge script stores each run under `$TMPDIR/codex-present-with-claude/<run-id>/` by default. On macOS this is usually a path under `/var/folders/.../T/`; if `$TMPDIR` is unset, it falls back to `/tmp/codex-present-with-claude/<run-id>/`.

- `handoff.md`: the discovery pack sent by Codex
- `claude-prompt.md`: the exact prompt sent to Claude
- `claude-output.md`: Claude's final Markdown
- `claude-stderr.txt`: Claude CLI stderr
- `run.json`: command, timing, paths, and status

Useful options:

```bash
# Build files without calling Claude.
python3 scripts/present_with_claude.py --dry-run --input handoff.md

# Use another model, effort, or budget.
python3 scripts/present_with_claude.py --model opus --effort medium --max-budget-usd 1.50 --input handoff.md
```

Environment variables:

- `PRESENT_WITH_CLAUDE_MODEL`: optional Claude model alias; unset uses the Claude CLI default model
- `PRESENT_WITH_CLAUDE_EFFORT`: Claude effort level, default `medium`
- `PRESENT_WITH_CLAUDE_MAX_BUDGET_USD`: optional Claude CLI budget
- `PRESENT_WITH_CLAUDE_TIMEOUT_SECONDS`: subprocess timeout, default `300`
- `PRESENT_WITH_CLAUDE_BASE_DIR`: base directory for run artifacts

## Guardrails

- Do not send secrets, tokens, private keys, or unnecessary `.env` content to Claude.
- Prefer file references and summarized command output over raw long transcripts.
- Keep the discovery pack below roughly 12,000 words unless the user explicitly asks for a fuller transcript.
- Claude may use its normal tools for read-only follow-up exploration. It must not edit files, run destructive commands, install dependencies, start servers, or mutate repository state.
- Run artifacts live under `$TMPDIR` by default, so use `run_dir` from the script's JSON output when locating a specific run.
- Do not critique or rerun Claude's output for length, verbosity, tone, diagram style, or minor wording preferences. The point of this skill is to let Claude own the presentation layer.
- Do not replace Claude's ASCII diagrams with Codex-authored diagrams, condensed diagrams, prose summaries, or tables. Claude's diagramming is an intended capability of this skill; the default action is to copy those diagrams exactly.
- If response-size pressure makes a verbatim answer difficult, preserve Claude's diagrams first and trim only surrounding prose when absolutely necessary. If preserving the diagrams would still be impossible, tell the user briefly and provide the `claude_output_path` instead of silently rewriting the diagrams.
- If Claude's output has a serious correctness or safety problem, do not quietly edit it. Either rerun Claude with a corrected discovery pack or tell the user what went wrong.
