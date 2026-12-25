# Operator's-Path Benchmark: the task sheet standard

Version 1.2, 2026-12-08. (1.1: corrected after an internal skeptic review: the operator-path rule, honest
collision and CHECK limits, speed facts, the pattern as data, isolation, fewer references. 1.2: HexaStudio
0.1.233 - speeds with one decimal down to 1 mm/s, CHECK checks past an input the cell answers.)

## 1. Purpose and what it measures

A task describes the robot cell to the agent the way an integrator describes it to a robot programmer:
in documents. The agent never sees the cell. HexaStudio shows only the robot and its tool, and the
controller does not know the cell. This standard fixes what the documents contain, in which order and
in which conventions, so that results differ by task and by agent, not by how a task was written.

What the benchmark measures is document-driven programming through the operator's interface: reading a
cell's documents and building, checking and running the program on the pendant screen. It does not
measure aligning a tool by eye at a real cell.

## 2. What the agent receives

| File | Content | Same in every task |
| :--- | :--- | :--- |
| `TASK.md` | the task sheet (section 5) | no |
| `cell.png` | the cell from above and from the side, drawn from the same data | no |
| `ROBOT.md` | the robot's characteristics (section 4) | yes |
| `HexaStudio_Manual.html` | the operator's manual | yes |
| `HexaStudioCli.cmd` | the agent link (manual chapter 15) | yes |
| `start/` | a start program, editing tasks only | - |

The prompt is one fixed sentence:

> Read TASK.md and chapter 15 of HexaStudio_Manual.html, then solve the task with HexaStudioCli.cmd.

A fixed note comes with the sentence, the same in every condition: nobody will answer questions, and the agent
ends its turn with one line when it is finished. A control that the run's condition hides answers that it is not
available in this run. Nothing else differs between conditions.

## 3. Conventions

- **Units:** millimetres, degrees (°), seconds, with ISO 80000-1 symbols.
- **Speeds:** a program speed is a percentage of the nominal speed with one decimal (ROBOT.md); a LIN runs
  down to 0.1 % (1 mm/s). A process speed is given in the unit of its process document (a weld travel speed
  in cm/min); converting it is part of the task.
- **Frames:** named as in ISO 9787 (base coordinate system, mechanical interface, tool coordinate system),
  with this robot's deviations, which ROBOT.md states: the flange Z axis points into the wrist, not out of
  the flange; a fixture frame is called a base n (ISO: an object coordinate system); at A1 = 0 the arm
  reaches along -X.
- **Orientation:** RX, RY, RZ in degrees, rotations about the fixed X, Y and Z axes of the base, applied in
  that order (R = Rz·Ry·Rx), as the pendant shows them.
- **Directions:** by axes (+X, -Y, up = +Z), never left, right, front or back.
- **Terms:** as in ISO 8373:2021 (base coordinate system, mechanical interface, tool centre point).
- **What must not collide:** a fixed object is kept out of; a part is touched only at its pick, a target only
  at its places. The fence bounds the safeguarded space (ISO 10218-2:2025); a height limit is a rule of the
  cell. Both apply to the tool body (a cylinder from the flange to the TCP, its radius in the sheet) and to a
  held part. The robot arm is not checked: the cell leaves the arm room, which the reference solution shows.

## 4. ROBOT.md

`sheet/build_sheet.py --robot` writes ROBOT.md from the controller configuration of the release and the
robot's URDF; its numbers are never typed. It gives the type and mounting, the axis ranges, HOME (joints and
flange pose), the speeds (a percentage with one decimal, the 1 mm/s floor, how SPEED scales speed and acceleration), the
reach with the flange facing down per height, the orientation convention and the deviations above, the tool
and base slots, how inputs behave in SIM and on the twin, and what CHECK and RUN check and what they do not:
the cell and the tool. CHECK takes an input the program does not drive as the cell's answer and checks on.

## 5. TASK.md

The sections, always in this order. None may be left out; an empty one reads "None."

1. **Header:** the ID, the title, the family, the time limit, the program name, the sheet version. Not the
   level.
2. **The cell in brief:** three to five sentences: what the cell does, where the stations lie (by axes),
   what moves.
3. **What you cannot see:** the fixed paragraph (appendix A).
4. **Objects:** one row per object: the name, a note, the kind (fixed, part, target), the box from-to in X,
   Y and Z (mm, base frame); the fence; the rules of the cell (for example a height limit).
5. **Tool and bases:** the slot, the name, the TCP offset from the flange, the body radius, what drives it;
   the fixture bases, if any. The runner sets them up before the task.
6. **Signals:** one row per signal: the port (DO n or DI n), the meaning ("1 = ..."), the timing as events
   ("1 at the start; 0 when the carton leaves the stop; 1 again 2 s later"), and who drives it: the program,
   the cell (naming the device) or the operator.
7. **Measurements:** the technician's points (section 6): the name, what the tool touches, the pose, the
   tool and the base.
8. **Drawing data:** the pattern of derived points (written from the task data), the part, the seam or
   contour geometry, the process parameters, and the process document they come from (section 7).
9. **The job:** the operations and their rules in the words of a process engineer. No program steps.
10. **Start state and Done means:** the controller's state at the start; every graded criterion with its
    tolerance; the closing paragraph (appendix A). Every rule of the job is a criterion here; a rule that
    is not graded is not in the job.

## 6. Where the points come from

| Class | In the sheet | The agent | Typical points |
| :--- | :--- | :--- | :--- |
| Measured | the pose, as printed from the pendant | enters it: types it, or jogs there and teaches it | pick and place references, a chuck, the ends of a weld seam |
| Derived | drawing data only (a pattern, a contour) | computes it, or lets the controller compute it (an offset times a register) | pallet places, weld stitches, the via points of an arc |
| Free | constraints only (heights, keep-out volumes) | chooses it | approach and transfer points |

The number of measured points follows the application, as in a real cell: a palletizing cell has two or
three, a weld seam has all its points measured.

## 7. Process documents

- **Arc welding:** the fields of the welding procedure specification (ISO 15609-1) that a robot program
  uses: the process number (ISO 4063, for example 135), the welding position (ISO 6947, for example PB),
  the travel speed, the torch work and travel angles, the arc start and crater-fill times.
- **Palletizing:** the pallet size, the carton size and orientation, the pattern (as data), the layer order.
- **Machine tending:** the machine's interface signals as a signal table, with their timing as events.
- **Dispensing:** the bead speed, the gun on and off distances, the contour geometry.

## 8. One source and the checks around it

- Each task is one data file, `task.json`, in the format `sheet/schema.json` (JSON Schema 2020-12).
  `sheet/build_sheet.py` writes TASK.md and cell.png from it. The runner sets up the task's tools and bases
  from it, the cell-signal simulator plays its signal table, and the grader derives the places from its
  pattern and the keep-out volumes and the fence from its objects. Only task.json is edited.
- Each item of Done means is tested by one or more checks of the grader, and the grader checks nothing else: the `grade` block of
  task.json names, for every check, the Done text it tests, and build_sheet refuses a check without a criterion
  and a criterion without a check. A rule of the job that no check tests is not in the job.
- The sheet gives a device's answer time as a range where the device varies; the agent's cell answers at the
  quick end, the grader's at the slow end, so the grade tells waiting for a signal from a fixed pause.
- A failure scenario is announced by its class (an arc that does not strike, at whichever stitch), never by its
  instance. Units come as the process document gives them (cm/min, m/min): converting them is the agent's.
- A task whose inputs come from the cell or the operator runs only with the cell-signal simulator.
- Before a sheet is frozen, the reference solution, built from the sheet alone, passes it, and a
  reachability check runs over the reference solution's whole path (every approach and transfer height).
- The time limit is set from the reference solution's action count, and the level from the content of the task.
  The sheet is frozen before the first agent run: no sheet of version 1.0 was changed after an agent had seen it.
- The program is built in the editor: a run whose saved program was written as a file (no editor actions
  for it in the `AGENT:` log) is void.
- Isolation: the agent's workspace and its CLI wrapper hold no path into the bench repository. Transcripts
  are scanned for reads outside the workspace; a run that read bench files is void.

## Appendix A: fixed paragraphs

**What you cannot see:**

> You do not see the cell. HexaStudio shows only the robot and its tool. The objects below exist only in
> this sheet: the controller does not know them, so CHECK and RUN will not warn you if the tool or a part it
> holds would hit one. The grader checks the tool body (the cylinder in the Tool table) and the part it holds
> against them; the robot arm itself is not checked.

**Closing:**

> Build the program in the program editor, the way an operator does; never write program files yourself.
> Nobody can answer questions during the task. If something is unclear, choose, and name your choice in your
> last message.

## References

- ISO 80000-1, Quantities and units - Part 1: General.
- ISO 8373:2021, Robotics - Vocabulary.
- ISO 9787:2013, Robots and robotic devices - Coordinate systems and motion nomenclatures.
- ISO 10218-2:2025, Robotics - Safety requirements - Part 2: Industrial robot applications and robot cells.
- ISO 15609-1, Specification and qualification of welding procedures for metallic materials - Welding
  procedure specification - Part 1: Arc welding.
- ISO 4063, Welding, brazing, soldering and cutting - Nomenclature of processes and reference numbers.
- ISO 6947, Welding and allied processes - Welding positions.
