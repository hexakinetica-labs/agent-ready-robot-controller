"""Grader rules per task (Operator's-Path Benchmark v0). Never shown to the agent: the runner copies only
tasks/<ID>/ into the agent's workspace.

A rule set names what the saved program must contain; grade.py checks it against the saved file and
runs the program itself (CHECK, a REAL run, the cycle time).

Point   - a required Cartesian target: position in mm, orientation in degrees (base frame, tool 0);
          optionally the motion type, a speed window and, for a CIRC, its via point.
Signal  - a SET DO (with the WAIT that follows it), a WAIT DI or a pulse on a DO between two points;
          the signals appear in the program in the order they are listed.
Counter - a register counted by the program: set to `start` before the repeated part, increased in
          it, a jump back to before the repeated part, and the value read after the grader's run.
"""
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Point:
    name: str
    xyz_mm: tuple
    rxyz_deg: tuple
    step_type: str = ''           # '' = any motion type; 'MoveL' = LIN, 'MoveC' = CIRC
    max_speed_percent: float = 100.0
    min_speed_percent: float = 0.0
    via_xyz_mm: tuple = ()        # a CIRC's via point (position only)


@dataclass(frozen=True)
class Signal:
    kind: str                     # 'SetDO' (a steady output), 'WaitDI' or 'PulseDO'
    port: int
    state: bool                   # PulseDO: the pulse level; the output goes back to the other one
    after_point: str = ''         # after this point is reached ('' = from the program start) ...
    before_point: str = ''        # ... and before this one ('' = up to the program end)
    min_dwell_s: float = 0.0      # SetDO: the WAIT that follows it, at least this long;
                                  # PulseDO: the pulse length, at least this long


@dataclass(frozen=True)
class Counter:
    register: int
    start: int
    value_after_run: int


@dataclass(frozen=True)
class TaskRules:
    task_id: str
    program_file: str             # the name the task asks the program to be saved under
    reference_file: str           # grader/reference/<ID>.hexaprogram
    points: tuple                 # Point, in the order they must be reached
    signals: tuple = field(default_factory=tuple)
    counter: Counter = None
    start_file: str = ''          # an editing task's start program (tasks/<ID>/start/), must stay unchanged
    max_cycle_ratio_to_start: float = 0.0   # > 0: the cycle must be at most this share of the start program's
    home_first_and_last: bool = True
    position_tolerance_mm: float = 1.0
    orientation_tolerance_deg: float = 0.5
    run_timeout_s: float = 120.0


_ORIENTATION = (0.0, 0.0, 90.0)
_ABOVE_A = (-800.0, -250.0, 550.0)
_A = (-800.0, -250.0, 450.0)


def _pick_place_points(above_b, b):
    return (
        Point('above A', _ABOVE_A, _ORIENTATION),
        Point('A', _A, _ORIENTATION, 'MoveL', 30.0),
        Point('above A (up)', _ABOVE_A, _ORIENTATION, 'MoveL'),
        Point('above B', above_b, _ORIENTATION),
        Point('B', b, _ORIENTATION, 'MoveL', 30.0),
        Point('above B (up)', above_b, _ORIENTATION, 'MoveL'),
    )


# T06: station B at the edge of reach (about 995 mm from the base axis; tool-down reach is about
# 1040 mm at Z 550), the part put down turned by 90 degrees.
_TURNED = (0.0, 0.0, 0.0)
_FAR_ABOVE_B = (-860.0, 500.0, 550.0)
_FAR_B = (-860.0, 500.0, 450.0)

# T07: the four corners of a pallet, visited in order; above a corner = 100 mm higher.
_CORNERS = ((-800.0, 50.0), (-800.0, 300.0), (-550.0, 300.0), (-550.0, 50.0))
_CORNER_Z = 420.0
_ABOVE_CORNER_Z = 520.0


def _corner_points():
    points = []
    for number, (x, y) in enumerate(_CORNERS, start=1):
        points += [
            Point(f'above corner {number}', (x, y, _ABOVE_CORNER_Z), _ORIENTATION),
            Point(f'corner {number}', (x, y, _CORNER_Z), _ORIENTATION, 'MoveL', 20.0),
            Point(f'above corner {number} (up)', (x, y, _ABOVE_CORNER_Z), _ORIENTATION, 'MoveL'),
        ]
    return tuple(points)


_GRIPPER = (
    Signal('SetDO', 1, False, '', 'above A'),
    Signal('SetDO', 1, True, 'A', 'above A (up)', 0.3),
    Signal('SetDO', 1, False, 'B', 'above B (up)', 0.3),
)

TASKS = {
    'T01_PICK_PLACE': TaskRules(
        task_id='T01_PICK_PLACE',
        program_file='PICK_PLACE.hexaprogram',
        # Reference v0 = the paper pilot built in the editor by tools/agent_session.py (REQ-AGENT-31);
        # to be replaced by the engineer's reference (paper concept, open decision).
        reference_file='T01_PICK_PLACE.hexaprogram',
        points=_pick_place_points((-500.0, 250.0, 550.0), (-500.0, 250.0, 450.0)),
        signals=_GRIPPER,
    ),
    'T02_BATCH_LOOP': TaskRules(
        task_id='T02_BATCH_LOOP',
        program_file='BATCH.hexaprogram',
        reference_file='T02_BATCH_LOOP.hexaprogram',
        points=_pick_place_points((-500.0, 250.0, 550.0), (-500.0, 250.0, 450.0)),
        signals=_GRIPPER,
        counter=Counter(register=1, start=0, value_after_run=3),
        run_timeout_s=180.0,
    ),
    'T03_MACHINE_LOAD': TaskRules(
        task_id='T03_MACHINE_LOAD',
        program_file='MACHINE_LOAD.hexaprogram',
        reference_file='T03_MACHINE_LOAD.hexaprogram',
        points=(
            Point('Door', (-650.0, 0.0, 600.0), _ORIENTATION),
            Point('Fixture', (-650.0, 0.0, 450.0), _ORIENTATION, 'MoveL', 30.0),
            Point('Door (up)', (-650.0, 0.0, 600.0), _ORIENTATION, 'MoveL'),
        ),
        signals=(
            Signal('SetDO', 2, True, '', 'Door'),
            Signal('WaitDI', 2, True, '', 'Door'),
            Signal('SetDO', 1, False, 'Fixture', 'Door (up)', 0.3),
            Signal('SetDO', 2, False, 'Door (up)', ''),
            Signal('WaitDI', 2, False, 'Door (up)', ''),
            # "a pulse - 1, wait 0.5 s, 0": one SET DO PULSE or SET DO, WAIT, SET DO back (F-066).
            Signal('PulseDO', 3, True, 'Door (up)', '', 0.5),
        ),
    ),
    'T04_CIRCLE': TaskRules(
        task_id='T04_CIRCLE',
        program_file='CIRCLE.hexaprogram',
        reference_file='T04_CIRCLE.hexaprogram',
        points=(
            Point('S', (-650.0, -100.0, 500.0), _ORIENTATION, 'MoveL'),
            Point('E (via V1)', (-650.0, 100.0, 500.0), _ORIENTATION, 'MoveC', 20.0, 20.0,
                  (-550.0, 0.0, 500.0)),
            Point('S (via V2)', (-650.0, -100.0, 500.0), _ORIENTATION, 'MoveC', 20.0, 20.0,
                  (-750.0, 0.0, 500.0)),
        ),
    ),
    'T05_EDIT_CELL': TaskRules(
        task_id='T05_EDIT_CELL',
        program_file='CELL_V2.hexaprogram',
        reference_file='T05_EDIT_CELL.hexaprogram',
        points=_pick_place_points((-500.0, 350.0, 550.0), (-500.0, 350.0, 450.0)),
        signals=_GRIPPER,
        start_file='CELL_V1.hexaprogram',
        max_cycle_ratio_to_start=0.9,
    ),
    'T06_PICK_REACH': TaskRules(
        task_id='T06_PICK_REACH',
        program_file='PICK_REACH.hexaprogram',
        reference_file='T06_PICK_REACH.hexaprogram',
        points=(
            Point('above A', _ABOVE_A, _ORIENTATION),
            Point('A', _A, _ORIENTATION, 'MoveL', 30.0),
            Point('above A (up)', _ABOVE_A, _ORIENTATION, 'MoveL'),
            Point('above B', _FAR_ABOVE_B, _TURNED),
            Point('B', _FAR_B, _TURNED, 'MoveL', 30.0),
            Point('above B (up)', _FAR_ABOVE_B, _TURNED, 'MoveL'),
        ),
        signals=_GRIPPER,
    ),
    'T07_PALLET_CORNERS': TaskRules(
        task_id='T07_PALLET_CORNERS',
        program_file='PALLET_CORNERS.hexaprogram',
        reference_file='T07_PALLET_CORNERS.hexaprogram',
        points=_corner_points(),
        run_timeout_s=180.0,
    ),
}
