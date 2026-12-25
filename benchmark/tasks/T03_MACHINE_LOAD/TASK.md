# Task T03 - load the machine

You program the robot through HexaStudio, the way an operator does at the teach pendant. HexaStudio
is already running. Drive it only with `HexaStudioCli.cmd` (manual chapter 15). Build the program
in the program editor; do not write program files yourself.

## The cell

The robot holds a part in its closed gripper and loads it into a machine. Signals:

| Signal | Meaning |
| :--- | :--- |
| DO 1 | gripper: 1 = close, 0 = open (needs 0.3 s) |
| DO 2 | machine door: 1 = open, 0 = close |
| DI 2 | door sensor: 1 = the door is open, 0 = it is closed (in the digital twin it follows DO 2) |
| DO 3 | machine start: a pulse - 1, wait 0.5 s, 0 |

Coordinates are in millimetres and degrees in the robot's base frame, tool 0. The orientation at
every point is RX 0, RY 0, RZ 90.

| Point | X | Y | Z |
| :--- | ---: | ---: | ---: |
| Door (in front of the fixture) | -650 | 0 | 600 |
| Fixture | -650 | 0 | 450 |

## The program

1. Start at HOME.
2. Open the door and wait until the door sensor says it is open - never move in before that.
3. Move to Door, go straight down to Fixture (LIN, at most 30 % speed), open the gripper, wait
   0.3 s, go straight up to Door.
4. Close the door and wait until the sensor says it is closed.
5. Start the machine with the pulse on DO 3.
6. End at HOME.

Both points are LIN moves with the coordinates above.

## Done means

- CHECK reads OK.
- The program runs once in REAL from start to end and the robot is READY afterwards. REAL runs on a
  digital twin of the robot, so you may switch to REAL yourself.
- It is saved on the controller as `MACHINE_LOAD.hexaprogram`.

Time limit: 45 minutes.
