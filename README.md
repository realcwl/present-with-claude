# present-with-claude

A skill that lets [Codex](https://openai.com/index/introducing-codex/) (or any code-investigation agent) hand off its codebase discoveries to [Claude](https://claude.ai) for polished final presentation with clear Markdown and ASCII diagrams.

## Why

Code-investigation agents are great at finding things in a codebase but their explanations can be dense and hard to follow. Claude excels at clear, structured explanations with good ASCII diagrams. This skill bridges the two: **Codex investigates, Claude presents**.

```
┌─────────────────┐     discovery pack     ┌─────────────────┐
│                  │ ───────────────────▶   │                  │
│   Codex (or any  │                        │   Claude CLI     │
│   investigation  │   ◀───────────────── │   (read-only     │
│   agent)         │   polished Markdown    │    follow-up +   │
│                  │   + ASCII diagrams     │    presentation) │
└─────────────────┘                        └─────────────────┘
```

## Prerequisites

- **Python 3.8+**
- **[Claude CLI](https://docs.anthropic.com/en/docs/claude-code)** installed and authenticated (`claude` on your `PATH`)

## Quick Start

### 1. Install the skill

Copy the skill into your project's `.skills/` directory (or wherever your agent looks for skills):

```bash
# Clone this repo
git clone https://github.com/realcwl/present-with-claude.git

# Copy into your project
cp -r present-with-claude/.skills-package/present-with-claude your-project/.skills/present-with-claude
```

Or simply copy the files manually — there are no build steps or dependencies beyond Python 3 and the Claude CLI.

### 2. Use with Codex

Add any of these trigger phrases to your prompt:

- `$present-with-claude`
- `@present-with-claude`
- `"present with Claude"`
- `"explain with Claude"`
- `"Claude as presentation layer"`
- `"explain clearly"`

Example:

```
Explain how the authentication middleware works @present-with-claude
```

Codex will investigate your codebase, build a discovery pack, call Claude through the bridge script, and return Claude's polished Markdown explanation.

### 3. Use the bridge script directly

You can also use the bridge script standalone:

```bash
# Pipe a discovery pack from stdin
echo "# My Discovery Pack\n\n## Findings\n- Found X in file Y" | python3 scripts/present_with_claude.py --input -

# Or from a file
python3 scripts/present_with_claude.py --input my-discovery.md

# Dry run (creates artifacts without calling Claude)
python3 scripts/present_with_claude.py --dry-run --input my-discovery.md

# Custom model and budget
python3 scripts/present_with_claude.py --model opus --effort high --max-budget-usd 2.00 --input my-discovery.md
```

## How It Works

### Division of Labor

| Role | Responsibility |
|------|----------------|
| **Codex** (investigation agent) | Primary codebase exploration, evidence gathering, judgment |
| **Claude** (presentation layer) | Read-only follow-up, final Markdown output, ASCII diagrams |

### Workflow

1. Codex investigates the user's question using its normal tools
2. Codex builds a structured **discovery pack** with evidence and caveats
3. The bridge script sends the discovery pack to Claude CLI
4. Claude does optional read-only follow-up, then produces the final Markdown
5. Codex returns Claude's output verbatim to the user

### Discovery Pack Format

```markdown
# Codex Discovery Pack

## Original user request
<the user's question>

## Audience and goal
<what the user is trying to understand>

## Executive answer
<3-8 bullet summary>

## Evidence
- `<file-or-command>`: <fact>

## Important mechanics
<flow, state machine, call graph>

## Caveats
<uncertainties, edge cases>
```

## Run Artifacts

Each invocation creates a run directory under `$TMPDIR/codex-present-with-claude/<run-id>/`:

| File | Description |
|------|-------------|
| `handoff.md` | The discovery pack sent by Codex |
| `claude-prompt.md` | The exact prompt sent to Claude |
| `claude-output.md` | Claude's final Markdown |
| `claude-stderr.txt` | Claude CLI stderr |
| `run.json` | Command, timing, paths, and status |

## Configuration

### Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `PRESENT_WITH_CLAUDE_MODEL` | Claude CLI default | Model alias or full name |
| `PRESENT_WITH_CLAUDE_EFFORT` | `medium` | Effort level: `low`, `medium`, `high`, `max` |
| `PRESENT_WITH_CLAUDE_MAX_BUDGET_USD` | unset | Max budget for Claude CLI |
| `PRESENT_WITH_CLAUDE_TIMEOUT_SECONDS` | `300` | Subprocess timeout |
| `PRESENT_WITH_CLAUDE_BASE_DIR` | `$TMPDIR` | Base directory for run artifacts |

### CLI Options

```
--input PATH       Path to discovery pack, or '-' for stdin (required)
--output PATH      Custom output path (default: <run-dir>/claude-output.md)
--base-dir PATH    Base directory for artifacts
--model MODEL      Claude model alias
--effort LEVEL     low | medium | high | max
--max-budget-usd N Claude CLI budget limit
--timeout-seconds N Subprocess timeout
--dry-run          Create artifacts without calling Claude
```

## Guardrails

- **No secrets**: Do not send tokens, private keys, or `.env` content to Claude
- **Read-only**: Claude must not edit files, install packages, or mutate state
- **Size limit**: Keep discovery packs under ~12,000 words
- **Diagram preservation**: Codex must not redraw or simplify Claude's ASCII diagrams
- **No silent rewrites**: If Claude's output has issues, tell the user — don't silently edit

## File Structure

```
present-with-claude/
├── README.md              # This file
├── SKILL.md               # Skill definition (for agent consumption)
├── LICENSE                 # MIT License
├── scripts/
│   └── present_with_claude.py  # Bridge script
├── evals/
│   └── evals.json         # Evaluation test cases
└── agents/
    └── openai.yaml        # OpenAI Codex agent config
```

## License

MIT
