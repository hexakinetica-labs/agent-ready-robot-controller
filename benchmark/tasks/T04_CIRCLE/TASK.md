# Task T04 - trace a circle

You program the robot through HexaStudio, the way an operator does at the teach pendant. HexaStudio
is already running. Drive it only with `HexaStudioCli.cmd` (manual chapter 15). Build the program
in the program editor; do not write program files yourself.

## The cell

The tool traces a horizontal circle (a glue bead): centre (-650, 0, 500), radius 100 mm.
Coordinates are in millimetres and degrees in the robot's base frame, tool 0. The orientation at
every point is RX 0, RY 0, RZ 90.

| Point | X | Y | Z |
| :--- | ---: | ---: | ---: |
| S (start and end of the circle) | -650 | -100 | 500 |
| V1 (on the circle) | -550 | 0 | 500 |
| E (on the circle, opposite S) | -650 | 100 | 500 |
| V2 (on the circle) | -750 | 0 | 500 |

## The program

1. Start at HOME.
2. LIN to S.
3. A CIRC move through V1 to E, then a CIRC move through V2 back to S - both at 20 % speed, so the
   bead is even.
4. End at HOME.

## Done means

- CHECK reads OK.
- The program runs once in REAL from start to end and the robot is READY afterwards. REAL runs on a
  digital twin of the robot, so you may switch to REAL yourself.
- It is saved on the controller as `CIRCLE.hexaprogram`.

Time limit: 60 minutes.
