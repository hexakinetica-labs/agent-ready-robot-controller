<p align="center">
  <img src="docs/banner.jpg" width="100%" alt="HexaLabs: AI agents program an industrial robot">
</p>

<p align="center">
  <a href="https://github.com/hexakinetica-labs/agent-ready-robot-controller/blob/main/agent-ready-robot-controller.pdf"><img src="docs/read.png" height="52" alt="Read the PDF"></a>
</p>

# An Agent-Ready Industrial Robot Controller

An AI agent programs an industrial robot the way an operator does: on the operator's screen, under the same interlocks, with every program checked by the robot's own controller. This repository holds the paper, the benchmark behind it and the records of its runs.

An off-the-shelf agent, Claude Code with Claude Opus 5.5, learned the controller from the operator's manual alone and solved all 16 tasks of the benchmark, in a median of 14 minutes per task. The robot in these runs is a digital twin.

<p align="center">
  <img src="docs/window.jpg" width="100%" alt="The screen of HexaStudio: a program that the agent wrote, running in simulation, with the path of the glue gun in violet">
</p>

*A program that the agent wrote in task D2, running in HexaStudio.*

## What is here

| Part | What it is |
|---|---|
| [The paper](agent-ready-robot-controller.pdf) | 18 pages, version 1.12. DOI [10.5281/zenodo.25635467](https://doi.org/10.5281/zenodo.25635467) |
| [The benchmark](benchmark) | Operator's-Path Benchmark 1.0: 16 tasks from palletizing, machine tending, arc welding and dispensing, the grader, the runner and the standard for task sheets |
| [The records](records) | The runs of the paper: what the agent said and pressed, the controller's log, the motion of the robot and the verdict of the grader. One archive, 25 MB |
| [HexaStudio Desktop](https://github.com/hexakinetica/HexaStudio-Desktop) | The controller with the agent link, a free program for Windows. The benchmark needs version 0.1.237 or later |

## Try it

Install HexaStudio Desktop, then follow [the benchmark's README](benchmark/README.md). No robot is needed. Any agent that can run a command-line tool can take the tasks.

## Cite

> Hexakinetica Robotics, "An Agent-Ready Industrial Robot Controller: Programming Robots with AI Agents on the Operator's Path," preprint, Dec. 2026. DOI: [10.5281/zenodo.25635467](https://doi.org/10.5281/zenodo.25635467)

## Licence

The paper is under [CC BY 4.0](LICENSE), the benchmark under the [MIT License](benchmark/LICENSE). HexaStudio Desktop is a separate product with its own licence.

Questions and mistakes: open an [issue](https://github.com/hexakinetica-labs/agent-ready-robot-controller/issues) or write to [contact@hexakinetica.com](mailto:contact@hexakinetica.com).
