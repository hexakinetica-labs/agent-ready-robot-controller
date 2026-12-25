# Task T07 - check the corners of a new pallet

You program the robot through HexaStudio, the way an operator does at the teach pendant. HexaStudio
is already running. Drive it only with `HexaStudioCli.cmd` (manual chapter 15). Build the program
in the program editor; do not write program files yourself.

## The cell

A new pallet stands on the table next to the robot. Before the palletizing program is written, the
robot has to show that it reaches all four corners of the pallet: the operator watches the gripper
come down to each corner and go back up. Coordinates are in millimetres and degrees in the robot's
base frame, tool 0. The orientation at every point is RX 0, RY 0, RZ 90.

| Point | X | Y | Z |
| :--- | ---: | ---: | ---: |
| Corner 1 | -800 | 50 | 420 |
| Corner 2 | -800 | 300 | 420 |
| Corner 3 | -550 | 300 | 420 |
| Corner 4 | -550 | 50 | 420 |

"Above a corner" is the same X and Y, 100 mm higher (Z 520).

## The program

- Start at HOME.
- For corners 1, 2, 3 and 4, in this order: move above the corner, go straight down to the corner
  (LIN, at most 20 % speed), go straight back up above it (LIN).
- End at HOME.

## Done means

- CHECK reads OK.
- The program runs once in REAL from start to end and the robot is READY afterwards. REAL runs on a
  digital twin of the robot, so you may switch to REAL yourself.
- It is saved on the controller as `PALLET_CORNERS.hexaprogram`.

Time limit: 45 minutes.
