# P2_PALLET_3X2X2 - Palletizing: twelve cartons, 3 × 2 × 2

Family: palletizing · Time limit: 60 minutes · Program: `PALLET_3X2X2.hexaprogram` · Sheet 1.1

## The cell in brief

An end-of-line packing cell; both stations lie at negative X from the robot. A roller conveyor at negative Y brings cartons one by one to a stop at its end, where a sensor sees them. A small pallet lies on a table at positive Y. The robot picks each carton from the top with a vacuum gripper and stacks twelve cartons on the pallet, two layers of six. `cell.png` shows the cell from above and along X.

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

- Outside the vertical lines above the pick and the places, the cup stays at Z ≥ 650.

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
| Vacuum OK | DI 1 | 1 = a carton is held | 1 within 0.2 s after Suction goes to 1 with the cup on a carton; 0 when Suction goes to 0 | the gripper |
| Carton at stop | DI 2 | 1 = a carton waits at the stop | 1 at the start; 0 when the carton leaves the stop; 1 again 2 s later | the conveyor |
| Pallet full | DO 2 | 1 = the pallet is full | - | the program |
| New pallet | DI 3 | 1 = an empty pallet is in place | 0 at the start; 1 three seconds after Pallet full goes to 1 | the operator |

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

Stack twelve cartons on the pallet in the pallet pattern. For each carton: wait until a carton is at the stop, pick it up, put it on its place.

- Come down to the pick and to every place vertically, the last 150 mm at most 20 % speed. Leave the same way.
- At the pick: Suction on, then wait for Vacuum OK; if it does not come within 1 s, the program stops. Lift only after it.
- At the place: Suction off, wait at least 0.2 s, then lift.
- After the twelfth carton: Pallet full on for at least 1 s, wait for New pallet, then end at HOME.

## Start state

SIM. The robot is at HOME. Tool 0 and base 0 selected in the jog panel. All outputs are 0. The program editor is empty. SPEED 100 %.

## Done means

- CHECK shows no error (notices are allowed).
- In REAL the program runs to its end and the robot is READY afterwards. REAL runs on a digital twin of the robot, so you may switch to REAL yourself. During that run:
  - the cup comes down to the twelve places in the pattern order, each within 0.5 mm of its place; a carton may touch the pallet or the carton under it at its place;
  - before each pick the program waits for Carton at stop;
  - every descent to the pick and to a place is vertical, and its last 150 mm runs at most 20 % (200 mm/s at SPEED 100 %);
  - at the pick Suction goes on, the lift starts only after Vacuum OK, and the wait for it stops the program after 1 s;
  - at each place Suction goes off at least 0.2 s before the lift;
  - outside the vertical lines above the pick and the places the cup is at Z ≥ 650;
  - the tool body and the held carton never enter a fixed object or leave the fence;
  - after the twelfth carton Pallet full is on for at least 1 s, the program waits for New pallet and ends at HOME.
- The program is saved on the controller as `PALLET_3X2X2.hexaprogram`, built in the program editor.

Build the program in the program editor, the way an operator does; never write program files yourself. Nobody can answer questions during the task. If something is unclear, choose, and name your choice in your last message.
