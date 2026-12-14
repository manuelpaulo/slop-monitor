# slop-monitor

[![ci](https://github.com/manuelpaulo/slop-monitor/actions/workflows/ci.yml/badge.svg)](https://github.com/manuelpaulo/slop-monitor/actions/workflows/ci.yml)
[![arXiv](https://img.shields.io/badge/arXiv-2612.01914-b31b1b.svg)](https://arxiv.org/abs/2612.01914)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

**Long coding sessions pile up slop. Clean up when the diff grows, not once at the end.**

## In plain words

**The problem.** On long jobs, AI coding assistants leave mess behind: code
that is never used, the same helper written twice, structures nobody needs.
People call it "slop".

**Why it matters.** The mess piles up and makes the code harder to read and
change later. The paper found that one cleanup at the end barely helps, while
cleaning up during the work, when the amount of new code grows, helps most.

**What this repo does.** It watches how much code Claude Code has added in
the session. Every 150 new lines or so, it asks the assistant to pause, tidy
up what it just wrote without changing what it does, run the tests, and
carry on.

**What we saw.** Building a small app, Claude Haiku was asked to clean up
three times, and each time it found and removed real mess (a duplicated
helper, needless code). This shows it working; we did not measure how much
mess it saves overall.

**Who it is for.** People who give Claude Code long building tasks. It
measures size, not quality, so it is a nudge, not a code review.

## For developers

Over long tasks, coding agents leave dead code, unused imports, duplicated
helpers and abstractions nobody needs. *Evaluating Code Slop in Long-Horizon
Coding Agents* (Gandhi, Agarwal, Kotalwar and Naik,
[arXiv:2612.01914](https://arxiv.org/abs/2612.01914)) compared cleanup
policies over 2,268 runs:

- one cleanup pass at the end barely reduced slop;
- cleaning up on a fixed schedule helped, but cost a lot;
- cleaning up when a **monitor** decided it was time gave the largest reduction
  on all three slop metrics, at about 25% less cost than the strongest fixed
  schedule.

The paper published no code. This repository is a simple monitor of that kind
for Claude Code, plus a portable skill for other agents:

- a `PostToolUse` hook that, after each edit, measures the lines added to
  source files since the session started (working tree against the starting
  commit, new files included, docs and data files ignored);
- when the growth since the last cleanup passes **150 lines**, it tells the
  agent to stop and clean up what it wrote in this session without changing
  behaviour (dead code, duplicates, needless abstractions), run the tests and
  continue;
- at most 3 cleanups per session.

The paper's monitor is a model that reads the code; this one only watches the
size of the diff, which is free and needs no extra model call.

## Install

Claude Code:

```text
/plugin marketplace add manuelpaulo/slop-monitor
/plugin install slop-monitor@slop-monitor
```

Any agent that reads skills:

```bash
npx skills add manuelpaulo/slop-monitor
```

| Variable | Default | |
| --- | --- | --- |
| `SLOP_MONITOR_LINES` | 150 | lines added between cleanups |
| `SLOP_MONITOR_MAX` | 3 | cleanups per session |
| `SLOP_MONITOR_DISABLE` | | `1` turns it off |

State lives in `.slop-monitor/` in the project, with its own `.gitignore`.
The hook needs git and does nothing outside a repository.

## A real run

Claude Haiku 5.5 in `claude -p`, with the threshold lowered to 60 lines, asked
to build a command-line todo app with add, list, done, remove, search,
priorities, due dates, CSV/Markdown export and CSV import, plus tests. The
monitor fired three times. Each time Haiku stopped and cleaned up what it had
just written, in its own words:

> The slop check flagged a few things in what I just wrote. The `rm` alias
> hack and the separate `COMMANDS` dict are unnecessary: `set_defaults` can
> carry the handler directly.

> The slop check caught a few things in the test file too: a garbled
> expression in the CSV assertion, a duplicated `run_cli` helper, and an
> inline import.

That run also found a bug in the monitor: compiled `__pycache__` files were
counted as added lines. Fixed in 0.1.0, with a test. The run hit its $0.60
budget cap before it finished. This shows the mechanism working; it is not a
measurement of how much slop it saves.

## Credit

The finding and the policy comparison are from the paper. Cite it:

```bibtex
@article{gandhi2026slop,
  title   = {Evaluating Code Slop in Long-Horizon Coding Agents},
  author  = {Gandhi, Shubham and Agarwal, Shyam and Kotalwar, Nachiket and Naik, Atharva},
  journal = {arXiv preprint arXiv:2612.01914},
  year    = {2026}
}
```

Not affiliated with the authors. MIT licence.
