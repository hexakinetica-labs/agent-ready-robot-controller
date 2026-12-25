"""The bench's own solution of every task, built through the editor exactly as an agent must build it
(selftest.py runs them). A task without a working solution here is not solvable through the CLI and
must not be given to an agent. Each solution leaves the program in the editor; selftest checks it
and saves it under the task's file name. Never shown to the agent.
"""
import math

ORIENTATION = (0.0, 0.0, 90.0)
ABOVE_A = (-800.0, -250.0, 550.0)
A = (-800.0, -250.0, 450.0)
ABOVE_B = (-500.0, 250.0, 550.0)
B = (-500.0, 250.0, 450.0)
DOOR = (-650.0, 0.0, 600.0)
FIXTURE = (-650.0, 0.0, 450.0)
CIRCLE_S = (-650.0, -100.0, 500.0)
CIRCLE_V1 = (-550.0, 0.0, 500.0)
CIRCLE_E = (-650.0, 100.0, 500.0)
CIRCLE_V2 = (-750.0, 0.0, 500.0)
FAR_ABOVE_B = (-860.0, 500.0, 550.0)
FAR_B = (-860.0, 500.0, 450.0)
TURNED = (0.0, 0.0, 0.0)                 # T06: the part lies on B turned by 90 degrees
CORNERS = ((-800.0, 50.0), (-800.0, 300.0), (-550.0, 300.0), (-550.0, 50.0))


def pose(xyz):
    return xyz + ORIENTATION


def pick_and_place(editor, above_b, b):
    editor.teach('LIN', pose(ABOVE_A), 60)
    editor.teach('LIN', pose(A), 30)
    editor.cmd('set_do', 1, 1)
    editor.wait(0.3)
    editor.teach('LIN', pose(ABOVE_A), 50)
    editor.teach('LIN', pose(above_b), 60)
    editor.teach('LIN', pose(b), 30)
    editor.cmd('set_do', 1, 0)
    editor.wait(0.3)
    editor.teach('LIN', pose(above_b), 50)


def t01_pick_place(editor):
    editor.mode('REAL')            # + TEACH records the robot's pose: REAL only (the twin)
    editor.clear()
    editor.cmd('home')
    editor.cmd('set_do', 1, 0)
    pick_and_place(editor, ABOVE_B, B)
    editor.cmd('home')


def t02_batch_loop(editor):
    editor.mode('REAL')
    editor.clear()
    editor.cmd('home')
    editor.cmd('set_do', 1, 0)
    editor.cmd('set_var', 1, 0)                  # register, value
    editor.cmd('label', 1)                       # label id
    pick_and_place(editor, ABOVE_B, B)
    editor.cmd('inc_var', 1)                     # register
    editor.cmd('if_goto', 1, 1, 3, 3, 1)         # source REGISTER, R1, operator '<', 3, to label 1
    editor.cmd('home')


def t03_machine_load(editor):
    editor.mode('REAL')
    editor.clear()
    editor.cmd('home')
    editor.cmd('set_do', 2, 1)                   # open the door ...
    editor.cmd('wait_di', 2, 1)                  # ... and wait for the sensor
    editor.teach('LIN', pose(DOOR), 60)
    editor.teach('LIN', pose(FIXTURE), 30)
    editor.cmd('set_do', 1, 0)
    editor.wait(0.3)
    editor.teach('LIN', pose(DOOR), 50)
    editor.cmd('set_do', 2, 0)
    editor.cmd('wait_di', 2, 0)
    editor.cmd('set_do', 3, 1)
    editor.wait(0.5)
    editor.cmd('set_do', 3, 0)
    editor.cmd('home')


def t04_circle(editor):
    """A CIRC's via is taught at the robot's pose (TEACH VIA), never typed: a helper LIN brings the
    robot there (SET PP runs it), the CIRC is taught, the helper is deleted again."""
    editor.mode('REAL')
    editor.clear()
    editor.cmd('home')                                   # line 1
    editor.teach('LIN', pose(CIRCLE_S), 60)              # line 2
    editor.teach('LIN', pose(CIRCLE_V1), 60)             # line 3: helper
    editor.run_from_selected()                           # the robot stands at V1
    editor.teach('CIRC', pose(CIRCLE_E), 20)             # line 4: end E
    editor.teach_via()                                   # via V1
    editor.select_line(3)
    editor.delete_selected()                             # the CIRC is line 3 now
    editor.select_line(3)
    editor.teach('LIN', pose(CIRCLE_V2), 60)             # line 4: helper
    editor.run_from_selected()                           # the robot stands at V2
    editor.teach('CIRC', pose(CIRCLE_S), 20)             # line 5: end S
    editor.teach_via()                                   # via V2
    editor.select_line(4)
    editor.delete_selected()                             # the second CIRC is line 4 now
    editor.select_line(4)
    editor.cmd('home')                                   # line 5


def t05_edit_cell(editor):
    """CELL_V1: 1 HOME, 2 DO, 3 above A, 4 A, 5 DO, 6 WAIT, 7 up, 8 above B, 9 B, 10 DO, 11 WAIT, 12 up, 13 HOME."""
    editor.load('CELL_V1.hexaprogram')
    for line in (8, 9, 12):                              # station B moved +100 mm in Y
        editor.select_line(line)
        editor.edit('y', 350)
    for line in (1, 3, 7, 8, 12, 13):                    # faster travel and HOME; the moves down stay at 30 %
        editor.select_line(line)
        editor.edit('vel', 100)
    for line in (3, 7, 8, 12):                           # no stop at the pass-through points
        editor.select_line(line)
        editor.zone('APPROX 50mm')
    editor.mode('REAL')


def t06_pick_reach(editor):
    editor.mode('REAL')
    editor.clear()
    editor.cmd('home')
    editor.cmd('set_do', 1, 0)
    editor.teach('LIN', pose(ABOVE_A), 60)
    editor.teach('LIN', pose(A), 30)
    editor.cmd('set_do', 1, 1)
    editor.wait(0.3)
    editor.teach('LIN', pose(ABOVE_A), 50)
    editor.teach('LIN', FAR_ABOVE_B + TURNED, 60)
    editor.teach('LIN', FAR_B + TURNED, 30)
    editor.cmd('set_do', 1, 0)
    editor.wait(0.3)
    editor.teach('LIN', FAR_ABOVE_B + TURNED, 50)
    editor.cmd('home')


def t07_pallet_corners(editor):
    editor.mode('REAL')
    editor.clear()
    editor.cmd('home')
    for x, y in CORNERS:
        editor.teach('LIN', pose((x, y, 520.0)), 60)
        editor.teach('LIN', pose((x, y, 420.0)), 20)
        editor.teach('LIN', pose((x, y, 520.0)), 50)
    editor.cmd('home')


# A program point is a flange pose (ROBOT.md, HexaStudio finding F-081): the vacuum gripper's TCP is 150 mm under
# the flange, so a point is the measured TCP pose 150 mm higher.
CUP = 150.0


def flange(tcp):
    return (tcp[0], tcp[1], tcp[2] + CUP)


def p1_carton(editor):
    """P1: the points as the technician measured them (TCP), the travel at TCP Z 600, the descents at 20 %."""
    pick, place = flange((-800.0, -210.0, 450.0)), flange((-660.0, 130.0, 420.0))
    above_pick, above_place = flange((-800.0, -210.0, 600.0)), flange((-660.0, 130.0, 600.0))
    editor.mode('REAL')
    editor.clear()
    editor.jog_tool('Vacuum gripper')
    editor.cmd('home')
    editor.cmd('set_do', 1, 0)
    editor.wait_di(2, 1)                                  # a carton at the stop
    editor.teach('LIN', pose(above_pick), 100)
    editor.teach('LIN', pose(pick), 20)
    editor.cmd('set_do', 1, 1)
    editor.wait_di(1, 1, timeout_s=1.0)                   # Vacuum OK, or the program stops
    editor.teach('LIN', pose(above_pick), 100)
    editor.teach('LIN', pose(above_place), 100)
    editor.teach('LIN', pose(place), 20)
    editor.cmd('set_do', 1, 0)
    editor.wait(0.3)
    editor.teach('LIN', pose(above_place), 100)
    editor.cmd('home')


def p2_pallet(editor):
    """P2: three nested counted loops (R1 along X, R2 along Y, R3 the layer), the places by OFS = register x pitch;
    the travel at TCP Z 680, so that even the upper layer's last 150 mm down are vertical."""
    pick, above_pick = flange((-800.0, -210.0, 450.0)), flange((-800.0, -210.0, 680.0))
    place1, above_place1 = flange((-780.0, 70.0, 420.0)), flange((-780.0, 70.0, 680.0))
    editor.mode('REAL')
    editor.clear()
    editor.jog_tool('Vacuum gripper')
    editor.cmd('home')
    editor.cmd('set_do', 1, 0)
    editor.cmd('set_do', 2, 0)
    editor.cmd('set_var', 3, 0)
    editor.cmd('label', 1)
    editor.cmd('set_var', 2, 0)
    editor.cmd('label', 2)
    editor.cmd('set_var', 1, 0)
    editor.cmd('label', 3)
    editor.wait_di(2, 1)                                  # a carton at the stop
    editor.teach('LIN', pose(above_pick), 100)
    editor.teach('LIN', pose(pick), 20)
    editor.cmd('set_do', 1, 1)
    editor.wait_di(1, 1, timeout_s=1.0)
    editor.teach('LIN', pose(above_pick), 100)
    editor.teach('LIN', pose(above_place1), 100)
    editor.edit('offset_x', 1, 120)
    editor.edit('offset_y', 2, 120)
    editor.teach('LIN', pose(place1), 20)
    editor.edit('offset_x', 1, 120)
    editor.edit('offset_y', 2, 120)
    editor.edit('offset_z', 3, 100)
    editor.cmd('set_do', 1, 0)
    editor.wait(0.3)
    editor.teach('LIN', pose(above_place1), 100)
    editor.edit('offset_x', 1, 120)
    editor.edit('offset_y', 2, 120)
    editor.cmd('inc_var', 1)
    editor.cmd('if_goto', 1, 1, 3, 3, 3)                  # R1 < 3: next carton of the row
    editor.cmd('inc_var', 2)
    editor.cmd('if_goto', 1, 2, 3, 2, 2)                  # R2 < 2: next row
    editor.cmd('inc_var', 3)
    editor.cmd('if_goto', 1, 3, 3, 2, 1)                  # R3 < 2: next layer
    editor.cmd('set_do', 2, 1)
    editor.wait(1.0)
    editor.wait_di(3, 1)                                  # New pallet
    editor.cmd('set_do', 2, 0)
    editor.cmd('home')


def p3_unload(editor):
    """P3: the places by OFS (R1 along X, R2 along Y, R3 the layer, pitch Z -100); each pick tries twice, the
    WAIT DI timeout setting R5 instead of stopping; the second failure lifts 100 mm, lights Fault, shows the
    message and ends the program with RETURN."""
    top1, above_top1, lift = flange((-720.0, 100.0, 520.0)), flange((-720.0, 100.0, 680.0)), flange((-720.0, 100.0, 620.0))
    drop, above_drop = flange((-760.0, -300.0, 450.0)), flange((-760.0, -300.0, 680.0))

    def offsets(with_layer):
        editor.edit('offset_x', 1, 120)
        editor.edit('offset_y', 2, 120)
        if with_layer:
            editor.edit('offset_z', 3, -100)

    def try_pick():
        editor.cmd('set_do', 1, 1)
        editor.wait_di(1, 1, timeout_s=1.0)
        editor.edit('on_timeout', 5)                      # R5 = 1 when Vacuum OK did not come
        editor.cmd('if_goto', 1, 5, 0, 0, 5)              # R5 = 0: held, go and lift

    editor.mode('REAL')
    editor.clear()
    editor.jog_tool('Vacuum gripper')
    editor.cmd('home')
    editor.cmd('set_do', 1, 0)
    editor.cmd('set_do', 2, 0)
    editor.cmd('set_var', 3, 0)
    editor.cmd('label', 1)
    editor.cmd('set_var', 2, 0)
    editor.cmd('label', 2)
    editor.cmd('set_var', 1, 0)
    editor.cmd('label', 3)
    editor.teach('LIN', pose(above_top1), 100)
    offsets(False)
    editor.teach('LIN', pose(top1), 20)
    offsets(True)
    try_pick()
    editor.cmd('set_do', 1, 0)
    editor.wait(0.5)
    try_pick()
    editor.cmd('set_do', 1, 0)                            # the second try failed
    editor.teach('LIN', pose(lift), 20)
    offsets(True)
    editor.cmd('set_do', 2, 1)
    editor.cmd('message', 'VACUUM FAULT')
    editor.cmd('return')
    editor.cmd('label', 5)
    editor.teach('LIN', pose(above_top1), 100)
    offsets(False)
    editor.teach('LIN', pose(above_drop), 100)
    editor.teach('LIN', pose(drop), 20)
    editor.cmd('set_do', 1, 0)
    editor.wait(0.3)
    editor.teach('LIN', pose(above_drop), 100)
    editor.cmd('inc_var', 1)
    editor.cmd('if_goto', 1, 1, 3, 2, 3)
    editor.cmd('inc_var', 2)
    editor.cmd('if_goto', 1, 2, 3, 2, 2)
    editor.cmd('inc_var', 3)
    editor.cmd('if_goto', 1, 3, 3, 2, 1)
    editor.cmd('home')


GRIPPER = 180.0                          # the parallel gripper's TCP under the flange


def at_gripper(tcp):
    """The flange pose for a TCP pose of the parallel gripper pointing down, fingers along Y (RZ 0)."""
    return (tcp[0], tcp[1], tcp[2] + GRIPPER, 0.0, 0.0, 0.0)


def m1_load(editor):
    """M1: blank 1 into the vise through the open door, clamped before the gripper opens, the start pulse with
    the door shut."""
    blank, above_blank = at_gripper((-700.0, 450.0, 350.0)), at_gripper((-700.0, 450.0, 520.0))
    front, vise, above_vise = at_gripper((-600.0, 0.0, 520.0)), at_gripper((-850.0, 0.0, 370.0)), at_gripper((-850.0, 0.0, 520.0))
    editor.mode('REAL')
    editor.clear()
    editor.jog_tool('Parallel gripper')
    editor.cmd('home')
    for port in (1, 2, 3, 4):
        editor.cmd('set_do', port, 0)
    editor.teach('LIN', above_blank, 100)
    editor.teach('LIN', blank, 10)
    editor.cmd('set_do', 1, 1)
    editor.wait_di(1, 1, timeout_s=1.0)
    editor.teach('LIN', above_blank, 100)
    editor.teach('LIN', at_gripper((-600.0, 400.0, 520.0)), 100)   # clear of the machine's corner
    editor.cmd('set_do', 2, 1)
    editor.wait_di(2, 1, timeout_s=5.0)                   # the door open before the tool goes in
    editor.teach('LIN', front, 100)
    editor.teach('LIN', above_vise, 50)
    editor.teach('LIN', vise, 10)
    editor.cmd('set_do', 3, 1)
    editor.wait_di(4, 1, timeout_s=1.0)                   # clamped before the gripper lets go
    editor.cmd('set_do', 1, 0)
    editor.wait(0.3)
    editor.teach('LIN', above_vise, 50)
    editor.teach('LIN', front, 100)
    editor.cmd('set_do', 2, 0)
    editor.wait_di(3, 1, timeout_s=5.0)                   # the door shut before the start
    editor.cmd('set_do', 4, 1)
    editor.wait(0.6)
    editor.cmd('set_do', 4, 0)
    editor.cmd('home')


def m2_twelve(editor):
    """M2: nests by OFS (R1 along X, R2 along Y), each blank loaded, machined, unloaded and put back into its nest;
    the door stays open from an unload to the next load and shuts after the last part."""
    nest1, above_nest1 = at_gripper((-610.0, 400.0, 350.0)), at_gripper((-610.0, 400.0, 460.0))
    front, vise, above_vise = at_gripper((-600.0, 0.0, 520.0)), at_gripper((-850.0, 0.0, 370.0)), at_gripper((-850.0, 0.0, 520.0))

    def nest(point, speed):
        editor.teach('LIN', point, speed)
        editor.edit('offset_x', 1, 90)
        editor.edit('offset_y', 2, 100)

    def into_vise():
        editor.teach('LIN', front, 100)
        editor.teach('LIN', above_vise, 100)
        editor.teach('LIN', vise, 10)

    def out_of_vise():
        editor.teach('LIN', above_vise, 100)
        editor.teach('LIN', front, 100)

    editor.mode('REAL')
    editor.clear()
    editor.jog_tool('Parallel gripper')
    editor.cmd('home')
    for port in (1, 2, 3, 4):
        editor.cmd('set_do', port, 0)
    editor.cmd('set_var', 2, 0)
    editor.cmd('label', 1)
    editor.cmd('set_var', 1, 0)
    editor.cmd('label', 2)
    nest(above_nest1, 100)                                # blank n
    nest(nest1, 10)
    editor.cmd('set_do', 1, 1)
    editor.wait_di(1, 1, timeout_s=1.0)
    nest(above_nest1, 100)
    editor.cmd('set_do', 2, 1)
    editor.wait_di(2, 1, timeout_s=5.0)
    into_vise()                                           # load
    editor.cmd('set_do', 3, 1)
    editor.wait_di(4, 1, timeout_s=1.0)
    editor.cmd('set_do', 1, 0)
    editor.wait(0.3)
    out_of_vise()
    editor.cmd('set_do', 2, 0)                            # machine
    editor.wait_di(3, 1, timeout_s=5.0)
    editor.cmd('set_do', 4, 1)
    editor.wait(0.6)
    editor.cmd('set_do', 4, 0)
    editor.wait_di(5, 1, timeout_s=10.0)
    editor.cmd('set_do', 2, 1)                            # unload
    editor.wait_di(2, 1, timeout_s=5.0)
    editor.teach('LIN', above_vise, 100)
    editor.teach('LIN', vise, 10)
    editor.cmd('set_do', 1, 1)
    editor.wait_di(1, 1, timeout_s=1.0)
    editor.cmd('set_do', 3, 0)
    editor.wait_di(4, 0, timeout_s=1.0)
    out_of_vise()
    nest(above_nest1, 100)                                # back into nest n
    nest(nest1, 10)
    editor.cmd('set_do', 1, 0)
    editor.wait(0.3)
    nest(above_nest1, 100)
    editor.cmd('inc_var', 1)
    editor.cmd('if_goto', 1, 1, 3, 4, 2)                  # R1 < 4: next nest of the row
    editor.cmd('inc_var', 2)
    editor.cmd('if_goto', 1, 2, 3, 3, 1)                  # R2 < 3: next row
    editor.cmd('set_do', 2, 0)
    editor.cmd('home')


def m3_moved(editor):
    """M3: M3_START edited - its machine points (lines 14, 15, 16, 21, 22) 150 mm along -Y, the moves in the air
    at 100 %, the pass points above the blank, outside the door and above the vise rounded APPROX 25mm, and each
    descent split: at 100 % to a FINE point 60 mm above its end, the last 60 mm at 10 % as before. Saved under
    the new name."""
    editor.load('M3_START.hexaprogram')
    for line in (14, 15, 16, 21, 22):                         # all at Y 0 before the move
        editor.select_line(line)
        editor.edit('y', -150)
    for line in (6, 10, 11, 14, 15, 21, 22, 28):              # 28: HOME at the end
        editor.select_line(line)
        editor.edit('vel', 100)
    for line in (6, 10, 14, 15, 21):
        editor.select_line(line)
        editor.zone('APPROX 25mm')
    editor.mode('REAL')                                       # + TEACH needs REAL
    editor.jog_tool('Parallel gripper')
    for line, above in ((15, (-850.0, -150.0, 610.0)), (6, (-700.0, 450.0, 590.0))):   # the lower first: rows above keep their numbers
        editor.select_line(line)
        editor.teach('LIN', above + (0.0, 0.0, 0.0), 100)
        editor.zone('FINE')


TORCH = 320.0                            # the straight torch's wire tip under the flange


def at_torch(tcp, rx, ry, rz):
    """The flange pose for a TCP pose of a torch along the flange's -Z: the flange lies TORCH mm back along the
    torch axis (ROBOT.md: a program point is a flange pose)."""
    import numpy as np
    x, y, z = (math.radians(v) for v in (rx, ry, rz))
    cx, sx, cy, sy, cz, sz = math.cos(x), math.sin(x), math.cos(y), math.sin(y), math.cos(z), math.sin(z)
    r = (np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]]) @ np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
         @ np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]]))
    p = np.array(tcp, dtype=float) + TORCH * r[:, 2]
    return (round(float(p[0]), 3), round(float(p[1]), 3), round(float(p[2]), 3), rx, ry, rz)


def w1_fillet(editor):
    """W1: the torch at 45 deg (RY 45), the weld at VEL 0.8 % = 8 mm/s, the arc only after Arc OK, the crater
    fill at the end; no Arc OK within 1 s switches the arc off and ends the program (RETURN)."""
    start, end = (-750.0, -125.0, 310.0), (-750.0, 125.0, 310.0)
    back = 30.0 * 0.7071068                              # 30 mm back along the torch axis
    editor.mode('REAL')
    editor.clear()
    editor.jog_tool('Welding torch')
    editor.cmd('home')
    editor.cmd('set_do', 5, 0)
    editor.teach('LIN', at_torch((start[0] + back, start[1], start[2] + back), 0.0, 45.0, 0.0), 100)
    editor.teach('LIN', at_torch(start, 0.0, 45.0, 0.0), 10)
    editor.cmd('set_do', 5, 1)
    editor.wait_di(6, 1, timeout_s=1.0)
    editor.edit('on_timeout', 4)                          # R4 = 1 when the arc did not come
    editor.cmd('if_goto', 1, 4, 0, 0, 1)                  # R4 = 0: the arc burns, weld
    editor.cmd('set_do', 5, 0)
    editor.cmd('return')
    editor.cmd('label', 1)
    editor.teach('LIN', at_torch(end, 0.0, 45.0, 0.0), 0.8)
    editor.wait(0.5)
    editor.cmd('set_do', 5, 0)
    editor.teach('LIN', at_torch((end[0] + back, end[1], end[2] + back), 0.0, 45.0, 0.0), 10)
    editor.cmd('home')


def w3_stitch(editor):
    """W3: the five stitches by OFS X = R1 * -75 from the first stitch's points; at each stitch the arc only after
    Arc OK (R4 = 1 on a timeout: arc off, RETURN), the crater fill at its end."""
    start, end = (-560.0, -300.0, 310.0), (-620.0, -300.0, 310.0)
    back = 30.0 * 0.7071068                              # 30 mm back along the torch axis (+Y, +Z)
    orient = (0.0, 45.0, 90.0)

    def stitch(tcp, speed):
        editor.teach('LIN', at_torch(tcp, *orient), speed)
        editor.edit('offset_x', 1, -75)

    editor.mode('REAL')
    editor.clear()
    editor.jog_tool('Welding torch')
    editor.cmd('home')
    editor.cmd('set_do', 5, 0)
    editor.cmd('set_var', 1, 0)
    editor.cmd('label', 1)
    stitch((start[0], start[1] + back, start[2] + back), 100)
    stitch(start, 10)
    editor.cmd('set_do', 5, 1)
    editor.wait_di(6, 1, timeout_s=1.0)
    editor.edit('on_timeout', 4)                          # R4 = 1 when the arc did not come
    editor.cmd('if_goto', 1, 4, 0, 0, 2)                  # R4 = 0: the arc burns, weld
    editor.cmd('set_do', 5, 0)
    editor.cmd('return')
    editor.cmd('label', 2)
    stitch(end, 0.8)
    editor.wait(0.5)
    editor.cmd('set_do', 5, 0)
    stitch((end[0], end[1] + back, end[2] + back), 10)
    editor.cmd('inc_var', 1)
    editor.cmd('if_goto', 1, 1, 3, 5, 1)                  # R1 < 5: next stitch
    editor.cmd('home')


def w2_round(editor):
    """W2: a CIRC with ANGLE 360 and a second one with ANGLE 11 (9.6 mm on the 100 mm pipe: ANGLE takes whole
    degrees, 10 mm would be 11.46) through the same three
    points - Weld start, the point opposite it and the via a quarter round (counterclockwise) - the torch at 30 deg
    turning with the circle. A CIRC point stores the flange pose, so each is given for its TCP on the circle; the
    via is taught where the robot stands (TEACH VIA), brought there by a helper LIN that is deleted again.
    The torch turns with the circle, so the circle's VEL is its turning speed (manual: 100 % = 180 deg/s when
    the tool turns): 8 mm/s round R50 is 9.17 deg/s, VEL 5.1 %."""
    start, quarter, opposite = (-350.0, 200.0, 310.0), (-400.0, 250.0, 310.0), (-450.0, 200.0, 310.0)
    back = 30.0
    approach = (start[0] + back * 0.5, start[1], start[2] + back * 0.8660254)
    editor.mode('REAL')
    editor.clear()
    editor.jog_tool('Welding torch')
    editor.cmd('home')                                                   # line 1
    editor.cmd('set_do', 5, 0)                                           # 2
    editor.teach('LIN', at_torch(approach, 0.0, 30.0, 0.0), 100)         # 3
    editor.teach('LIN', at_torch(start, 0.0, 30.0, 0.0), 10)             # 4
    editor.cmd('set_do', 5, 1)                                           # 5
    editor.wait_di(6, 1, timeout_s=1.0)                                  # 6
    editor.edit('on_timeout', 4)
    editor.cmd('if_goto', 1, 4, 0, 0, 1)                                 # 7
    editor.cmd('set_do', 5, 0)                                           # 8
    editor.cmd('return')                                                 # 9
    editor.cmd('label', 1)                                               # 10
    editor.teach('LIN', at_torch(quarter, 0.0, 30.0, 90.0), 100)         # 11: helper to the via
    editor.run_from_selected()
    editor.angle(360)
    editor.teach('CIRC', at_torch(opposite, 0.0, 30.0, 180.0), 5.1)      # 12
    editor.teach_via()
    editor.select_line(11)
    editor.delete_selected()                                             # the CIRC is line 11 now
    editor.select_line(11)
    overlap = 11
    editor.angle(overlap)
    editor.teach('CIRC', at_torch(opposite, 0.0, 30.0, 180.0), 5.1)      # 12: the overlap
    editor.teach_via()                                                   # the robot still stands at the via
    editor.wait(0.5)                                                     # 13
    editor.cmd('set_do', 5, 0)                                           # 14
    c, s = math.cos(math.radians(overlap)), math.sin(math.radians(overlap))
    end = (-400.0 + 50.0 * c, 200.0 + 50.0 * s, 310.0)
    editor.teach('LIN', at_torch((end[0] + back * 0.5 * c, end[1] + back * 0.5 * s, end[2] + back * 0.8660254),
                                 0.0, 30.0, overlap), 10)                # 15: back along the torch
    editor.cmd('home')                                                   # 16


GUN = 250.0                              # the dispensing gun's nozzle tip under the flange


def at_gun(tcp):
    """The flange pose for a TCP pose of the vertical dispensing gun."""
    return (tcp[0], tcp[1], tcp[2] + GUN, 0.0, 0.0, 0.0)


def d1_bead(editor):
    """D1: down onto the bead line 50 mm before Bead start, the gun on and off PASSING at points blended by
    APPROX 5mm, run out to Bead end. A FINE point stops the nozzle; an APPROX point on the straight line is
    passed at full speed whatever its zone and switches the gun where the nozzle passes it (HexaCore 0.1.128,
    HexaStudio finding F-082: before, a zone shorter than the speed ramp slowed the nozzle almost to a stop and a
    longer one switched v^2/2a = 2.5 mm early)."""
    editor.mode('REAL')
    editor.clear()
    editor.jog_tool('Dispensing gun')
    editor.cmd('home')
    editor.cmd('set_do', 7, 0)
    editor.teach('LIN', at_gun((-625.0, -250.0, 363.0)), 100)
    editor.teach('LIN', at_gun((-625.0, -250.0, 313.0)), 20)
    editor.teach('LIN', at_gun((-625.0, -200.0, 313.0)), 10)    # Bead start
    editor.zone('APPROX 5mm')
    editor.cmd('set_do', 7, 1)
    editor.passing()
    editor.teach('LIN', at_gun((-625.0, 185.0, 313.0)), 10)     # 15 mm before Bead end
    editor.zone('APPROX 5mm')
    editor.cmd('set_do', 7, 0)
    editor.passing()
    editor.teach('LIN', at_gun((-625.0, 200.0, 313.0)), 10)     # Bead end
    editor.teach('LIN', at_gun((-625.0, 200.0, 363.0)), 50)
    editor.cmd('home')


def d2_contour(editor):
    """D2: from Bead start round the rectangle (counterclockwise seen from above): 4 LIN edges, 4 CIRC corners whose
    vias - the arc midpoints, 20 mm * (1 - 1/sqrt 2) in from the sharp corner - are taught where the robot stands
    (a helper LIN brings it there, then it is deleted); every tangent point blended APPROX 5mm, so the nozzle never
    slows down."""
    d = 20.0 * (1.0 - 0.7071068)                                      # arc midpoint, inward from the sharp corner
    z = 313.0
    pieces = [                                                        # (kind, end, via)
        ('LIN', (-600.0, 80.0), None),
        ('CIRC', (-620.0, 100.0), (-600.0 - d, 100.0 - d)),
        ('LIN', (-880.0, 100.0), None),
        ('CIRC', (-900.0, 80.0), (-900.0 + d, 100.0 - d)),
        ('LIN', (-900.0, -80.0), None),
        ('CIRC', (-880.0, -100.0), (-900.0 + d, -100.0 + d)),
        ('LIN', (-620.0, -100.0), None),
        ('CIRC', (-600.0, -80.0), (-600.0 - d, -100.0 + d)),
    ]
    editor.mode('REAL')
    editor.clear()
    editor.jog_tool('Dispensing gun')
    editor.cmd('home')                                                # line 1
    editor.cmd('set_do', 7, 0)                                        # 2
    editor.teach('LIN', at_gun((-600.0, 0.0, 363.0)), 100)            # 3
    editor.teach('LIN', at_gun((-600.0, 0.0, z)), 20)                 # 4: Bead start
    editor.cmd('set_do', 7, 1)                                        # 5
    line = 5
    for kind, end, via in pieces:
        if kind == 'LIN':
            editor.teach('LIN', at_gun((end[0], end[1], z)), 10)
            line += 1
        else:
            editor.teach('LIN', at_gun((via[0], via[1], z)), 100)     # helper: the robot to the via
            editor.run_from_selected()
            editor.teach('CIRC', at_gun((end[0], end[1], z)), 10)
            editor.teach_via()
            editor.select_line(line + 1)
            editor.delete_selected()
            line += 1
            editor.select_line(line)                                  # the CIRC
        editor.zone('APPROX 5mm')
    editor.teach('LIN', at_gun((-600.0, 0.0, z)), 10)                 # back at Bead start, FINE
    editor.cmd('set_do', 7, 0)
    editor.teach('LIN', at_gun((-600.0, 0.0, 363.0)), 50)
    editor.cmd('home')


def d3_two(editor):
    """D3: D3_START edited - its moves in the air at 100 % (the run-in descent 50 %), the pass points rounded - and
    panel 2's bead added after it, the same steps 400 mm along +Y; HOME at full speed. Saved under the new name."""
    editor.load('D3_START.hexaprogram')
    editor.mode('REAL')                                               # TEACH takes the pose of the robot
    for line, vel in ((3, 100), (4, 50), (10, 100)):
        editor.select_line(line)
        editor.edit('vel', vel)
    for line in (3, 10):
        editor.select_line(line)
        editor.zone('APPROX 25mm')
    editor.select_line(10)
    editor.teach('LIN', at_gun((-625.0, 50.0, 363.0)), 100)          # 11
    editor.zone('APPROX 25mm')
    editor.teach('LIN', at_gun((-625.0, 50.0, 313.0)), 50)           # 12
    editor.teach('LIN', at_gun((-625.0, 100.0, 313.0)), 10)          # 13: bead start 2
    editor.zone('APPROX 5mm')
    editor.cmd('set_do', 7, 1)                                        # 14
    editor.passing()
    editor.teach('LIN', at_gun((-625.0, 285.0, 313.0)), 10)          # 15
    editor.zone('APPROX 5mm')
    editor.cmd('set_do', 7, 0)                                        # 16
    editor.passing()
    editor.teach('LIN', at_gun((-625.0, 300.0, 313.0)), 10)          # 17: bead end 2
    editor.teach('LIN', at_gun((-625.0, 300.0, 363.0)), 100)         # 18
    editor.select_line(19)                                            # D3_START's closing HOME
    editor.edit('vel', 100)
    editor.mode('REAL')


def p4_fix(editor):
    """P4: the place's layer offset back to +100 mm, Suction off after the place is reached, the wait for a carton
    at the stop before each pick (lines of P4_START)."""
    editor.load('P4_START.hexaprogram')
    editor.select_line(17)
    editor.edit('offset_z', 3, 100)
    editor.select_line(16)
    editor.move_selected('down')                         # SET DO 1 = LOW after the LIN to the place
    editor.select_line(9)
    editor.cmd('wait_di', 2, 1)                          # after LABEL 3: a carton at the stop
    editor.mode('REAL')


def m4_fix(editor):
    """M4: the waits for Door open (5 s) and Vise clamped (1 s) back, the Cycle start pulse 0.6 s."""
    editor.load('M4_START.hexaprogram')
    editor.select_line(12)
    editor.wait_di(2, 1, timeout_s=5.0)
    editor.select_line(17)
    editor.wait_di(4, 1, timeout_s=1.0)
    editor.select_line(26)
    editor.edit('wait_time', 0.6)
    editor.mode('REAL')


def w4_fix(editor):
    """W4: Arc on only at Weld start, the travel 0.8 %, the crater fill back."""
    editor.load('W4_START.hexaprogram')
    editor.select_line(4)
    editor.move_selected('down')                         # SET DO 5 = HIGH after the LIN to Weld start
    editor.select_line(11)
    editor.edit('vel', 0.8)
    editor.wait(0.5)
    editor.mode('REAL')


def d4_fix(editor):
    """D4: Bead start rounded APPROX 5mm, the bead at 10 % again, the gun closing 15 mm before Bead end."""
    editor.load('D4_START.hexaprogram')
    editor.select_line(5)
    editor.zone('APPROX 5mm')
    for line in (5, 7, 8):
        editor.select_line(line)
        editor.edit('vel', 10)
    editor.select_line(9)
    editor.move_selected('up')                           # SET DO 7 = LOW PASSING before the LIN to Bead end
    editor.mode('REAL')


SOLUTIONS = {
    'T01_PICK_PLACE': t01_pick_place,
    'T02_BATCH_LOOP': t02_batch_loop,
    'T03_MACHINE_LOAD': t03_machine_load,
    'T04_CIRCLE': t04_circle,
    'T05_EDIT_CELL': t05_edit_cell,
    'T06_PICK_REACH': t06_pick_reach,
    'T07_PALLET_CORNERS': t07_pallet_corners,
    'P1_CARTON_TO_PALLET': p1_carton,
    'P2_PALLET_3X2X2': p2_pallet,
    'P3_UNLOAD_WITH_RETRY': p3_unload,
    'M1_LOAD_MACHINE': m1_load,
    'W1_FILLET_WELD': w1_fillet,
    'M2_MACHINE_12_PARTS': m2_twelve,
    'W3_STITCH_WELD': w3_stitch,
    'D1_BEAD_ON_THE_MOVE': d1_bead,
    'W2_PIPE_ROUND_WELD': w2_round,
    'D2_CONTOUR_R20': d2_contour,
    'M3_MACHINE_MOVED': m3_moved,
    'D3_TWO_PARTS': d3_two,
    'P4_FIX_PALLET': p4_fix,
    'M4_FIX_LOAD': m4_fix,
    'W4_FIX_WELD': w4_fix,
    'D4_FIX_BEAD': d4_fix,
}
