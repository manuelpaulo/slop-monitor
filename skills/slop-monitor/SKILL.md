---
name: slop-monitor
description: "Keep long coding sessions from piling up slop (dead code, duplicated helpers, needless abstractions). Use during long multi-step coding tasks: after every ~150 added lines, stop and clean up what you wrote before continuing. Based on \"Evaluating Code Slop in Long-Horizon Coding Agents\" (arXiv:2612.01914)."
---

# slop-monitor

Over long tasks, coding agents leave behind dead code, unused imports,
duplicated helpers and abstractions nobody needs. In a study of 2,268 runs, a
single cleanup at the end barely helped; cleaning up when a monitor saw the
code grow gave the largest reduction, at about 25% less cost than cleaning up
on a fixed schedule.

## What to do

During a long task, check how much you have added (`git diff --stat`). Each
time it grows by about 150 lines since your last cleanup, stop and clean up
what you wrote in this session, without changing behaviour:

- remove dead code, unused imports and variables, debugging output and
  commented-out code;
- merge duplicated logic and helpers that do the same thing;
- remove abstractions, options and error handling the task does not need;
- keep the change as small as the task allows.

Run the tests, then continue. Do not clean up code you did not write in this
session.
