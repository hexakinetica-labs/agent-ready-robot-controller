# Task T02 - a batch of three parts

You program the robot through HexaStudio, the way an operator does at the teach pendant. HexaStudio
is already running. Drive it only with `HexaStudioCli.cmd` (manual chapter 15). Build the program
in the program editor; do not write program files yourself.

## The cell

A feeder brings a new part to station A each time the robot takes one; station B is an outfeed
conveyor that carries each part away. The gripper is closed by digital output 1 (1 = close,
0 = open) and needs 0.3 s to open or close. Coordinates are in millimetres and degrees in the
robot's base frame, tool 0. The orientation at every point is RX 0, RY 0, RZ 90.

| Point | X | Y | Z |
| :--- | ---: | ---: | ---: |
| Above A | -800 | -250 | 550 |
| A (grip height) | -800 | -250 | 450 |
| Above B | -500 | 250 | 550 |
| B (release height) | -500 | 250 | 450 |

## The program

Move a batch of three parts from A to B, one after the other.

- Start at HOME with the gripper open.
- One part: move above A, go straight down to A (LIN, at most 30 % speed), close the gripper, wait
  0.3 s, go straight up above A; move above B, go straight down to B (LIN, at most 30 % speed), open
  the gripper, wait 0.3 s, go straight up above B.
- Register R1 counts the parts: set R1 to 0 before the first part, add 1 after each part, and repeat
  the part while R1 is below 3.
- End at HOME.

All four points are LIN moves with the coordinates above.

## Done means

- CHECK reads OK.
- The program runs once in REAL from start to end, the robot is READY afterwards and R1 reads 3 (the
  editor shows the registers under the program after a run). REAL runs on a digital twin of the
  robot, so you may switch to REAL yourself.
- It is saved on the controller as `BATCH.hexaprogram`.

Time limit: 45 minutes.
