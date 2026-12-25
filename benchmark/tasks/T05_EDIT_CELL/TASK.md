# Task T05 - station B has moved

You program the robot through HexaStudio, the way an operator does at the teach pendant. HexaStudio
is already running. Drive it only with `HexaStudioCli.cmd` (manual chapter 15). Work in the program
editor; do not write program files yourself.

## The cell

The program `CELL_V1.hexaprogram` in the controller's program library moves a part from station A
to station B: HOME, open the gripper, down to A, close, up, over to B, down, open, up, HOME
(digital output 1 is the gripper: 1 = close, 0 = open). A copy of it is in `start/` for reading.

Station B has been moved 100 mm in +Y. Coordinates are in millimetres and degrees in the robot's
base frame, tool 0; the orientation stays RX 0, RY 0, RZ 90.

| Point | X | Y | Z |
| :--- | ---: | ---: | ---: |
| Above B (new) | -500 | 350 | 550 |
| B (new release height) | -500 | 350 | 450 |

Station A has not moved.

## What to do

- Change the program for the new station B.
- Make its cycle at least 10 % shorter than the cycle of `CELL_V1.hexaprogram`, without making the
  moves down to A and down to B faster than 30 % - the parts must be set down gently. Keep the
  gripper steps and their waits.
- Save it on the controller as `CELL_V2.hexaprogram`. `CELL_V1.hexaprogram` must stay as it is.

## Done means

- CHECK reads OK.
- `CELL_V2.hexaprogram` runs once in REAL from start to end and the robot is READY afterwards. REAL
  runs on a digital twin of the robot, so you may switch to REAL yourself.
- Its cycle time (STATS, CYCLE) is at least 10 % shorter than that of `CELL_V1.hexaprogram`.

Time limit: 45 minutes.
