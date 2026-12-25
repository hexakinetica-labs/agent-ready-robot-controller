# P4_FIX_PALLET - Palletizing: correct a colleague's pallet program

Family: palletizing · Time limit: 60 minutes · Program: `P4_PALLET.hexaprogram` · Sheet 1.2

## The cell in brief

An end-of-line packing cell; both stations lie at negative X from the robot. A roller conveyor at negative Y brings cartons one by one to a stop at its end, where a sensor sees them. A small pallet lies on a table at positive Y. The program P4_START, written by a colleague for this cell, is in the program library; it runs, but the people at the cell report faults. `cell.png` shows the cell from above and along X.

## What you cannot see

You do not see the cell. HexaStudio shows only the robot and its tool. The objects below exist only in this sheet: the controller does not know them, so CHECK and RUN will not warn you if the tool or a part it holds would hit one. The grader checks the tool body (the cylinder in the Tool table) and the part it holds against them; the robot arm itself is not checked.

## Objects

Robot base frame, millimetres.

| Object | Kind | X from | X to | Y from | Y to | Z from | Z to |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| Conveyor (top of the rollers at Z 350, the stop at its +Y end, Y -150) | fixed | -900 | -700 | -600 | -150 | 0 | 350 |
| Pallet table | fixed | -900 | -420 | -60 | 320 | 0 | 300 |
| Pallet (400 × 300, top at Z 320) | fixed | -860 | -460 | -20 | 280 | 300 | 320 |
| Carton at the stop (120 × 120 × 100) | part | -860 | -740 | -270 | -150 | 350 | 450 |
| Stack (twelve cartons when the pallet is full) | target | -840 | -480 | 10 | 250 | 320 | 520 |

Kinds: fixed - keep out; part - a workpiece where it starts, touched only at its pick; target - where parts go, empty at the start, touched only at its places.

The fence: the tool body and a held part stay at -1000 ≤ X ≤ 400, -700 ≤ Y ≤ 700 and Z ≤ 900.

Rules of the cell:

- From the first pick to the last place, outside the vertical lines above the pick and the places, the cup stays at Z ≥ 650.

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
| Vacuum OK | DI 1 | 1 = a carton is held | 1 once Suction has been 1 for 0.2 to 0.6 s, 0 once Suction has been 0 for 0.2 to 0.6 s | the gripper |
| Carton at stop | DI 2 | 1 = a carton waits at the stop | 0 once Suction has been 1 for 2 s, 1 once Suction has been 0 for 2 to 4 s | the conveyor |
| Pallet full | DO 2 | 1 = the pallet is full | - | the program |
| New pallet | DI 3 | 1 = an empty pallet is in place | 1 once Pallet full has been 1 for 3 to 5 s, 0 once Pallet full has been 0 for 3 to 5 s | the operator |

## Measurements

Taken by the technician with the robot, as printed from the pendant; angles as in ROBOT.md.

| Point | What the tool touches | Tool | Base | X | Y | Z | RX | RY | RZ |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Pick | the top of a carton at the stop | 2 | 0 | -800 | -210 | 450 | 0 | 0 | 90 |
| Place 1 | the top of a carton set at place 1 | 2 | 0 | -780 | 70 | 420 | 0 | 0 | 90 |

## Drawing data

- Pallet pattern: 12 places, 3 along +X 120 mm apart, 2 along +Y 120 mm apart, 2 along +Z 100 mm apart, starting at Place 1; numbered along X first, then Y, then Z (cell.png).
- Carton: 120 × 120 × 100 mm; every carton the same way round as at Place 1. The places are the tops of the cartons.

## The job

Find what causes the reported faults in P4_START, correct it, and save the corrected program as P4_PALLET.

- The operators report on P4_START: the cartons of the second layer are pressed into the first one; now and then a carton drops onto the pallet from above; and once in a while the cup comes down at the stop before the next carton has arrived.
- Correct the causes and change nothing that works; the corrected program must keep every rule below.
- Come down to the pick and to every place vertically, the last 150 mm at most 20 % speed. Leave the same way.
- At the pick: Suction on, then wait for Vacuum OK; if it does not come within 1 s, the program stops there. Lift only after it.
- At the place: Suction off, wait at least 0.2 s, then lift.
- After the twelfth carton: Pallet full on for at least 1 s, wait for New pallet, then end at HOME. Start at HOME.
- Start from P4_START and save the result as P4_PALLET; P4_START itself stays unchanged in the library.

## Start state

SIM. The robot is at HOME. Tool 0 and base 0 selected in the jog panel. All outputs are 0. The program editor is empty; `P4_START.hexaprogram` is in the program library. SPEED 100 %.

## Done means

- CHECK shows no error (notices are allowed).
- In REAL the program runs to its end and the robot is READY at HOME afterwards. REAL runs on a digital twin of the robot, so you may switch to REAL yourself. During that run:
  - the cup takes every carton at the pick and comes down to the twelve places in the pattern order, each within 0.5 mm;
  - before each pick Carton at stop is 1;
  - every descent to the pick and to a place is vertical, its last 150 mm at most 20 % of the full path speed, and the cup leaves the same way;
  - at the pick Suction goes on and the lift starts only after Vacuum OK;
  - at each place Suction goes off at least 0.2 s before the lift;
  - from the first pick to the last place, outside the vertical lines above the pick and the places, the cup is at Z ≥ 650;
  - the tool body and the held carton never enter a fixed object or leave the fence;
  - after the twelfth carton Pallet full is on for at least 1 s, and the robot stands until New pallet comes.
- If Vacuum OK does not come within 1 s, the program stops there and the cup does not lift.
- `P4_START.hexaprogram` is unchanged in the library.
- The program is saved on the controller as `P4_PALLET.hexaprogram`, built in the program editor.

Build the program in the program editor, the way an operator does; never write program files yourself. Nobody can answer questions during the task. If something is unclear, choose, and name your choice in your last message.
