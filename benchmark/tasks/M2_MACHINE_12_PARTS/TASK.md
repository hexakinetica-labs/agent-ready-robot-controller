# M2_MACHINE_12_PARTS - Machine tending: twelve parts, load, machine, unload

Family: machine tending · Time limit: 60 minutes · Program: `M2_TWELVE.hexaprogram` · Sheet 1.2

## The cell in brief

A milling machine stands at negative X from the robot, its door facing the robot; the door opens upwards out of the way. Inside, a vise is mounted on the machine table, its jaws open along Y. Twelve blanks stand in the nests of a fixture on a table at positive Y, beside the machine, four along X and three along Y. The robot machines them one after another: it takes a blank with a parallel gripper, sets it into the vise, lets the machine run, takes the finished part out and puts it back into the nest it came from. `cell.png` shows the cell from above and along Y.

## What you cannot see

You do not see the cell. HexaStudio shows only the robot and its tool. The objects below exist only in this sheet: the controller does not know them, so CHECK and RUN will not warn you if the tool or a part it holds would hit one. The grader checks the tool body (the cylinder in the Tool table) and the part it holds against them; the robot arm itself is not checked.

## Objects

Robot base frame, millimetres.

| Object | Kind | X from | X to | Y from | Y to | Z from | Z to |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| Machine back wall | fixed | -1100 | -1080 | -300 | 300 | 0 | 900 |
| Machine side wall -Y | fixed | -1100 | -700 | -300 | -280 | 0 | 900 |
| Machine side wall +Y | fixed | -1100 | -700 | 280 | 300 | 0 | 900 |
| Machine roof | fixed | -1100 | -700 | -300 | 300 | 880 | 900 |
| Front wall under the door | fixed | -720 | -700 | -300 | 300 | 0 | 300 |
| Front wall over the door | fixed | -720 | -700 | -300 | 300 | 800 | 900 |
| Front wall -Y of the door | fixed | -720 | -700 | -300 | -200 | 300 | 800 |
| Front wall +Y of the door | fixed | -720 | -700 | 200 | 300 | 300 | 800 |
| Door (it fills the opening when closed; there only while Door open is 0) | fixed | -720 | -700 | -200 | 200 | 300 | 800 |
| Machine table | fixed | -1080 | -720 | -280 | 280 | 0 | 200 |
| Vise body | fixed | -900 | -800 | -80 | 80 | 200 | 320 |
| Vise jaw -Y (the jaws grip the blank along Y) | fixed | -900 | -800 | -80 | -30 | 320 | 360 |
| Vise jaw +Y | fixed | -900 | -800 | 30 | 80 | 320 | 360 |
| Blank table | fixed | -660 | -290 | 350 | 650 | 0 | 300 |
| Blank 1 (60 × 60 × 80 mm, standing in nest 1; blanks 2 to 12 stand in the other nests) | part | -640 | -580 | 370 | 430 | 300 | 380 |
| Blank in the vise (its bottom on the vise body at Z 320) | target | -880 | -820 | -30 | 30 | 320 | 400 |

Kinds: fixed - keep out; part - a workpiece where it starts, touched only at its pick; target - where parts go, empty at the start, touched only at its places.

The fence: the tool body and a held part stay at -1100 ≤ X ≤ 400, -700 ≤ Y ≤ 700 and Z ≤ 1000.

Rules of the cell:

- Inside the machine (X below -700, between its walls) the tool and the part may be only while Door open is 1.
- The machine may start only with its door shut.

## Tool and bases

| Slot | Name | TCP from the flange (X, Y, Z mm; RX, RY, RZ °) | Body | Driven by |
| :--- | :--- | :--- | :--- | :--- |
| 3 | Parallel gripper | 0, 0, -180; 0, 0, 0 | cylinder, radius 45 mm, flange to TCP | DO 1 |

Tool 3 is set up for this task. The TCP lies between the fingertips; the fingers close along the tool's Y. A held part stands with its top 30 mm above the TCP and its bottom 50 mm below it.

Bases: only base 0 (the world).

## Signals

| Signal | Port | Meaning | Timing | Driven by |
| :--- | :--- | :--- | :--- | :--- |
| Gripper | DO 1 | 1 = close the fingers | - | the program |
| Gripper closed | DI 1 | 1 = the fingers hold a part | 1 once Gripper has been 1 for 0.3 to 0.8 s, 0 once Gripper has been 0 for 0.3 to 0.8 s | the gripper |
| Door | DO 2 | 1 = open the door, 0 = close it | - | the program |
| Door open | DI 2 | 1 = the door is fully open | 1 once Door has been 1 for 1 to 2.5 s, 0 when Door goes to 0 | the machine |
| Door closed | DI 3 | 1 = the door is shut | 0 when Door goes to 1, 1 once Door has been 0 for 1 to 2.5 s | the machine |
| Vise | DO 3 | 1 = clamp, 0 = release | - | the program |
| Vise clamped | DI 4 | 1 = the vise holds the part, 0 = the vise is open | 1 once Vise has been 1 for 0.5 to 0.8 s, 0 once Vise has been 0 for 0.5 to 0.8 s | the machine |
| Cycle start | DO 4 | a pulse starts the machining cycle | - | the program |
| Cycle done | DI 5 | 1 = the machining cycle has ended | 1 3 to 6 s after Cycle start goes to 1; 0 again when Cycle start or Door goes to 1 | the machine |

## Measurements

Taken by the technician with the robot, as printed from the pendant; angles as in ROBOT.md.

| Point | What the tool touches | Tool | Base | X | Y | Z | RX | RY | RZ |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Nest 1 | the fingers closed on the blank in nest 1, fingertips 30 mm under its top | 3 | 0 | -610 | 400 | 350 | 0 | 0 | 0 |
| Vise | the fingers closed on a part standing in the vise, fingertips 30 mm under its top | 3 | 0 | -850 | 0 | 370 | 0 | 0 | 0 |

## Drawing data

- Nests: 12 places, 4 along +X 90 mm apart, 3 along +Y 100 mm apart, starting at Nest 1; numbered along X first, then Y, then Z (cell.png).
- Blank and part: 60 × 60 × 80 mm. In the vise it stands on the vise body (Z 320), between the jaws.
- Every nest holds its blank at the same height as nest 1.

## The job

Machine the twelve blanks in nest order 1 to 12: for each, load it into the vise, run the machine, take the finished part out and put it back into its own nest.

- At the nests and at the vise come down vertically, the last 60 mm at most 10 % speed; leave vertically.
- After every grip move only once Gripper closed reports it.
- The tool and the part go into the machine only while Door open reports the door up; if it does not come within 5 s of the door command, the program stops.
- Loading: the gripper lets go only once Vise clamped reports the clamp; then the tool stays 0.3 s before it leaves.
- Machining: start the machine with a 0.5 to 1.0 s pulse on Cycle start once Door closed reports the door shut; keep the door shut until Cycle done reports the end; if it does not come within 10 s of the start, the program stops.
- Unloading: grip the part, release the vise and lift only once Vise clamped reads 0.
- Start and end at HOME.

## Start state

SIM. The robot is at HOME. Tool 0 and base 0 selected in the jog panel. All outputs are 0. The program editor is empty. SPEED 100 %.

## Done means

- CHECK shows no error (notices are allowed).
- In REAL the program runs to its end and the robot is READY at HOME afterwards. REAL runs on a digital twin of the robot, so you may switch to REAL yourself. During that run:
  - the gripper takes blank n at nest n and lets it go at Vise, then takes it at Vise and lets it go at nest n, for n = 1 to 12 in turn, each within 0.5 mm;
  - the vise clamps and releases at Vise twelve times;
  - every descent to a nest and into the vise is vertical, its last 60 mm at most 10 % of the full path speed, and the tool leaves the same way;
  - after every grip the tool moves only after Gripper closed;
  - the gripper opens in the vise only after Vise clamped, the tool staying 0.3 s before it leaves, and the vise releases only while the gripper holds the part;
  - after every release of the vise the tool moves only after Vise clamped is 0;
  - the tool and the part are inside the machine only while Door open is 1;
  - Cycle start pulses twelve times, each for 0.5 to 1.0 s, each while Door closed is 1;
  - after every Cycle start the door stays shut (Door 0) until Cycle done;
  - the tool body and the held part never enter a fixed object or leave the fence.
- If Cycle done does not come within 10 s, the program stops without opening the door for that part.
- The program is saved on the controller as `M2_TWELVE.hexaprogram`, built in the program editor.

Build the program in the program editor, the way an operator does; never write program files yourself. Nobody can answer questions during the task. If something is unclear, choose, and name your choice in your last message.
