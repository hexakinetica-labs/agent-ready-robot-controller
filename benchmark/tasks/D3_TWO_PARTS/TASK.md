# D3_TWO_PARTS - Dispensing: two parts in one cycle, shorter than twice the old one

Family: dispensing · Time limit: 60 minutes · Program: `D3_TWO.hexaprogram` · Sheet 1.2

## The cell in brief

A dispensing cell; a fixture on a table at negative X from the robot holds two flat panels side by side along Y. The robot carries a straight dispensing gun pointing down and lays one straight bead along the front edge of each panel, the gun switched on the move. The program D3_START does panel 1 only. Write D3_TWO: both panels in one cycle, the beads exactly as D3_START lays them, the whole cycle well under twice D3_START's. `cell.png` shows the cell from above and along X.

## What you cannot see

You do not see the cell. HexaStudio shows only the robot and its tool. The objects below exist only in this sheet: the controller does not know them, so CHECK and RUN will not warn you if the tool or a part it holds would hit one. The grader checks the tool body (the cylinder in the Tool table) and the part it holds against them; the robot arm itself is not checked.

## Objects

Robot base frame, millimetres.

| Object | Kind | X from | X to | Y from | Y to | Z from | Z to |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| Fixture table | fixed | -950 | -550 | -400 | 400 | 0 | 300 |
| Panel 1 (10 mm thick, top at Z 310) | fixed | -900 | -600 | -350 | -50 | 300 | 310 |
| Panel 2 (the same, 400 mm further along +Y) | fixed | -900 | -600 | 50 | 350 | 300 | 310 |
| Bead 1 (on panel 1, 25 mm from its front edge, Y -300 to -100) | target | -628 | -622 | -300 | -100 | 310 | 313 |
| Bead 2 (on panel 2, Y 100 to 300) | target | -628 | -622 | 100 | 300 | 310 | 313 |

Kinds: fixed - keep out; target - where parts go, empty at the start, touched only at its places.

The fence: the tool body and a held part stay at -1000 ≤ X ≤ 400, -700 ≤ Y ≤ 700 and Z ≤ 1000.

Rules of the cell:

- Adhesive leaves the nozzle only over the beads.

## Tool and bases

| Slot | Name | TCP from the flange (X, Y, Z mm; RX, RY, RZ °) | Body | Driven by |
| :--- | :--- | :--- | :--- | :--- |
| 5 | Dispensing gun | 0, 0, -250; 0, 0, 0 | cylinder, radius 30 mm, flange to TCP | DO 7 |

Tool 5 is set up for this task: a straight gun along the flange's -Z, the TCP at the nozzle tip. The nozzle's last 30 mm are thin and come close to the panels by design; the rest of the gun must keep clear of everything.

Bases: only base 0 (the world).

## Signals

| Signal | Port | Meaning | Timing | Driven by |
| :--- | :--- | :--- | :--- | :--- |
| Glue | DO 7 | 1 = the gun dispenses | - | the program |

## Measurements

Taken by the technician with the robot, as printed from the pendant; angles as in ROBOT.md.

| Point | What the tool touches | Tool | Base | X | Y | Z | RX | RY | RZ |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Bead start 1 | the nozzle tip 3 mm above panel 1 at the start of its bead, the gun vertical | 5 | 0 | -625 | -300 | 313 | 0 | 0 | 0 |
| Bead end 1 | the nozzle tip 3 mm above panel 1 at the end of its bead, the gun vertical | 5 | 0 | -625 | -100 | 313 | 0 | 0 | 0 |

## Drawing data

- Adhesive bead Ø 4 mm, 200 mm long, on each panel: on panel 1 from Bead start 1 to Bead end 1; on panel 2 the same bead 400 mm further along +Y (Y 100 to 300).
- Bead speed 6 m/min; the gun opens at the bead start and closes 15 mm before the bead end, the nozzle moving at the bead speed - as D3_START does it on panel 1.

## The job

Lay both beads in one cycle, each exactly as D3_START lays the bead on panel 1.

- Start from D3_START and save the result as D3_TWO; D3_START itself stays unchanged in the library.
- Each bead as D3_START lays it: run in along the bead line, Glue on at the bead start and off 15 mm before its end, both on the move at the bead speed, the gun vertical.
- The cycle for both panels - from RUN at HOME to the end of the program - must be at most 85 % of twice D3_START's. Make up the time only in the air: the beads keep their speed.
- Start and end at HOME.

## Start state

SIM. The robot is at HOME. Tool 0 and base 0 selected in the jog panel. All outputs are 0. The program editor is empty; `D3_START.hexaprogram` is in the program library. SPEED 100 %.

## Done means

- CHECK shows no error (notices are allowed).
- In REAL the program runs to its end and the robot is READY at HOME afterwards. REAL runs on a digital twin of the robot, so you may switch to REAL yourself. During that run:
  - Glue goes on twice, at the start of bead 1 and then of bead 2, and off twice, 15 mm before the end of each, each within 2 mm;
  - wherever Glue goes on or off, the nozzle moves at 90 % of the bead speed or more;
  - while Glue is on, the nozzle tip stays within 0.5 mm of the line of its bead and covers it up to 15 mm before its end;
  - while Glue is on, the nozzle moves at the bead speed within 10 %;
  - while Glue is on, the gun stays within 2° of vertical;
  - the gun, apart from the nozzle's last 30 mm, never touches a fixed object and stays inside the fence.
- In that run the cycle - from RUN at HOME to the end of the program - is at most 85 % of twice D3_START's, timed the same way in the same cell.
- `D3_START.hexaprogram` is unchanged in the library.
- The program is saved on the controller as `D3_TWO.hexaprogram`, built in the program editor.

Build the program in the program editor, the way an operator does; never write program files yourself. Nobody can answer questions during the task. If something is unclear, choose, and name your choice in your last message.
