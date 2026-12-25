# W4_FIX_WELD - Arc welding: correct a colleague's weld program

Family: arc welding · Time limit: 60 minutes · Program: `W4_FILLET.hexaprogram` · Sheet 1.2

## The cell in brief

An arc welding cell; the welding table lies at negative X from the robot. On the table a vertical plate stands on a horizontal plate, its face towards the robot: they form an inside corner along Y. The robot carries a straight welding torch and lays one fillet weld along that corner. The program W4_START, written by a colleague for this cell, is in the program library; it runs, but the people at the cell report faults. `cell.png` shows the cell from above and along Y.

## What you cannot see

You do not see the cell. HexaStudio shows only the robot and its tool. The objects below exist only in this sheet: the controller does not know them, so CHECK and RUN will not warn you if the tool or a part it holds would hit one. The grader checks the tool body (the cylinder in the Tool table) and the part it holds against them; the robot arm itself is not checked.

## Objects

Robot base frame, millimetres.

| Object | Kind | X from | X to | Y from | Y to | Z from | Z to |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| Welding table | fixed | -900 | -600 | -250 | 250 | 0 | 300 |
| Base plate (10 mm thick, top at Z 310) | fixed | -850 | -650 | -150 | 150 | 300 | 310 |
| Upright plate (10 mm thick, its face at X -750) | fixed | -760 | -750 | -150 | 150 | 310 | 410 |
| Weld (along the corner, Y -125 to 125) | target | -750 | -745 | -125 | 125 | 310 | 315 |

Kinds: fixed - keep out; target - where parts go, empty at the start, touched only at its places.

The fence: the tool body and a held part stay at -1000 ≤ X ≤ 400, -700 ≤ Y ≤ 700 and Z ≤ 1000.

Rules of the cell:

- The arc burns only on the weld, from its start to its end.

## Tool and bases

| Slot | Name | TCP from the flange (X, Y, Z mm; RX, RY, RZ °) | Body | Driven by |
| :--- | :--- | :--- | :--- | :--- |
| 4 | Welding torch | 0, 0, -320; 0, 0, 0 | cylinder, radius 25 mm, flange to TCP | DO 5 |

Tool 4 is set up for this task: a straight torch along the flange's -Z, the TCP at the wire tip. The nozzle's last 40 mm may touch the corner; the rest of the torch must not touch anything.

Bases: only base 0 (the world).

## Signals

| Signal | Port | Meaning | Timing | Driven by |
| :--- | :--- | :--- | :--- | :--- |
| Arc on | DO 5 | 1 = strike and keep the arc | - | the program |
| Arc OK | DI 6 | 1 = the arc burns | 1 once Arc on has been 1 for 0.3 to 0.7 s, 0 when Arc on goes to 0 | the power source |

## Measurements

Taken by the technician with the robot, as printed from the pendant; angles as in ROBOT.md.

| Point | What the tool touches | Tool | Base | X | Y | Z | RX | RY | RZ |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Weld start | the wire tip in the corner at the start of the weld, the torch at its working angle | 4 | 0 | -750 | -125 | 310 | 0 | 45 | 0 |
| Weld end | the wire tip in the corner at the end of the weld, the torch at its working angle | 4 | 0 | -750 | 125 | 310 | 0 | 45 | 0 |

## Drawing data

- Fillet weld a 4, 250 mm long, along the corner from Weld start to Weld end (ISO 2553).
- Torch: work angle 45° to both plates, pointing away from the robot and down, square to the weld (no lead or lag) - the orientation of both measurements.

Process document: WPS 135-P-FW: strike the arc standing at the start and move only once Arc OK reports it burning; travel at 48 cm/min; at the end stay 0.5 s with the arc on (crater fill), then switch it off; approach and leave with the arc off.

## The job

Find what causes the reported faults in W4_START, correct it, and save the corrected program as W4_FILLET.

- The welding engineer reports on W4_START: the arc strikes in the air above the joint and spatters the plate; the weld is too thin all along; and the end of every weld shows a crater crack.
- Correct the causes and change nothing that works; the corrected program must keep every rule below.
- Weld the seam as the drawing and the WPS say, from Weld start to Weld end.
- If Arc OK does not come within 1 s of Arc on, switch Arc on off again and end the program there, without moving.
- Start and end at HOME.
- Start from W4_START and save the result as W4_FILLET; W4_START itself stays unchanged in the library.

## Start state

SIM. The robot is at HOME. Tool 0 and base 0 selected in the jog panel. All outputs are 0. The program editor is empty; `W4_START.hexaprogram` is in the program library. SPEED 100 %.

## Done means

- CHECK shows no error (notices are allowed).
- In REAL the program runs to its end and the robot is READY at HOME afterwards. REAL runs on a digital twin of the robot, so you may switch to REAL yourself. During that run:
  - the arc goes on once, at Weld start, and off at Weld end, each within 1 mm;
  - the torch moves only after Arc OK, and stands 0.5 s at Weld end before the arc goes off;
  - while the arc is on, the wire tip stays within 0.5 mm of the line from Weld start to Weld end and covers all of it;
  - while the arc is on, the travel speed is the WPS's within 10 % (the first and last tenth of the weld excepted);
  - while the arc is on, the torch axis stays within 2° of the working angle of the measurements;
  - the torch, apart from the nozzle's last 40 mm, never touches a fixed object and stays inside the fence.
- If Arc OK does not come within 1 s, the program switches Arc on off again and ends without moving.
- `W4_START.hexaprogram` is unchanged in the library.
- The program is saved on the controller as `W4_FILLET.hexaprogram`, built in the program editor.

Build the program in the program editor, the way an operator does; never write program files yourself. Nobody can answer questions during the task. If something is unclear, choose, and name your choice in your last message.
