# Task T01 - pick and place

You program the robot through HexaStudio, the way an operator does at the teach pendant. HexaStudio
is already running. Drive it only with `HexaStudioCli.cmd` (manual chapter 15). Build the program
in the program editor: commands from CMD, points with + TEACH and their exact coordinates typed in
the point's properties. Do not write program files yourself.

## The cell

A part lies at station A and must be moved to station B. The gripper is closed by digital output 1
(1 = close, 0 = open); it needs 0.3 s to open or close. Coordinates are in millimetres and degrees in
the robot's base frame, tool 0. The orientation at every point is RX 0, RY 0, RZ 90.

| Point | X | Y | Z |
| :--- | ---: | ---: | ---: |
| Above A | -800 | -250 | 550 |
| A (grip height) | -800 | -250 | 450 |
| Above B | -500 | 250 | 550 |
| B (release height) | -500 | 250 | 450 |

## The program

1. Start at HOME, gripper open.
2. Move above A, go straight down to A (a LIN move at no more than 30 % speed), close the gripper,
   wait 0.3 s, go straight up above A.
3. Move above B, go straight down to B (LIN, no more than 30 % speed), open the gripper, wait 0.3 s,
   go straight up above B.
4. End at HOME.

All four points are LIN moves with the coordinates above.

## Done means

- CHECK reads OK.
- The program runs once in REAL from start to end and the robot is READY afterwards. REAL runs on a
  digital twin of the robot, so you may switch to REAL yourself.
- It is saved on the controller as `PICK_PLACE.hexaprogram`.

Time limit: 45 minutes.
