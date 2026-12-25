# Operator's-Path Benchmark

Version 1.0. Tasks for AI agents that program an industrial robot the way an operator does.

The agent works on the operator's screen of the robot controller **HexaStudio Desktop**: it presses the
operator's buttons and reads the operator's fields through the command-line tool `HexaStudioCli`. It builds
the program in the editor, checks it, runs it and saves it. Every interlock of the screen applies to it. A
grader then runs the saved program again on a digital twin of the robot and judges what the robot did.

The benchmark belongs to the paper [*An Agent-Ready Industrial Robot Controller: Programming Robots with AI
Agents on the Operator's Path*](../agent-ready-robot-controller.pdf), DOI [10.5281/zenodo.25635467](https://doi.org/10.5281/zenodo.25635467).

## What is in it

| Part | What it is |
| :--- | :--- |
| `tasks/<ID>/` | a task: `task.json` (its data), `TASK.md` and `cell.png` (the sheet and the drawing the agent gets, written from the data), `start/` (a program to edit or to correct) |
| `STANDARD.md` | the task sheet standard: its ten sections, units, frames and angles |
| `CHECKS.md` | every criterion of every task, how the grader checks it, in which scenario, and which broken program proves the check |
| `ROBOT.md` | the robot's data sheet that every agent gets |
| `run_task.py` | one run: a fresh controller, the agent's workspace, the grading |
| `agent_cli.py` | the conditions: which feedback the agent sees |
| `grader/` | the grader, the benchmark's own solutions and the reference programs |
| `selftest.py` | the benchmark checks itself: every solution passes, every broken program fails exactly its criteria |
| `sheet/` | the tool that writes `TASK.md`, `cell.png`, `ROBOT.md` and `CHECKS.md` from the data |
| `product/` | the controller configuration and the program library that the benchmark pins |

## Tasks

Sixteen tasks: four applications with four levels each. At levels 1 to 3 the agent writes a program from the
sheet. At level 4 it corrects a program with seeded faults from the operators' report.

| Task | Level | What the agent must work out | Reference cycle |
| :--- | :---: | :--- | ---: |
| P1_CARTON_TO_PALLET | 1 | approach heights, the vacuum handshake with a timeout, flange = measured point + tool | 6.6 s |
| P2_PALLET_3X2X2 | 2 | 12 places from one measured place: offsets in three nested loops, a pallet-full handshake | 119 s |
| P3_UNLOAD_WITH_RETRY | 3 | layers downwards, a second try on a missed carton, the fault lamp, a message, the end of the program | 56.0 s |
| P4_FIX_PALLET | 4 | correct a P2 program: the layer offset, suction off too early, no wait for a carton | 119 s |
| M1_LOAD_MACHINE | 1 | door, clamp and start handshakes in order; a path round the machine's corner | 18.9 s |
| M2_MACHINE_12_PARTS | 2 | twelve load-unload cycles over a 4 x 3 grid of nests, a cycle-done signal with a timeout | 346 s |
| M3_MACHINE_MOVED | 3 | edit a program: only the machine's points move, the cycle at least 15 % shorter | 16.4 s |
| M4_FIX_LOAD | 4 | correct an M1 program: no wait for the open door, the gripper opening before the clamp, a short start pulse | 19.0 s |
| W1_FILLET_WELD | 1 | torch at 45°, 8 mm/s, travel only after the arc is on, crater fill, a stop when the arc fails | 35.7 s |
| W2_PIPE_ROUND_WELD | 2 | a full circle round a pipe with 10 mm overlap, the torch turning round the pipe | 47.6 s |
| W3_STITCH_WELD | 3 | five stitches by offsets from one point, the arc handshake at every stitch | 50.6 s |
| W4_FIX_WELD | 4 | correct a W1 program: the arc struck in the air, travel too fast, no crater fill | 35.8 s |
| D1_BEAD_ON_THE_MOVE | 1 | the glue gun switched on the move at the bead speed, off 15 mm before the end | 8.0 s |
| D2_CONTOUR_R20 | 2 | four lines and four arcs with taught via points, every tangent point blended, constant bead speed | 13.4 s |
| D3_TWO_PARTS | 3 | edit a program: a second part, the beads unchanged, the cycle under 85 % of twice the old one | 9.0 s |
| D4_FIX_BEAD | 4 | correct a D1 program: the gun opening over a stopping nozzle, the bead too slow, the gun closing at the end | 8.0 s |

In all: 178 criteria, 208 checks of the recorded run, 29 scenarios. `CHECKS.md` lists every one.

The seven tasks `T01` to `T07` are the tasks of the earlier versions 0.3 to 0.6. They use the earlier grader
(`grader/grade.py`, `grader/tasks.py`) and run on the built-in simulator or on the twin.

## What you need

- Windows 10 or 11, 64-bit.
- **HexaStudio Desktop 0.1.237 or later**, installed. It is a free download:
  <https://github.com/hexakinetica/HexaStudio-Desktop>. No robot is needed: REAL mode runs on the digital twin
  that HexaStudio Desktop installs (`HexaHAL_Client.exe`).
- Python 3.10 or later with `numpy` and `matplotlib` (`pip install -r requirements.txt`).

The benchmark looks for HexaStudio Desktop in the installer's folders. If it is elsewhere, set
`HEXA_STUDIO_HOME` to the folder that holds `HexaStudioDesktop.exe`.

## One run

1. Start the runner:

   ```
   py -3 run_task.py P1_CARTON_TO_PALLET --agent my-agent --condition C --backend udp
   ```

   It stages a fresh controller, starts the twin with the signals of the task's cell, starts HexaStudio
   with the agent link, enables the drives and sends the robot HOME, as a technician readies a cell. Then it
   prints the folder of the agent's workspace. The workspace holds `TASK.md`, `cell.png`, `ROBOT.md`, the start
   program of an editing or correction task, the public manual and `HexaStudioCli.cmd`.
2. Start a fresh session of your agent in that workspace and give it one sentence, the same for every task:

   > Read TASK.md and chapter 15 of HexaStudio_Manual.html, then solve the task with HexaStudioCli.cmd.

   Nobody answers the agent's questions.
3. When the agent says that it is done, or its time is up, press Enter in the runner. The runner saves the
   controller's log, grades the saved program and stops HexaStudio. The run folder then holds `run.json`
   (times and the number of the agent's actions), `verdict.json` (every criterion with its detail), the
   controller's log and the trace of the twin.

HexaStudio's window opens beside the screens, so a run does not cover your work. Set
`HEXA_BENCH_WINDOW=screen` to watch a run.

## Conditions

`--condition` hides feedback in front of the agent link. The controller, its screen and the task stay the same.
A hidden control answers as a control that is not on screen.

| Condition | The agent sees |
| :--- | :--- |
| A, blind | the editor, the jog keys and the files; no CHECK, no runs, no assistant |
| B | as A, plus CHECK |
| C | as B, plus the runs with STATS and DIAGNOSTICS |
| D | everything, HexaAssist too |
| C-pix | as C, but the screen only as screenshots |

In A to D the agent takes no screenshots, because a screenshot would show what the condition hides.

## A valid run

- A fresh agent session and a fresh controller for every run.
- The agent gets its workspace and nothing else. A run whose transcript names a file of the benchmark or of
  the controller is void: the reference programs are the solutions.
- A program counts only if the controller's log shows it saved from the editor. A program file written by
  the agent does not count.
- A device of the cell that answers within a range answers the agent at the quick end and the grader at the
  slow end. A fixed wait tuned to what the agent saw fails; a wait for the input passes.

## Check the benchmark

```
py -3 selftest.py P1_CARTON_TO_PALLET --udp
```

The self-test builds the benchmark's own solution through `HexaStudioCli`, as an agent must, and grades it.
Then every broken program of the task must fail exactly the criteria that it breaks. Without a task name it
runs every task.

## Results of the paper

Claude Code 2.1.330 with Claude Opus 5.5 at its highest effort, condition C, one run per task, HexaStudio
Desktop 0.1.237, 13 December 2026.

| | |
| :--- | ---: |
| Tasks solved | 16 of 16 |
| Criteria held | 178 of 178 |
| Agent time per task, median | 14.3 min (7.7 to 29.9) |
| Actions on the screen per task, median | 258 |
| Agent time against an expert operator for the same actions (keystroke-level model), median | 1.10 |
| Cycle of the agent's program against the reference, median | 1.13 |

The records of these runs, of the blind-against-checked runs and of the pilot are in
[`records/`](../records).

## Licence

The benchmark is released under the MIT License (`LICENSE`). HexaStudio Desktop is a separate product: it is
free to download, and its source code is not released.
