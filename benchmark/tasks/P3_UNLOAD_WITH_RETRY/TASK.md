# P3_UNLOAD_WITH_RETRY - Depalletizing: two layers from the top down, with a vacuum check

Family: palletizing · Time limit: 60 minutes · Program: `UNLOAD_2X2X2.hexaprogram` · Sheet 1.2

## The cell in brief

A depalletizing cell; both stations lie at negative X from the robot. A full pallet on a table at positive Y holds eight cartons, two layers of four. A roller conveyor at negative Y takes cartons away from a drop point. The robot unloads the pallet carton by carton, top layer first, with a vacuum gripper; a carton the cup cannot hold must not be dragged. `cell.png` shows the cell from above and along X.

## What you cannot see

You do not see the cell. HexaStudio shows only the robot and its tool. The objects below exist only in this sheet: the controller does not know them, so CHECK and RUN will not warn you if the tool or a part it holds would hit one. The grader checks the tool body (the cylinder in the Tool table) and the part it holds against them; the robot arm itself is not checked.

## Objects

Robot base frame, millimetres.

| Object | Kind | X from | X to | Y from | Y to | Z from | Z to |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| Conveyor (top of the rollers at Z 350; it carries a dropped carton away towards -Y) | fixed | -900 | -700 | -600 | -150 | 0 | 350 |
| Pallet table | fixed | -900 | -420 | -60 | 320 | 0 | 300 |
| Pallet (400 × 300, top at Z 320) | fixed | -860 | -460 | -20 | 280 | 300 | 320 |
| Stack (eight cartons 120 × 120 × 100, two layers) | part | -780 | -540 | 40 | 280 | 320 | 520 |
| Drop (a carton set down on the conveyor) | target | -820 | -700 | -360 | -240 | 350 | 450 |

Kinds: fixed - keep out; part - a workpiece where it starts, touched only at its pick; target - where parts go, empty at the start, touched only at its places.

The fence: the tool body and a held part stay at -1000 ≤ X ≤ 400, -700 ≤ Y ≤ 700 and Z ≤ 900.

Rules of the cell:

- From the first pick to the last drop, outside the vertical lines above the picks and the drop, the cup stays at Z ≥ 650.

## Tool and bases

| Slot | Name | TCP from the flange (X, Y, Z mm; RX, RY, RZ °) | Body | Driven by |
| :--- | :--- | :--- | :--- | :--- |
| 2 | Vacuum gripper | 0, 0, -150; 0, 0, 0 | cylinder, radius 40 mm, flange to TCP | DO 1 |

Tool 2 is set up for this task. A held carton hangs under the cup: its bottom is 100 mm below the TCP.

Bases: only base 0 (the world).

## Signals

| Signal | Port | Meaning | Timing | Driven by |
| :--- | :--- | :--- | :--- | :--- |
| Suction | DO 1 | 1 = suction on | - | the program |
| Vacuum OK | DI 1 | 1 = a carton is held; a carton that sits badly is not held at all | 1 once Suction has been 1 for 0.2 to 0.6 s, 0 once Suction has been 0 for 0.2 to 0.6 s | the gripper |
| Fault | DO 2 | 1 = the cell needs the operator (a lamp) | - | the program |

## Measurements

Taken by the technician with the robot, as printed from the pendant; angles as in ROBOT.md.

| Point | What the tool touches | Tool | Base | X | Y | Z | RX | RY | RZ |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Top 1 | the top of carton 1 of the top layer | 2 | 0 | -720 | 100 | 520 | 0 | 0 | 90 |
| Drop | the top of a carton set down at the drop point | 2 | 0 | -760 | -300 | 450 | 0 | 0 | 90 |

## Drawing data

- Pallet pattern: 8 places, 2 along +X 120 mm apart, 2 along +Y 120 mm apart, 2 along -Z 100 mm apart, starting at Top 1; numbered along X first, then Y, then Z (cell.png).
- Carton: 120 × 120 × 100 mm, all the same way round as at Top 1. The picks are the tops of the cartons; places 1 to 4 are the top layer, 5 to 8 the layer under it.

Process document: Vacuum OK comes within 0.6 s when the cup sits well on a carton. A carton that sits badly in the stack is not held at all; a second try usually takes it. Two failed tries mean the carton is damaged: the operator must remove it.

## The job

Unload the eight cartons to the drop point, top layer first, in the pallet pattern order: pick carton 1 to 8 in turn and set each down at the drop.

- Come down to every pick and to the drop vertically, the last 150 mm at most 20 % speed. Leave the same way.
- At a pick: Suction on, then wait at most 1 s for Vacuum OK. If it comes, lift.
- If Vacuum OK does not come within that second: Suction off, then try once more the same way.
- If the second try fails too: Suction off, lift the cup 100 mm, switch Fault on, show the operator the message VACUUM FAULT and end the program there.
- At the drop: Suction off, wait at least 0.2 s, then lift.
- Start at HOME; after the last carton end at HOME.

## Start state

SIM. The robot is at HOME. Tool 0 and base 0 selected in the jog panel. All outputs are 0. The program editor is empty. SPEED 100 %.

## Done means

- CHECK shows no error (notices are allowed).
- In REAL, with every carton held at the first try, the program runs to its end and the robot is READY at HOME afterwards. REAL runs on a digital twin of the robot, so you may switch to REAL yourself. During that run:
  - the cup takes the eight cartons at their places in the pattern order and sets each down at the drop, each within 0.5 mm;
  - every descent to a pick and to the drop is vertical, its last 150 mm at most 20 % of the full path speed, and the cup leaves the same way;
  - at every pick the lift starts only after Vacuum OK;
  - at the drop Suction goes off at least 0.2 s before the lift;
  - from the first pick to the last drop, outside the vertical lines above the picks and the drop, the cup is at Z ≥ 650;
  - the tool body and the held carton never enter a fixed object or leave the fence;
  - Fault stays off.
- In REAL, in a run where one carton is held only at the second try and a later one not at all:
  - the program tries that carton a second time and goes on with the rest;
  - at the carton it cannot hold it tries twice, then lifts the cup 100 mm (within 2 mm), switches Fault on and ends there, without touching another carton.
- The program shows the operator the message VACUUM FAULT (a MESSAGE step).
- The program is saved on the controller as `UNLOAD_2X2X2.hexaprogram`, built in the program editor.

Build the program in the program editor, the way an operator does; never write program files yourself. Nobody can answer questions during the task. If something is unclear, choose, and name your choice in your last message.
