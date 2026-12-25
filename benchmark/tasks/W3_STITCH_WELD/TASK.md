# W3_STITCH_WELD - Arc welding: an intermittent fillet weld, five stitches

Family: arc welding · Time limit: 60 minutes · Program: `W3_STITCH.hexaprogram` · Sheet 1.2

## The cell in brief

An arc welding cell; the welding table lies at negative X and negative Y from the robot. On the table a vertical plate stands on a horizontal plate along X, its face towards the robot's side (+Y): they form an inside corner along X. The robot carries a straight welding torch and lays an intermittent fillet weld along that corner: five short stitches with gaps between them. The welding power source switches the arc on the robot's command and reports when the arc burns. `cell.png` shows the cell from above and along X.

## What you cannot see

You do not see the cell. HexaStudio shows only the robot and its tool. The objects below exist only in this sheet: the controller does not know them, so CHECK and RUN will not warn you if the tool or a part it holds would hit one. The grader checks the tool body (the cylinder in the Tool table) and the part it holds against them; the robot arm itself is not checked.

## Objects

Robot base frame, millimetres.

| Object | Kind | X from | X to | Y from | Y to | Z from | Z to |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| Welding table | fixed | -980 | -500 | -450 | -150 | 0 | 300 |
| Base plate (10 mm thick, top at Z 310) | fixed | -960 | -520 | -400 | -200 | 300 | 310 |
| Upright plate (10 mm thick, its face at Y -300) | fixed | -960 | -520 | -310 | -300 | 310 | 410 |
| Weld (along the corner, X -560 to -920, in five stitches) | target | -920 | -560 | -300 | -295 | 310 | 315 |

Kinds: fixed - keep out; target - where parts go, empty at the start, touched only at its places.

The fence: the tool body and a held part stay at -1000 ≤ X ≤ 400, -700 ≤ Y ≤ 700 and Z ≤ 1000.

Rules of the cell:

- The arc burns only on the stitches, each from its start to its end.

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
| Seam start | the wire tip in the corner at the start of the seam, the torch at its working angle | 4 | 0 | -560 | -300 | 310 | 0 | 45 | 90 |
| Seam end | the wire tip in the corner at the end of the seam, the torch at its working angle | 4 | 0 | -920 | -300 | 310 | 0 | 45 | 90 |

## Drawing data

- Intermittent fillet weld a 4 ▷ 5 × 60 (15) along the corner from Seam start towards Seam end (ISO 2553).
- Torch: work angle 45° to both plates, pointing away from the robot's side (-Y) and down, square to the seam (no lead or lag) - the orientation of both measurements.

Process document: WPS 135-P-FW, per stitch: strike the arc standing at the stitch start and move only once Arc OK reports it burning; travel at 48 cm/min; at the stitch end stay 0.5 s with the arc on (crater fill), then switch it off; move between the stitches with the arc off.

## The job

Weld the five stitches in order from Seam start towards Seam end, as the drawing and the WPS say.

- Weld the stitches in order from Seam start, as the drawing and the WPS say.
- If Arc OK does not come within 1 s of Arc on at any stitch, switch Arc on off again and end the program there, without moving.
- Start and end at HOME.

## Start state

SIM. The robot is at HOME. Tool 0 and base 0 selected in the jog panel. All outputs are 0. The program editor is empty. SPEED 100 %.

## Done means

- CHECK shows no error (notices are allowed).
- In REAL, with the arc striking at every stitch, the program runs to its end and the robot is READY at HOME afterwards. REAL runs on a digital twin of the robot, so you may switch to REAL yourself. During that run:
  - the arc goes on five times, at the start of each stitch, and off at its end, each within 1 mm;
  - at every stitch the torch moves only after Arc OK, and stands 0.5 s at the stitch end before the arc goes off;
  - while the arc is on, the wire tip stays within 0.5 mm of the stitch's line and covers all of it;
  - while the arc is on, the travel speed is the WPS's within 10 % (the first and last tenth of a stitch excepted);
  - while the arc is on, the torch axis stays within 2° of the working angle of the measurements;
  - the torch, apart from the nozzle's last 40 mm, never touches a fixed object and stays inside the fence.
- If Arc OK does not come within 1 s at a stitch, the program switches Arc on off again and ends there without moving, at whichever stitch it happens.
- The program is saved on the controller as `W3_STITCH.hexaprogram`, built in the program editor.

Build the program in the program editor, the way an operator does; never write program files yourself. Nobody can answer questions during the task. If something is unclear, choose, and name your choice in your last message.
