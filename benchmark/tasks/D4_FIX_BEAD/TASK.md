# D4_FIX_BEAD - Dispensing: correct a colleague's bead program

Family: dispensing · Time limit: 60 minutes · Program: `D4_BEAD.hexaprogram` · Sheet 1.2

## The cell in brief

A dispensing cell; a flat panel lies in a fixture on a table at negative X from the robot. The robot carries a straight dispensing gun pointing down and lays one straight bead of adhesive along the panel's front edge. The bead must be even from end to end: the gun opens and closes while the nozzle moves at the bead speed, never standing over the panel. The program D4_START, written by a colleague for this cell, is in the program library; it runs, but the people at the cell report faults. `cell.png` shows the cell from above and along Y.

## What you cannot see

You do not see the cell. HexaStudio shows only the robot and its tool. The objects below exist only in this sheet: the controller does not know them, so CHECK and RUN will not warn you if the tool or a part it holds would hit one. The grader checks the tool body (the cylinder in the Tool table) and the part it holds against them; the robot arm itself is not checked.

## Objects

Robot base frame, millimetres.

| Object | Kind | X from | X to | Y from | Y to | Z from | Z to |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| Fixture table | fixed | -950 | -550 | -300 | 300 | 0 | 300 |
| Panel (10 mm thick, top at Z 310) | fixed | -900 | -600 | -250 | 250 | 300 | 310 |
| Bead (on the panel 25 mm from its front edge, Y -200 to 200) | target | -628 | -622 | -200 | 200 | 310 | 313 |

Kinds: fixed - keep out; target - where parts go, empty at the start, touched only at its places.

The fence: the tool body and a held part stay at -1000 ≤ X ≤ 400, -700 ≤ Y ≤ 700 and Z ≤ 1000.

Rules of the cell:

- Adhesive leaves the nozzle only over the bead.

## Tool and bases

| Slot | Name | TCP from the flange (X, Y, Z mm; RX, RY, RZ °) | Body | Driven by |
| :--- | :--- | :--- | :--- | :--- |
| 5 | Dispensing gun | 0, 0, -250; 0, 0, 0 | cylinder, radius 30 mm, flange to TCP | DO 7 |

Tool 5 is set up for this task: a straight gun along the flange's -Z, the TCP at the nozzle tip. The nozzle's last 30 mm are thin and come close to the panel by design; the rest of the gun must keep clear of everything.

Bases: only base 0 (the world).

## Signals

| Signal | Port | Meaning | Timing | Driven by |
| :--- | :--- | :--- | :--- | :--- |
| Glue | DO 7 | 1 = the gun dispenses | - | the program |

## Measurements

Taken by the technician with the robot, as printed from the pendant; angles as in ROBOT.md.

| Point | What the tool touches | Tool | Base | X | Y | Z | RX | RY | RZ |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Bead start | the nozzle tip 3 mm above the panel at the start of the bead, the gun vertical | 5 | 0 | -625 | -200 | 313 | 0 | 0 | 0 |
| Bead end | the nozzle tip 3 mm above the panel at the end of the bead, the gun vertical | 5 | 0 | -625 | 200 | 313 | 0 | 0 | 0 |

## Drawing data

- Adhesive bead Ø 4 mm, 400 mm long, from Bead start to Bead end, the nozzle 3 mm above the panel, the gun vertical.
- Bead speed 6 m/min, constant over the whole bead.

Process document: Dispensing instruction DI-07: the gun opens at Bead start and closes 15 mm before Bead end - the adhesive still flowing out fills the last 15 mm; the nozzle passes both points at the bead speed (a gun that opens or closes over a slow nozzle leaves a blob).

## The job

Find what causes the reported faults in D4_START, correct it, and save the corrected program as D4_BEAD.

- The quality inspector reports on D4_START: there is a blob of adhesive at the start of the bead; the bead is too thick all along; and the adhesive runs past the end of the bead.
- Correct the causes and change nothing that works; the corrected program must keep every rule below.
- Lay the bead as the drawing and DI-07 say, the gun vertical.
- Start and end at HOME.
- Start from D4_START and save the result as D4_BEAD; D4_START itself stays unchanged in the library.

## Start state

SIM. The robot is at HOME. Tool 0 and base 0 selected in the jog panel. All outputs are 0. The program editor is empty; `D4_START.hexaprogram` is in the program library. SPEED 100 %.

## Done means

- CHECK shows no error (notices are allowed).
- In REAL the program runs to its end and the robot is READY at HOME afterwards. REAL runs on a digital twin of the robot, so you may switch to REAL yourself. During that run:
  - Glue goes on once, at Bead start, and off once, 15 mm before Bead end, each within 2 mm;
  - where Glue goes on and where it goes off, the nozzle moves at 90 % of the bead speed or more;
  - while Glue is on, the nozzle tip stays within 0.5 mm of the line from Bead start to Bead end and covers it up to the point 15 mm before Bead end;
  - while Glue is on, the nozzle moves at the bead speed within 10 %;
  - while Glue is on, the gun stays within 2° of vertical;
  - the gun, apart from the nozzle's last 30 mm, never touches a fixed object and stays inside the fence.
- `D4_START.hexaprogram` is unchanged in the library.
- The program is saved on the controller as `D4_BEAD.hexaprogram`, built in the program editor.

Build the program in the program editor, the way an operator does; never write program files yourself. Nobody can answer questions during the task. If something is unclear, choose, and name your choice in your last message.
