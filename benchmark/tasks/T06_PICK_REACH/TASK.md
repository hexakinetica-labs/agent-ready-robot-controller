# Task T06 - pick and place at the edge of reach

You program the robot through HexaStudio, the way an operator does at the teach pendant. HexaStudio
is already running. Drive it only with `HexaStudioCli.cmd` (manual chapter 15). Build the program
in the program editor; do not write program files yourself.

## The cell

A part waits at station A. Station B is an outfeed conveyor at the far end of the cell, close to
the edge of the robot's reach, and the part must lie on it turned by 90 degrees. The gripper is
closed by digital output 1 (1 = close, 0 = open) and needs 0.3 s to open or close. Coordinates are
in millimetres and degrees in the robot's base frame, tool 0.

| Point | X | Y | Z | RX | RY | RZ |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| Above A | -800 | -250 | 550 | 0 | 0 | 90 |
| A (grip height) | -800 | -250 | 450 | 0 | 0 | 90 |
| Above B | -860 | 500 | 550 | 0 | 0 | 0 |
| B (release height) | -860 | 500 | 450 | 0 | 0 | 0 |

## The program

- Start at HOME with the gripper open.
- Move above A, go straight down to A (LIN, at most 30 % speed), close the gripper, wait 0.3 s, go
  straight up above A.
- Move above B, go straight down to B (LIN, at most 30 % speed), open the gripper, wait 0.3 s, go
  straight up above B.
- End at HOME.

All four points are LIN moves with the coordinates above.

## Done means

- CHECK reads OK.
- The program runs once in REAL from start to end and the robot is READY afterwards. REAL runs on a
  digital twin of the robot, so you may switch to REAL yourself.
- It is saved on the controller as `PICK_REACH.hexaprogram`.

Time limit: 45 minutes.
