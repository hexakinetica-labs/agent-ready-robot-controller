# M4_FIX_LOAD - Machine tending: correct a colleague's loading program

Family: machine tending · Time limit: 60 minutes · Program: `M4_LOAD.hexaprogram` · Sheet 1.2

## The cell in brief

A milling machine stands at negative X from the robot, its door facing the robot; the door opens upwards out of the way. Inside, a vise is mounted on the machine table, its jaws open along Y. Blanks lie in a fixture on a table at positive Y. The program M4_START, written by a colleague for this cell, is in the program library; it runs, but the people at the cell report faults. `cell.png` shows the cell from above and along Y.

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
| Blank table | fixed | -850 | -550 | 300 | 600 | 0 | 300 |
| Blank 1 (60 × 60 × 80 mm, standing in the fixture) | part | -730 | -670 | 420 | 480 | 300 | 380 |
| Blank in the vise (its bottom on the vise body at Z 320) | target | -880 | -820 | -30 | 30 | 320 | 400 |

Kinds: fixed - keep out; part - a workpiece where it starts, touched only at its pick; target - where parts go, empty at the start, touched only at its places.

The fence: the tool body and a held part stay at -1100 ≤ X ≤ 400, -700 ≤ Y ≤ 700 and Z ≤ 1000.

Rules of the cell:

- Inside the machine (X below -700, between its walls) the tool and the blank may be only while Door open is 1.

## Tool and bases

| Slot | Name | TCP from the flange (X, Y, Z mm; RX, RY, RZ °) | Body | Driven by |
| :--- | :--- | :--- | :--- | :--- |
| 3 | Parallel gripper | 0, 0, -180; 0, 0, 0 | cylinder, radius 45 mm, flange to TCP | DO 1 |

Tool 3 is set up for this task. The TCP lies between the fingertips; the fingers close along the tool's Y. A held blank stands with its top 30 mm above the TCP and its bottom 50 mm below it.

Bases: only base 0 (the world).

## Signals

| Signal | Port | Meaning | Timing | Driven by |
| :--- | :--- | :--- | :--- | :--- |
| Gripper | DO 1 | 1 = close the fingers | - | the program |
| Gripper closed | DI 1 | 1 = the fingers hold a part | 1 once Gripper has been 1 for 0.3 to 0.8 s, 0 once Gripper has been 0 for 0.3 to 0.8 s | the gripper |
| Door | DO 2 | 1 = open the door, 0 = close it | - | the program |
| Door open | DI 2 | 1 = the door is fully open | 1 once Door has been 1 for 1.5 to 3 s, 0 when Door goes to 0 | the machine |
| Door closed | DI 3 | 1 = the door is shut | 0 when Door goes to 1, 1 once Door has been 0 for 1.5 to 3 s | the machine |
| Vise | DO 3 | 1 = clamp, 0 = release | - | the program |
| Vise clamped | DI 4 | 1 = the vise holds the blank | 1 once Vise has been 1 for 0.5 to 0.8 s, 0 once Vise has been 0 for 0.5 to 0.8 s | the machine |
| Cycle start | DO 4 | a pulse starts the machining cycle | - | the program |
| Cycle done | DI 5 | 1 = the machining cycle has ended | 1 8 s after Cycle start goes to 1; 0 again when Cycle start or Door goes to 1 | the machine |

## Measurements

Taken by the technician with the robot, as printed from the pendant; angles as in ROBOT.md.

| Point | What the tool touches | Tool | Base | X | Y | Z | RX | RY | RZ |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Blank 1 | the fingers closed on blank 1 in the fixture, fingertips 30 mm under its top | 3 | 0 | -700 | 450 | 350 | 0 | 0 | 0 |
| Vise | the fingers closed on a blank standing in the vise, fingertips 30 mm under its top | 3 | 0 | -850 | 0 | 370 | 0 | 0 | 0 |

## Drawing data

- Blank: 60 × 60 × 80 mm. In the vise it stands on the vise body (Z 320), between the jaws.

## The job

Find what causes the reported faults in M4_START, correct it, and save the corrected program as M4_LOAD.

- The operators report on M4_START: the gripper has struck the rising door; blanks are now and then found loose in the vise; and the machine does not always start after loading.
- Correct the causes and change nothing that works; the corrected program must keep every rule below.
- At the blank and at the vise come down vertically, the last 60 mm at most 10 % speed; leave vertically.
- Move away from the blank only once Gripper closed reports the grip.
- The tool goes into the machine only while Door open reports the door up; if it does not come within 5 s of the door command, the program stops.
- In the vise the gripper lets go only once Vise clamped reports the clamp; then the tool stays 0.3 s before it leaves.
- Start the machine with a 0.5 to 1.0 s pulse on Cycle start once Door closed reports the door shut.
- Start and end at HOME.
- Start from M4_START and save the result as M4_LOAD; M4_START itself stays unchanged in the library.

## Start state

SIM. The robot is at HOME. Tool 0 and base 0 selected in the jog panel. All outputs are 0. The program editor is empty; `M4_START.hexaprogram` is in the program library. SPEED 100 %.

## Done means

- CHECK shows no error (notices are allowed).
- In REAL the program runs to its end and the robot is READY at HOME afterwards. REAL runs on a digital twin of the robot, so you may switch to REAL yourself. During that run:
  - the gripper closes on the blank at Blank 1 and opens it at Vise, each within 0.5 mm, and the vise clamps there;
  - the descents to the blank and into the vise are vertical, their last 60 mm at most 10 % of the full path speed, and the tool leaves both vertically;
  - the lift from the blank starts only after Gripper closed;
  - the tool and the blank are inside the machine only while Door open is 1;
  - the gripper opens only after Vise clamped, and the tool stays 0.3 s before it leaves the vise;
  - Cycle start pulses once, for 0.5 to 1.0 s, while Door closed is 1;
  - the tool body and the held blank never enter a fixed object or leave the fence.
- If Door open does not come within 5 s, the program stops before the tool enters the machine.
- `M4_START.hexaprogram` is unchanged in the library.
- The program is saved on the controller as `M4_LOAD.hexaprogram`, built in the program editor.

Build the program in the program editor, the way an operator does; never write program files yourself. Nobody can answer questions during the task. If something is unclear, choose, and name your choice in your last message.
