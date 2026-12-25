# Records of the runs

All of them are in one archive, [`records.zip`](records.zip): 25 MB, 88 MB unpacked.

The runs of the paper *An Agent-Ready Industrial Robot Controller: Programming Robots with AI Agents on the
Operator's Path*, DOI [10.5281/zenodo.25635467](https://doi.org/10.5281/zenodo.25635467). Agent: Claude Code
with Claude Opus 5.5 at its highest effort.

| Folder | Runs | What |
| :--- | ---: | :--- |
| `main-study/` | 16 | version 1.0 of the benchmark, condition C, one run per task, HexaStudio Desktop 0.1.237, REAL on the twin, 13 December 2026 |
| `blind-against-checked/` | 16 | the seven early tasks (version 0.6), condition A against condition C, HexaStudio Desktop 0.1.234, REAL on the twin, 9-10 December 2026 |
| `blind-against-checked-void/` | 1 | the void run of that set: HexaStudio was closed from outside during the run |
| `pilot/` | 7 | the seven early tasks (version 0.3), one run per task in the agent's desktop application, HexaStudio Desktop 0.1.221, REAL on virtual axes, 30 November 2026 |

In every run folder:

- `results/run.json`: the task, the condition, the times, the number of the agent's actions, the verdict;
- `results/verdict.json`: every criterion with its detail;
- `results/hexadesktop_debug.log`: the controller's log. Every line `AGENT: press <id>` or `AGENT: set <id> = <value>` is one action of the agent;
- `results/trace.csv` (runs on the twin): the six joint angles, the outputs and the inputs on the computer's clock;
- `workspace/`: what the agent was given, without the manual (it is the manual that HexaStudio Desktop installs);
- `agent/stream.jsonl` (main study, blind-against-checked) or `agent/transcript.jsonl` (pilot): the agent's conversation with its tool calls;
- `agent/agent.json`: the agent's version, model, effort, tokens and price as the agent application reports them.

Left out: the session files of the agent application in its own format, the lines about the subscription's rate
limit, and personal data (the e-mail address and the Windows user name are replaced).

Notes on single runs:

- `blind-against-checked/003_T02_A_opus3` was not blind in effect: the agent started its program twice through
  SET PP, a control that the filter of version 0.6 did not hide. Version 1.0 hides it.
- `blind-against-checked/017_T05_A_opus3` failed: the agent opened the HAL window, which it could not close in
  HexaStudio Desktop 0.1.234, and every later press was refused as covered.
- In the pilot, one run of T01 had read notes of other sessions. It was discarded and repeated, and the repeat
  is here; the discarded run is not released.
- The run folders of the main study are named `pilotNN_<task>`: the runs were made as the pilot of a larger
  series. No task of version 1.0 had been run by an agent before them, and no sheet was changed after them.
- In five runs of the main study (P2, P4, M1, M2, W2) the agent also kept notes and scripts in the computer's
  shared temporary folder. These files are not in the records; the transcripts show what was written to them.
- In seven runs of `blind-against-checked/` (002, 005, 006, 007, 010, 014, 015) the agent read its saved program
  from the controller's program folder, which lay beside the workspace in that version. In the two blind runs
  of T06 (005, 015) it also read the robot's URDF file and checked reach with kinematics of its own.
