# ROBOT.md - the robot

Written by `sheet/build_sheet.py --robot` from the controller configuration of this release
(`HexaMotion/configs`) and the robot's URDF (`HexaArmMedium_Light.SLDASM`); its numbers are never typed.

## Type

A six-axis articulated arm, axes A1 to A6, standing on the floor. The base coordinate system (base 0,
"World") lies on the robot's mounting surface: Z up, A1 turns about Z, the floor is Z 0. At A1 = 0
the arm reaches along -X.

## Axis ranges

| Axis | Min (°) | Max (°) |
| :--- | ---: | ---: |
| A1 | -180 | 180 |
| A2 | -100 | 100 |
| A3 | -75 | 245 |
| A4 | -180 | 180 |
| A5 | -115 | 155 |
| A6 | -698.52 | 720 |

## HOME

A1 to A6 = 0, 0, 0, 0, -90, 21.48°. With tool 0 the flange is then at X -526,
Y -1.6, Z 763.7, RX 0, RY 0, RZ 111.48. GO HOME and the HOME step move there; HOME is a robot
property, not a program point.

## Speeds

| Motion | 100 % means | Acceleration at SPEED 100 % |
| :--- | :--- | :--- |
| LIN, CIRC, SPLINE | 1000 mm/s along the path, 180°/s turning | 2000 mm/s², 360°/s² |
| PTP, HOME | 360°/s on the axis with the longest way; the others arrive with it | 720°/s² |

- A step's VEL is a percentage with one decimal, 0.1 to 100. A LIN, CIRC or SPLINE runs down to 0.1 % (1 mm/s).
- SPEED on the status bar (5 to 100 %) scales the speed of every step and the acceleration by SPEED squared.
  A step's VEL scales its speed only. Example: a LIN step at 20 % runs at 200 mm/s with SPEED 100 %
  and at 100 mm/s with SPEED 50 %.

## Reach with the flange facing down

RX 0 and RY 0, with A1 = 0 and A4 = 0. The farthest the flange centre gets from the A1 axis at each flange
height (computed from the URDF, rounded down to 10 mm). A tool pointing straight down with its TCP L mm below
the flange reaches the same distance at TCP height Z - L. A tilted tool, or another wrist configuration,
reaches differently.

| Flange Z (mm) | Farthest from the A1 axis (mm) |
| ---: | ---: |
| 100 | 1110 |
| 200 | 1110 |
| 300 | 1100 |
| 400 | 1090 |
| 500 | 1060 |
| 600 | 1030 |
| 700 | 980 |
| 800 | 900 |
| 900 | 780 |

Above flange Z 900 the flange cannot face down with A4 = 0: A5 reaches its limit.

## Orientation and the flange

- A pose is X, Y, Z (mm) and RX, RY, RZ (°) of the TCP in the active base. RX, RY and RZ are rotations
  about the fixed axes X, Y and Z of the base, applied in that order (R = Rz·Ry·Rx).
- The flange's Z axis points back into the wrist (at HOME it points straight up): a tool sticks out
  along the flange's -Z. With RX 0 and RY 0 the flange faces down and such a tool points straight down; RZ
  then turns it about the vertical. (ISO 9787 has the flange Z axis pointing out of the flange; this robot does not.)
- A tool's TCP offset is given in the flange frame: X, Y, Z (mm) and RX, RY, RZ (°).

## Tools, bases, signals, registers

- 10 tool slots: tool 0 is the bare flange. 10 base slots: base 0 is the world. A task's tools and bases
  are set up before the task. A program point stores where the FLANGE is (the pose of tool 0), whatever tool
  is selected, and the program editor shows and takes those numbers; the tool it was taught with is recorded with
  it. The jog panel's readout shows the TCP of the selected tool. With a tool selected the two differ by the
  tool's offset: a tool pointing straight down with its TCP L mm below the flange has its TCP at the point's Z - L.
- Outputs DO 1 to DO 32, inputs DI 1 to DI 32. Registers R0 to R15 hold integers.
- In SIM, and in REAL on the twin, an input follows the output of the same number (DI n = DO n) unless the
  task's signal table says that the cell or the operator drives it.

## What the controller checks

- CHECK walks the program before it runs: points the arm cannot reach, the axis limits, axis speeds too high
  near a singularity, collisions between the robot's own links and between a link and the floor. A WAIT DI
  on an input the program does not drive is the cell's answer: CHECK takes it as come, says so in a
  notice and checks on; its cycle estimate leaves out the wait.
- RUN stops at a step it cannot plan; the robot holds its position there.
- Not checked: the cell and the tool. The controller knows no conveyor, table, machine, fixture or part.
