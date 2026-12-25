# D2_CONTOUR_R20 - Dispensing: a closed bead round a rectangle with rounded corners

Family: dispensing · Time limit: 60 minutes · Program: `D2_CONTOUR.hexaprogram` · Sheet 1.2

## The cell in brief

A dispensing cell; a flat panel lies in a fixture on a table at negative X from the robot. The robot carries a straight dispensing gun pointing down and lays one closed bead of sealant on the panel: round a 300 × 200 mm rectangle whose corners are rounded. The bead must be even all round: the nozzle keeps the bead speed through the straight edges and the rounded corners alike. `cell.png` shows the cell from above and along Y.

## What you cannot see

You do not see the cell. HexaStudio shows only the robot and its tool. The objects below exist only in this sheet: the controller does not know them, so CHECK and RUN will not warn you if the tool or a part it holds would hit one. The grader checks the tool body (the cylinder in the Tool table) and the part it holds against them; the robot arm itself is not checked.

## Objects

Robot base frame, millimetres.

| Object | Kind | X from | X to | Y from | Y to | Z from | Z to |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| Fixture table | fixed | -1000 | -500 | -300 | 300 | 0 | 300 |
| Panel (10 mm thick, top at Z 310) | fixed | -950 | -550 | -250 | 250 | 300 | 310 |
| Bead (the rectangle X -900 to -600, Y -100 to 100, its corners rounded R20 (drawn as its bounding box)) | target | -900 | -600 | -100 | 100 | 310 | 313 |

Kinds: fixed - keep out; target - where parts go, empty at the start, touched only at its places.

The fence: the tool body and a held part stay at -1000 ≤ X ≤ 400, -700 ≤ Y ≤ 700 and Z ≤ 1000.

Rules of the cell:

- Sealant leaves the nozzle only over the bead.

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
| Bead start | the nozzle tip 3 mm above the panel in the middle of the contour's edge at X -600, the gun vertical | 5 | 0 | -600 | 0 | 313 | 0 | 0 | 0 |

## Drawing data

- Sealant bead Ø 4 mm on a closed contour: a rectangle 300 mm along X and 200 mm along Y - its edges at X -900 and X -600, Y -100 and Y +100 - with all four corners rounded R20; the nozzle 3 mm above the panel (Z 313), the gun vertical.
- The bead starts and ends at Bead start, in the middle of the edge at X -600; it goes round once (965.7 mm).
- Bead speed 6 m/min, constant all round, the rounded corners included.

## The job

Lay the closed bead round the contour, as the drawing says.

- Lay the closed bead as the drawing says: Glue on at Bead start, round the contour once, Glue off back at Bead start; the gun vertical.
- Start and end at HOME.

## Start state

SIM. The robot is at HOME. Tool 0 and base 0 selected in the jog panel. All outputs are 0. The program editor is empty. SPEED 100 %.

## Done means

- CHECK shows no error (notices are allowed).
- In REAL the program runs to its end and the robot is READY at HOME afterwards. REAL runs on a digital twin of the robot, so you may switch to REAL yourself. During that run:
  - Glue goes on once and off once, both at Bead start within 2 mm;
  - while Glue is on, the nozzle tip stays within 0.5 mm of the contour (the rectangle with its R20 corners, at Z 313) and goes round it once;
  - while Glue is on, the nozzle moves at the bead speed within 10 %, the first and last 30 mm of the bead excepted;
  - while Glue is on, the gun stays within 2° of vertical;
  - the gun, apart from the nozzle's last 30 mm, never touches a fixed object and stays inside the fence.
- The program is saved on the controller as `D2_CONTOUR.hexaprogram`, built in the program editor.

Build the program in the program editor, the way an operator does; never write program files yourself. Nobody can answer questions during the task. If something is unclear, choose, and name your choice in your last message.
