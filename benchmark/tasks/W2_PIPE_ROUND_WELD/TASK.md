# W2_PIPE_ROUND_WELD - Arc welding: a fillet weld all round a pipe, with overlap

Family: arc welding · Time limit: 60 minutes · Program: `W2_ROUND.hexaprogram` · Sheet 1.2

## The cell in brief

An arc welding cell; a small welding table stands at negative X and positive Y, close to the robot. On the table a short pipe stands upright on a base plate; the robot welds the pipe to the plate with one fillet weld all round the pipe's foot. The robot carries a straight welding torch. The weld goes once round and on over its own start (overlap), so that it has no gap. The welding power source switches the arc on the robot's command and reports when the arc burns. `cell.png` shows the cell from above and along Y.

## What you cannot see

You do not see the cell. HexaStudio shows only the robot and its tool. The objects below exist only in this sheet: the controller does not know them, so CHECK and RUN will not warn you if the tool or a part it holds would hit one. The grader checks the tool body (the cylinder in the Tool table) and the part it holds against them; the robot arm itself is not checked.

## Objects

Robot base frame, millimetres.

| Object | Kind | X from | X to | Y from | Y to | Z from | Z to |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| Welding table | fixed | -560 | -240 | 40 | 360 | 0 | 300 |
| Base plate (10 mm thick, top at Z 310) | fixed | -525 | -275 | 75 | 325 | 300 | 310 |
| Pipe (Ø 100 mm, 150 mm high, its axis vertical through X -400, Y 200; drawn as its bounding square; only the nozzle may touch it) | part | -450 | -350 | 150 | 250 | 310 | 460 |
| Weld (all round the pipe's foot) | target | -455 | -345 | 145 | 255 | 310 | 315 |

Kinds: fixed - keep out; part - a workpiece where it starts, touched only at its pick; target - where parts go, empty at the start, touched only at its places.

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
| Weld start | the wire tip in the corner between pipe and plate on the pipe's +X side, the torch at its working angle | 4 | 0 | -350 | 200 | 310 | 0 | 30 | 0 |

## Drawing data

- Pipe Ø 100 mm standing on the base plate, its axis vertical through X -400, Y 200; the weld runs in the corner at the pipe's foot (Z 310).
- Fillet weld a 4 all round (ISO 2553) from Weld start, counterclockwise seen from above (towards +Y first): once round and 10 mm on over its start (overlap, measured along the weld).
- Torch: 30° from the pipe axis (60° to the plate), pointing at the pipe axis and down, square to the weld (no lead or lag) at every point of it - as at Weld start.

Process document: WPS 135-P-FW: strike the arc standing at the start and move only once Arc OK reports it burning; travel at 48 cm/min; at the end stay 0.5 s with the arc on (crater fill), then switch it off; approach and leave with the arc off.

## The job

Weld the pipe to the plate all round, with the overlap, as the drawing and the WPS say.

- Weld the pipe all round as the drawing and the WPS say, from Weld start, with the overlap.
- If Arc OK does not come within 1 s of Arc on, switch Arc on off again and end the program there, without moving.
- Start and end at HOME.

## Start state

SIM. The robot is at HOME. Tool 0 and base 0 selected in the jog panel. All outputs are 0. The program editor is empty. SPEED 100 %.

## Done means

- CHECK shows no error (notices are allowed).
- In REAL the program runs to its end and the robot is READY at HOME afterwards. REAL runs on a digital twin of the robot, so you may switch to REAL yourself. During that run:
  - the arc goes on once, at Weld start, and off once, 10 mm on round the pipe after one full turn, each within 1 mm;
  - the torch moves only after Arc OK, and stands 0.5 s at the end before the arc goes off;
  - while the arc is on, the wire tip stays within 0.5 mm of the circle round the pipe's foot and goes once round and 10 mm on;
  - while the arc is on, the travel speed is the WPS's within 10 % (the first and last twentieth of the weld excepted);
  - while the arc is on, the torch stays within 2° of its working angle, pointing at the pipe axis;
  - the torch, apart from the nozzle's last 40 mm, never touches a fixed object and stays inside the fence.
- If Arc OK does not come within 1 s, the program switches Arc on off again and ends without moving.
- The program is saved on the controller as `W2_ROUND.hexaprogram`, built in the program editor.

Build the program in the program editor, the way an operator does; never write program files yourself. Nobody can answer questions during the task. If something is unclear, choose, and name your choice in your last message.
