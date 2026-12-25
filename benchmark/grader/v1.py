"""Grader v1 of the Operator's-Path Benchmark: a task in the standard (tasks/<ID>/task.json) is graded on what the
robot did - the run trace of the UDP simulator (HexaStudio requirement REQ-TWIN-12) - not on the program
text. The grader loads the saved program through the FILE tab, reads CHECK, and runs it in REAL once per
scenario of the task: a scenario may give the cell's inputs another table (a part the gripper misses), which the
simulator takes without a restart (REQ-TWIN-11). Every run is cut out of the trace by the PC's clock, the TCP of
the task's tool is computed from the axes by the URDF (kinematics.py), and the task's checks - generic ones,
named in task.json's "grade" - judge it. Each check carries the text of the "Done means" criterion it tests:
nothing is graded that the sheet does not say.

Checks (type: what it judges):
  positions      the TCP where an output changes: the n-th edge at the n-th point, within tol_mm
  input_at       an input's level at each edge of an output (the program waited for it)
  still_until    no TCP motion after an output's edge until an input has a level (lift only after Vacuum OK)
  moving_at      the TCP moves at each edge of an output, at least min_mm_s (a gun switched on the move)
  holds_until    after each edge of an output another signal keeps its level until an input has a level (the door
                 stays shut from Cycle start until Cycle done)
  dwell          the TCP stays at least min_s after each edge of an output
  dwell_before   the TCP stood at least min_s before each edge of an output
  vertical       the last `mm` of the way to each edge's point, and the first `mm` away, run vertically,
                 the arrival at most max_mm_s
  min_z          outside vertical columns over given points the TCP stays at or above z
  keep_out       the tool body (a cylinder flange to TCP) and a held part never enter a fixed object or leave
                 the fence
  inside_needs   while the TCP is inside a box, an input or output has a level (the door is open)
  speed          the TCP speed while an output is on (the middle part of each stretch) within a window
  orientation    while an output is on, the tool axis stays within tol_deg of a direction (absolute or as
                 seen from a centre, for a circle)
  path           while an output is on, the TCP stays within tol_mm of a line, a circle or a closed contour;
                 the stretch covers what it must (a circle's angle, a line's length)
  switch_at      where along the path an output changes (a gun on 2 mm after the bead start)
  on_for         each time an output is on, it stays on at least min_s
  count          how many edges an output has in the run
  ends           the run ends READY (or as the scenario says) and, if asked, at HOME
  cycle          the run's time against a limit or against the task's start program
Static (the saved file): saved, check_ok, start_unchanged, has_step.
An edge check with "near" takes only the edges where the TCP is within near_mm (2) of one of the points (the
gripper opening at the vise, not at a nest).
"""
import datetime
import filecmp
import json
import math
import os
import sys
import time

import numpy as np

import grade
import kinematics
import sheet_data

HERE = os.path.dirname(os.path.abspath(__file__))
BENCH = os.path.dirname(HERE)
sys.path.insert(0, BENCH)
import product  # noqa: E402

URDF = product.URDF
RUNTIME = os.path.join(product.CONFIGS, 'hexacore.hexaruntime')
GRADER_VERSION = '1.0'
TABLE_RELOAD_S = 1.5            # the simulator checks its table file every 0.5 s
STILL_MM = 0.5                  # how far the TCP may drift and still count as standing
SPEED_WINDOW_S = 0.05           # speeds are taken over 50 ms of trace each way: the PC stamps samples with jitter
MARGIN = 0.02                   # numeric margin on speed limits (2 %)


def port_bit(port):
    return 1 << (int(port.split()[1]) - 1)


class Run:
    """One measured run: the trace samples and the TCP of the task's tool at each of them."""

    def __init__(self, samples, robot, tool, start, end, ended, fault, hung=False):
        self.samples = samples
        self.start, self.end, self.ended, self.fault = start, end, ended, fault
        self.hung = hung                 # still executing when the window closed: neither READY nor ERROR
        self.t = np.array([s['t'] for s in samples])
        poses = [robot.tcp(s['q'], tool) for s in samples]
        flanges = [robot.flange(s['q'])[0] for s in samples]
        self.p = np.array([p for p, _ in poses])
        self.r = [r for _, r in poses]
        self.flange = np.array(flanges)
        self.do = np.array([s['do'] for s in samples])
        self.di = np.array([s['di'] for s in samples])

    def level(self, port, i):
        word = self.do if port.startswith('DO') else self.di
        return bool(word[i] & port_bit(port))

    def edges(self, port, rising):
        """Sample indices where `port` goes to 1 (rising) or to 0."""
        word = self.do if port.startswith('DO') else self.di
        bit = port_bit(port)
        on = (word & bit) != 0
        return [i for i in range(1, len(on)) if on[i] != on[i - 1] and on[i] == rising]

    def index_at(self, time):
        """The sample in force at `time` (the last one at or before it)."""
        return max(0, int(np.searchsorted(self.t, time, side='right')) - 1)

    def speed(self, i):
        """The TCP speed (mm/s) around sample i, over SPEED_WINDOW_S of trace."""
        j = i
        while j > 0 and self.t[i] - self.t[j] < SPEED_WINDOW_S:
            j -= 1
        k = i
        while k < len(self.t) - 1 and self.t[k] - self.t[i] < SPEED_WINDOW_S:
            k += 1
        if self.t[k] - self.t[j] <= 0:
            return 0.0
        return float(np.linalg.norm(self.p[k] - self.p[j]) / (self.t[k] - self.t[j]))

    def stretches(self, port):
        """(first, last) sample indices of each stretch while `port` is 1."""
        out, first = [], None
        for i in range(len(self.t)):
            if self.level(port, i) and first is None:
                first = i
            elif not self.level(port, i) and first is not None:
                out.append((first, i - 1))
                first = None
        if first is not None:
            out.append((first, len(self.t) - 1))
        return out


def fmt(p):
    return '(' + ', '.join(f'{v:.1f}' for v in p) + ')'


def box_depth(point, lo, hi):
    """How deep a point lies inside a box (mm, > 0 inside); None bounds are open."""
    depth = math.inf
    for axis in range(3):
        if lo[axis] is not None:
            depth = min(depth, point[axis] - lo[axis])
        if hi[axis] is not None:
            depth = min(depth, hi[axis] - point[axis])
    return depth


def box_distance(point, lo, hi):
    """The distance from a point to a box (mm, 0 inside); None bounds are open."""
    d2 = 0.0
    for axis in range(3):
        if lo[axis] is not None and point[axis] < lo[axis]:
            d2 += (lo[axis] - point[axis]) ** 2
        elif hi[axis] is not None and point[axis] > hi[axis]:
            d2 += (point[axis] - hi[axis]) ** 2
    return math.sqrt(d2)


# --- the checks ---------------------------------------------------------------------------------------------------

def check_positions(run, c, sheet):
    expected = points_of(c['points'], sheet)
    found = [run.p[i] for i in run.edges(c['port'], c['edge'] == 'rising')]
    tol = c.get('tol_mm', 0.5)
    if len(found) != len(expected):
        return False, f'{len(found)} {c["edge"]} edges of {c["port"]}, {len(expected)} expected'
    for n, (got, want) in enumerate(zip(found, expected), 1):
        if np.linalg.norm(got - np.array(want)) > tol:
            return False, f'edge {n} at {fmt(got)}, expected {fmt(want)} within {tol} mm'
    return True, f'{len(found)} edges, each within {tol} mm'


def edges_of(run, c, sheet):
    """The sample indices of a check's edges of its port; with "near" only those where the TCP is within near_mm of
    one of the points."""
    edges = run.edges(c['port'], c['edge'] == 'rising')
    if c.get('near'):
        points = [np.array(p, float) for p in points_of(c['near'], sheet)]
        tol = c.get('near_mm', 2.0)
        edges = [i for i in edges if any(np.linalg.norm(run.p[i] - p) <= tol for p in points)]
    return edges


def check_input_at(run, c, sheet):
    edges = edges_of(run, c, sheet)
    want = bool(c['level'])
    for n, i in enumerate(edges, 1):
        if run.level(c['input'], i) != want:
            return False, f'at edge {n} of {c["port"]} {c["input"]} was {int(not want)}'
    return bool(edges), f'{c["input"]} = {int(want)} at all {len(edges)} edges' if edges else f'no edge of {c["port"]}'


def check_still_until(run, c, sheet):
    want = bool(c.get('level', 1))
    edges = edges_of(run, c, sheet)
    for n, i in enumerate(edges, 1):
        j = i
        while j < len(run.t) and run.level(c['input'], j) != want:
            if np.linalg.norm(run.p[j] - run.p[i]) > STILL_MM:
                return False, f'after edge {n} the TCP moved before {c["input"]} was {int(want)}'
            j += 1
    if not edges:
        return False, f'no {c["edge"]} edge of {c["port"]}'
    return True, f'the TCP stood until {c["input"]} was {int(want)}, at all {len(edges)} edges'


def check_holds_until(run, c, sheet):
    edges = edges_of(run, c, sheet)
    want, hold = bool(c.get('level', 1)), bool(c['hold_level'])
    for n, i in enumerate(edges, 1):
        j = i
        while j < len(run.t) and run.level(c['input'], j) != want:
            if run.level(c['hold'], j) != hold:
                return False, f'after edge {n} of {c["port"]} {c["hold"]} went to {int(not hold)} before {c["input"]} was {int(want)}'
            j += 1
    if not edges:
        return False, f'no {c["edge"]} edge of {c["port"]}'
    return True, f'{c["hold"]} stayed {int(hold)} until {c["input"]} was {int(want)}, at all {len(edges)} edges'


def check_moving_at(run, c, sheet):
    edges = edges_of(run, c, sheet)
    if not edges:
        return False, f'no {c["edge"]} edge of {c["port"]}'
    slowest = min(run.speed(i) for i in edges)
    return slowest >= c['min_mm_s'] * (1 - MARGIN), f'slowest {slowest:.1f} mm/s at an edge, at least {c["min_mm_s"]}'


def check_dwell(run, c, sheet):
    shortest = math.inf
    for n, i in enumerate(edges_of(run, c, sheet), 1):
        j = i
        while j + 1 < len(run.t) and np.linalg.norm(run.p[j + 1] - run.p[i]) <= STILL_MM:
            j += 1
        held = (run.t[j + 1] if j + 1 < len(run.t) else run.end) - run.t[i]
        shortest = min(shortest, held)
        if held < c['min_s'] - 0.01:
            return False, f'after edge {n} the TCP moved after {held:.2f} s'
    return True, f'shortest stay {shortest:.2f} s'


def check_dwell_before(run, c, sheet):
    """The TCP stood at least min_s before each edge of an output (a crater fill before the arc goes off)."""
    shortest = math.inf
    for n, i in enumerate(run.edges(c['port'], c['edge'] == 'rising'), 1):
        j = i
        while j > 0 and np.linalg.norm(run.p[j - 1] - run.p[i]) <= STILL_MM:
            j -= 1
        held = run.t[i] - run.t[j]
        shortest = min(shortest, held)
        if held < c['min_s'] - 0.01:
            return False, f'before edge {n} the TCP stood only {held:.2f} s'
    return shortest < math.inf, f'shortest stay before an edge {shortest:.2f} s'


def check_vertical(run, c, sheet):
    limit = c['max_mm_s'] * (1 + MARGIN)
    for n, i in enumerate(run.edges(c['port'], c['edge'] == 'rising'), 1):
        target = run.p[i]
        for step in (-1, 1):                  # the way down to the point, then the way up from it
            j = i
            while 0 <= j + step < len(run.t) and run.p[j + step][2] - target[2] < c['mm'] - 0.5:
                j += step
                if np.linalg.norm(run.p[j][:2] - target[:2]) > c.get('xy_tol_mm', 0.5):
                    way = 'arrival' if step < 0 else 'departure'
                    return False, f'{way} at edge {n} not vertical: {fmt(run.p[j])} over {fmt(target)}'
                if step < 0 and run.speed(j) > limit:
                    return False, f'arrival at edge {n} at {run.speed(j):.0f} mm/s, limit {c["max_mm_s"]}'
    return True, f'vertical within {c.get("xy_tol_mm", 0.5)} mm over the last {c["mm"]} mm, arrivals <= {c["max_mm_s"]} mm/s'


def window(run, c):
    """The samples a check looks at: all, or with "between": a port, from its first rise to its last fall."""
    if not c.get('between'):
        return range(len(run.t))
    rises, falls = run.edges(c['between'], True), run.edges(c['between'], False)
    if not rises or not falls:
        return range(0)
    return range(rises[0], falls[-1] + 1)


def check_min_z(run, c, sheet):
    columns = [np.array(p[:2]) for p in points_of(c['columns'], sheet)]
    radius = c.get('radius_mm', 1.0)
    for i in window(run, c):
        if all(np.linalg.norm(run.p[i][:2] - col) > radius for col in columns) and run.p[i][2] < c['z'] - 0.5:
            return False, f'TCP at {fmt(run.p[i])}, below Z {c["z"]} outside the columns'
    return True, f'Z >= {c["z"]} outside the columns'


def held_points(run, i, part):
    """Corners and face centres of a held part, a box under the TCP turning with the tool."""
    lo, hi = np.array(part['min']), np.array(part['max'])
    pts = [np.array([x, y, z]) for x in (lo[0], hi[0], (lo[0] + hi[0]) / 2) for y in (lo[1], hi[1], (lo[1] + hi[1]) / 2)
           for z in (lo[2], hi[2])]
    return [run.p[i] + run.r[i] @ q for q in pts]


def present(run, o, i):
    """A fixed object is there at sample i - always, or (present_while) only while a signal has a level: a door
    is a wall until Door open says it is open."""
    cond = o.get('present_while')
    return cond is None or run.level(cond['signal'], i) == bool(cond['level'])


def body_points(run, i, c):
    """(point, radius, what) of the tool body at sample i - its axis from the flange to the TCP, the nozzle's free
    tip left out, each point the axis of a cylinder of the body's radius - and of a held part (radius 0)."""
    radius, part, tip = c['body_radius_mm'], c.get('held'), c.get('tip_free_mm', 0.0)
    length = float(np.linalg.norm(run.p[i] - run.flange[i])) or 1.0
    reach = max(0.0, 1.0 - tip / length)
    body = [run.flange[i] + (run.p[i] - run.flange[i]) * s for s in np.linspace(0, reach, 9)]
    held = held_points(run, i, part) if part and run.level(part['port'], i) and \
        (not part.get('while') or run.level(part['while'], i)) else []
    return [(b, radius, 'tool body') for b in body] + [(h, 0.0, 'held part') for h in held]


def check_keep_out(run, c, sheet):
    objects = [o for o in sheet['objects'] if o['kind'] == 'fixed']
    fence = sheet['fence']
    for i in range(len(run.t)):
        for point, inflate, what in body_points(run, i, c):
            for o in (o for o in objects if present(run, o, i)):   # a body point is the axis of a cylinder
                touching = box_distance(point, o['min'], o['max']) < inflate - 0.5 if inflate \
                    else box_depth(point, o['min'], o['max']) > 0.5
                if touching:
                    return False, f'{what} inside {o["name"]} at {fmt(point)} (t {run.t[i] - run.start:.2f} s)'
            out = -box_depth(point, fence['min'], fence['max'])
            if out > 0.5 - inflate:
                return False, f'{what} outside the fence at {fmt(point)}'
    return True, 'tool body and held part clear of every fixed object and inside the fence'


def check_inside_needs(run, c, sheet):
    """While the tool (TCP and body axis) or a held part is inside a box, a signal must have a level; with "body"
    the body and the held part count, not only the TCP (a blank reaches in before the TCP does)."""
    lo, hi = c['box']['min'], c['box']['max']
    want = bool(c['level'])
    for i in range(len(run.t)):
        if run.level(c['signal'], i) == want:
            continue
        points = [(p, what) for p, _, what in body_points(run, i, c['body'])] if c.get('body') else []
        for point, what in [(run.p[i], 'TCP')] + points:
            if box_depth(point, lo, hi) > 0:
                return False, f'{what} at {fmt(point)} inside {c["box_name"]} with {c["signal"]} = {int(not want)}'
    return True, f'inside {c["box_name"]} only with {c["signal"]} = {int(want)}'


def stretch_core(run, first, last, trim):
    """The middle of a stretch by path length, leaving `trim` of it at each end (the speed ramps)."""
    lengths = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(run.p[first:last + 1], axis=0), axis=1))])
    total = lengths[-1]
    keep = [first + k for k in range(len(lengths)) if trim * total <= lengths[k] <= (1 - trim) * total]
    return keep, total


def check_speed(run, c, sheet):
    stretches = run.stretches(c['port'])
    if not stretches:
        return False, f'{c["port"]} never on'
    slowest, fastest = math.inf, 0.0
    for first, last in stretches:
        keep, total = stretch_core(run, first, last, c.get('trim', 0.1))
        if total < c.get('min_length_mm', 1.0):
            continue
        for i in keep:
            v = run.speed(i)
            slowest, fastest = min(slowest, v), max(fastest, v)
    if fastest == 0.0:
        return False, f'the TCP did not move while {c["port"]} was on'
    ok = c['min_mm_s'] * (1 - MARGIN) <= slowest and fastest <= c['max_mm_s'] * (1 + MARGIN)
    return ok, f'{slowest:.1f} to {fastest:.1f} mm/s, window {c["min_mm_s"]} to {c["max_mm_s"]}'


def tool_axis(run, i):
    """The tool's direction: the flange's -Z (ROBOT.md)."""
    return -run.r[i][:, 2]


def check_orientation(run, c, sheet):
    worst = 0.0
    for first, last in run.stretches(c['port']):
        for i in range(first, last + 1):
            want = np.array(c['direction'], dtype=float)
            if c.get('about'):                    # the direction as seen from a centre: rotate it with the TCP
                centre = np.array(c['about']['centre'], dtype=float)
                radial = run.p[i] - centre
                radial[2] = 0.0
                angle = math.atan2(radial[1], radial[0]) - math.radians(c['about']['at_deg'])
                rz = np.array([[math.cos(angle), -math.sin(angle), 0], [math.sin(angle), math.cos(angle), 0], [0, 0, 1]])
                want = rz @ want
            want = want / np.linalg.norm(want)
            off = math.degrees(math.acos(max(-1.0, min(1.0, float(tool_axis(run, i) @ want)))))
            worst = max(worst, off)
            if off > c['tol_deg']:
                return False, f'tool axis {off:.1f} deg off at {fmt(run.p[i])}'
    return worst > 0 or bool(run.stretches(c['port'])), f'within {worst:.2f} deg (tolerance {c["tol_deg"]})'


def check_path(run, c, sheet):
    shape = c['shape']
    stretches = run.stretches(c['port'])
    if len(stretches) != c.get('stretches', 1):
        return False, f'{c["port"]} on {len(stretches)} times, {c.get("stretches", 1)} expected'
    worst = 0.0
    for n, (first, last) in enumerate(stretches):
        pts = run.p[first:last + 1]
        if shape['kind'] == 'line':
            a, b = np.array(shape['from'][n] if isinstance(shape['from'][0], list) else shape['from'], float), \
                np.array(shape['to'][n] if isinstance(shape['to'][0], list) else shape['to'], float)
            d = (b - a) / np.linalg.norm(b - a)
            for p in pts:
                worst = max(worst, float(np.linalg.norm((p - a) - ((p - a) @ d) * d)))
            along = (pts - a) @ d                       # where on the line, from its start: a shifted stretch misses its end
            need = float(np.linalg.norm(b - a))
            tol = c.get('cover_tol_mm', c['tol_mm'])    # a gun switched on the move: its tolerance
            if along.min() > tol or along.max() < need - tol:
                return False, f'stretch {n + 1} covers {along.min():.1f} to {along.max():.1f} mm of the line, 0 to {need:.1f}'
        elif shape['kind'] == 'circle':
            centre, radius = np.array(shape['centre'], float), shape['radius']
            normal = np.array(shape.get('normal', [0, 0, 1]), float)
            normal /= np.linalg.norm(normal)
            swept, last_angle = 0.0, None
            u = np.cross(normal, [1, 0, 0] if abs(normal[0]) < 0.9 else [0, 1, 0])
            u /= np.linalg.norm(u)
            v = np.cross(normal, u)
            for p in pts:
                q = p - centre
                height = float(q @ normal)
                inplane = q - height * normal
                worst = max(worst, abs(height), abs(float(np.linalg.norm(inplane)) - radius))
                angle = math.atan2(float(inplane @ v), float(inplane @ u))
                if last_angle is not None:
                    swept += (angle - last_angle + math.pi) % (2 * math.pi) - math.pi
                last_angle = angle
            if abs(abs(math.degrees(swept)) - shape['angle_deg']) > c.get('angle_tol_deg', 1.0):    # short or long
                return False, f'stretch {n + 1} sweeps {abs(math.degrees(swept)):.1f} deg of {shape["angle_deg"]}'
        elif shape['kind'] == 'contour':
            corners = [np.array(p, float) for p in shape['points']]       # a closed polyline with round corners
            for p in pts:
                worst = max(worst, contour_distance(p, corners, shape.get('corner_radius', 0.0)))
            walked = float(np.sum(np.linalg.norm(np.diff(pts, axis=0), axis=1)))
            if abs(walked - shape['length_mm']) > c.get('cover_tol_mm', c['tol_mm']):        # short, or round twice
                return False, f'stretch {n + 1} runs {walked:.1f} mm of the contour, {shape["length_mm"]} mm long'
        if worst > c['tol_mm']:
            return False, f'stretch {n + 1} off the {shape["kind"]} by {worst:.2f} mm'
    return True, f'within {worst:.2f} mm of the {shape["kind"]}'


def contour_distance(p, corners, radius):
    """Distance from p to a closed rectangle-like contour whose corners are rounded with `radius` (in its plane)."""
    best = math.inf
    n = len(corners)
    for k in range(n):
        a, b = corners[k], corners[(k + 1) % n]
        d = b - a
        length = float(np.linalg.norm(d))
        d = d / length
        s = min(max(float((p - a) @ d), radius), length - radius)    # the straight part between the arcs
        best = min(best, float(np.linalg.norm(p - (a + s * d))))
    if radius > 0:
        for k in range(n):
            prev, here, nxt = corners[k - 1], corners[k], corners[(k + 1) % n]
            u1 = (prev - here) / np.linalg.norm(prev - here)
            u2 = (nxt - here) / np.linalg.norm(nxt - here)
            bis = (u1 + u2) / np.linalg.norm(u1 + u2)
            half = math.acos(max(-1.0, min(1.0, float(u1 @ u2)))) / 2
            centre = here + bis * radius / math.sin(half)
            q = p - centre
            normal = np.cross(u1, u2)
            normal /= np.linalg.norm(normal)
            inplane = q - (q @ normal) * normal
            on_arc = centre + inplane / np.linalg.norm(inplane) * radius
            t1 = here + u1 * radius / math.tan(half)
            t2 = here + u2 * radius / math.tan(half)
            # only the arc between its two tangent points counts
            if float((on_arc - centre) @ (here - centre)) >= float((t1 - centre) @ (here - centre)) - 1e-6:
                best = min(best, float(np.linalg.norm(p - on_arc)))
            best = min(best, float(np.linalg.norm(p - t1)), float(np.linalg.norm(p - t2)))
    return best


def check_switch_at(run, c, sheet):
    expected = points_of(c['points'], sheet)
    found = [run.p[i] for i in run.edges(c['port'], c['edge'] == 'rising')]
    if len(found) != len(expected):
        return False, f'{len(found)} {c["edge"]} edges of {c["port"]}, {len(expected)} expected'
    for n, (got, want) in enumerate(zip(found, expected), 1):
        if np.linalg.norm(got - np.array(want)) > c['tol_mm']:
            return False, f'{c["port"]} {c["edge"]} {n} at {fmt(got)}, expected {fmt(want)} within {c["tol_mm"]} mm'
    return True, f'each within {c["tol_mm"]} mm'


def check_on_for(run, c, sheet):
    stretches = run.stretches(c['port'])
    if not stretches:
        return False, f'{c["port"]} never on'
    lengths = [(run.t[last + 1] if last + 1 < len(run.t) else run.end) - run.t[first] for first, last in stretches]
    ok = min(lengths) >= c['min_s'] - 0.01 and max(lengths) <= c.get('max_s', math.inf) + 0.01
    return ok, f'{c["port"]} on {len(stretches)} time(s), {min(lengths):.2f} to {max(lengths):.2f} s'


def check_count(run, c, sheet):
    n = len(run.edges(c['port'], c['edge'] == 'rising'))
    return n == c['n'], f'{n} {c["edge"]} edges of {c["port"]}, {c["n"]} expected'


def check_ends(run, c, sheet):
    if c.get('stopped'):
        # The program must stop of itself - an error stop, BREAK or RETURN all count - not hang on: a WAIT DI
        # without a timeout is still waiting when the window closes (skeptic review 2026-12-10, K3). With "after",
        # it ends at most within_s after the last rise of that port (the wait's timeout plus the reaction).
        if run.hung:
            return False, 'still executing when the run window closed: it waits on instead of stopping'
        if c.get('after'):
            edges = run.edges(c['after'], True)
            took = run.end - run.t[edges[-1]] if edges else math.inf
            if took > c['within_s']:
                return False, f'ended {took:.1f} s after the last rise of {c["after"]}, at most {c["within_s"]} s'
        return True, f'stopped of itself ({run.fault or "READY"})'
    if not run.ended:
        return False, run.fault or 'the run did not end READY'
    if c.get('at_home'):
        home = json.load(open(RUNTIME, encoding='utf-8'))['home_pose']
        last = run.samples[-1]['q']
        off = max(abs(a - b) for a, b in zip(last, home))
        if off > 0.05:
            return False, f'ended READY but {off:.2f} deg from HOME'
    return True, 'ended READY' + (' at HOME' if c.get('at_home') else '')


CHECKS = {
    'positions': check_positions, 'input_at': check_input_at, 'still_until': check_still_until,
    'dwell': check_dwell, 'vertical': check_vertical, 'min_z': check_min_z, 'keep_out': check_keep_out,
    'inside_needs': check_inside_needs, 'speed': check_speed, 'orientation': check_orientation,
    'path': check_path, 'switch_at': check_switch_at, 'count': check_count, 'ends': check_ends,
    'on_for': check_on_for, 'dwell_before': check_dwell_before, 'moving_at': check_moving_at,
    'holds_until': check_holds_until,
}


def points_of(spec, sheet):
    """A list of XYZ points: given, a measurement by name, or the sheet's pattern places."""
    places = [list(p[1:]) for p in sheet_data.pattern_places(sheet)]
    if spec == 'pattern':
        return places
    out = []
    for item in spec:
        if isinstance(item, dict):                     # {"place": n}: the n-th place of the pattern
            out.append(places[item['place'] - 1])
        elif isinstance(item, str):
            out.append(next(m['pose'][:3] for m in sheet['measurements'] if m['name'] == item))
        else:
            out.append(item[:3])
    return out


# --- runs ----------------------------------------------------------------------------------------------------

def table_for(sheet, scenario):
    """The cell's table for a scenario: the sheet's, with the scenario's changes to some inputs."""
    return sheet_data.cell_signals(sheet, scenario.get('inputs'), slow=True)


RESET_FILE = 'GRADER_RESET.hexaprogram'


def reset_outputs(cli, sheet, programs_dir):
    """The start state of the sheet - every output 0 - before a measured run: a run that stopped on a fault
    leaves the gripper's output on. A program of SET DO 0 steps, written, run and removed again."""
    ports = sorted({int(s['port'].split()[1]) for s in sheet['signals']
                    if s['port'].startswith('DO') and s['driven_by'] == 'program'})
    steps = [{'base_id': 0, 'comment': f'SET DO[{port}]=LOW', 'id': n, 'io_port': port, 'io_state': False,
              'tool_id': 0, 'type': 'SetDO'} for n, port in enumerate(ports)]
    path = os.path.join(programs_dir, RESET_FILE)
    with open(path, 'w', encoding='utf-8') as f:
        json.dump({'formatVersion': 9, 'program': {'name': RESET_FILE.split('.')[0], 'steps': steps}}, f, indent=1)
    try:
        if not grade.load_through_file_tab(cli, RESET_FILE):
            return False
        return start_and_wait(cli, 30.0)[0] == 'READY'
    finally:
        os.remove(path)


def start_and_wait(cli, timeout_s):
    """RUN from the RUN tab, then until the robot is READY or ERROR; (status, start time, end time)."""
    cli.call('press', 'main.editor.run')
    start = time.time()
    deadline = start + 15.0
    while not cli.call('press', 'main.editor.run.run').get('ok') and time.time() < deadline:
        time.sleep(grade.POLL_PERIOD_S)
    cli.value('wait', 'main.status.robot', '--equals', 'MOVING', '--timeout', '3', timeout=8.0)
    status = cli.poll('main.status.robot', lambda text: text in ('READY', 'ERROR'), timeout_s)
    return status, start, time.time()


def measure(cli, sheet, deployment, programs_dir, file_name, scenario, robot, tool, timeout_s):
    """Runs the program once in REAL from HOME, all outputs 0, under the scenario's cell table; the Run."""
    path = os.path.join(deployment, 'cell_signals.json')
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(table_for(sheet, scenario), f, indent=2)
    time.sleep(TABLE_RELOAD_S)          # the simulator rereads it, the requests count from 1 again
    grade.close_dialogs(cli)
    grade.clear_error(cli)
    switched, why = grade.set_mode(cli, 'REAL')
    if not switched:
        return None, f'could not switch to REAL: {why}'
    if not reset_outputs(cli, sheet, programs_dir):
        return None, 'the outputs could not be set to 0 before the run'
    if not grade.load_through_file_tab(cli, file_name):
        return None, f'{file_name} did not load'
    grade.go_home(cli)
    status, start, end = start_and_wait(cli, scenario.get('timeout_s', timeout_s))
    hung = status not in ('READY', 'ERROR')
    if hung:                             # still executing (waiting) when the window closed: stop it for the next run
        cli.call('press', 'main.editor.run')
        cli.call('press', 'main.editor.run.stop')
        cli.poll('main.status.robot', lambda text: text in ('READY', 'ERROR'), 15.0)
    fault = ''
    if status == 'ERROR':
        cli.call('press', 'main.status.robot')
        fault = cli.value('read', 'diagnostics.message') or 'ERROR'
        cli.call('press', 'diagnostics.close')
        grade.clear_error(cli)
    time.sleep(0.3)                      # the last trace lines
    trace = os.path.join(deployment, 'trace.csv')
    before = kinematics.last_before(trace, start)
    samples = ([before] if before else []) + kinematics.read_trace(trace, start, end + 0.3)
    grade.set_mode(cli, 'SIM')
    if len(samples) < 2:
        return None, 'the trace holds no motion of this run'
    return Run(samples, robot, tool, start, end, status == 'READY', fault, hung), ''


def saved_by_editor(deployment, file_name, path):
    """The saved program comes from the program editor (STANDARD.md section 8): the controller's log has SAVE
    pressed through the agent link and then the file saved under its name, and the file has not changed since
    its last such save - a program written as a file, or rewritten after the save, is not the editor's.
    (True or False, the detail.)"""
    log_path = os.path.join(deployment, 'logs', 'hexadesktop_debug.log')
    pressed, saved_at = False, None
    with open(log_path, encoding='utf-8', errors='replace') as f:
        for line in f:
            if 'AGENT: press main.editor.file.save' in line:
                pressed = True
            elif pressed and f"Program '{file_name}' saved successfully" in line:
                saved_at = datetime.datetime.strptime(line[1:24], '%Y-%m-%d %H:%M:%S.%f').timestamp()
                pressed = False
    if saved_at is None:
        return False, f'{path}: no SAVE of {file_name} through the program editor in the controller log'
    if os.path.getmtime(path) > saved_at + 2.0:
        return False, f'{path}: changed after its last save from the program editor'
    return True, f'{path}, saved from the program editor'


def grade_sheet(task_id, sheet, cli, programs_dir, deployment, with_cycle_reference=True, require_editor=True):
    """The verdict of a task in the standard. require_editor=False only for the bench's own broken variants,
    which the self-test writes as files."""
    started = time.time()
    g = sheet['grade']
    file_name = sheet['program'] + '.hexaprogram'
    criteria, metrics = [], {}
    path = os.path.join(programs_dir, file_name)
    saved = os.path.isfile(path)
    detail = path if saved else 'no such file'
    if saved and require_editor:
        saved, detail = saved_by_editor(deployment, file_name, path)
    criteria.append(grade.criterion(g['texts']['saved'], saved, detail))
    saved = os.path.isfile(path)
    if saved:
        program = json.load(open(path, encoding='utf-8'))['program']
        steps = program.get('steps', [])
        metrics['steps'] = sum(1 for s in steps if s.get('type') != 'Comment')
        for need in g.get('has_step', []):
            found = any(s.get('type') == need['type'] for s in steps)
            criteria.append(grade.criterion(need['text'], found, f'a {need["type"]} step' + ('' if found else ' is missing')))
        if sheet.get('start_program'):
            original = os.path.join(BENCH, 'tasks', task_id, 'start', sheet['start_program'])
            in_library = os.path.join(programs_dir, sheet['start_program'])
            same = os.path.isfile(in_library) and filecmp.cmp(original, in_library, shallow=False)
            criteria.append(grade.criterion(g['texts']['start_unchanged'], same, 'identical' if same else 'changed or missing'))
        grade.close_dialogs(cli)
        grade.clear_error(cli)
        loaded = grade.load_through_file_tab(cli, file_name)
        check = cli.poll('main.editor.check', lambda text: bool(text) and 'checking' not in text.lower(), 30.0) if loaded else ''
        clean = check.startswith('CHECK') and 'error' not in check.lower()
        criteria.append(grade.criterion(g['texts']['check_ok'], loaded and clean,     # notices are allowed
                                        check or 'the program did not load'))
        if loaded:
            robot = kinematics.Robot(URDF)
            tool = next(t['tcp'] for t in sheet['tools'] if t['slot'] == g.get('tool', sheet['tools'][0]['slot']))
            runs = {}
            for scenario in g['scenarios']:
                run, why = measure(cli, sheet, deployment, programs_dir, file_name, scenario, robot, tool,
                                   g.get('run_timeout_s', 180))
                runs[scenario['name']] = run
                if run is not None:
                    metrics[f'cycle_s_{scenario["name"]}'] = round(run.end - run.start, 2)
                for c in scenario['checks']:
                    if run is None:
                        criteria.append(grade.criterion(c['text'], False, why))
                        continue
                    ok, detail = CHECKS[c['type']](run, c, sheet)
                    criteria.append(grade.criterion(c['text'], bool(ok), f'[{scenario["name"]}] {detail}'))
            if g.get('cycle'):
                criteria.append(cycle_criterion(g['cycle'], runs, cli, sheet, deployment, programs_dir, task_id,
                                                robot, tool, metrics))
            with open(os.path.join(deployment, 'cell_signals.json'), 'w', encoding='utf-8') as f:
                json.dump(table_for(sheet, {}), f, indent=2)
    return {'task': task_id, 'grader': GRADER_VERSION, 'program_file': file_name,
            'passed': all(item['passed'] for item in criteria), 'criteria': criteria, 'metrics': metrics,
            'grading_s': round(time.time() - started, 1)}


def cycle_criterion(spec, runs, cli, sheet, deployment, programs_dir, task_id, robot, tool, metrics):
    run = runs.get(spec.get('scenario', 'normal'))
    if run is None or not run.ended:
        return grade.criterion(spec['text'], False, 'no complete run to time')
    cycle = run.end - run.start
    if 'max_s' in spec:
        return grade.criterion(spec['text'], cycle <= spec['max_s'], f'{cycle:.2f} s, limit {spec["max_s"]} s')
    start_file = sheet['start_program']
    start_run, why = measure(cli, sheet, deployment, programs_dir, start_file, {}, robot, tool, 180)
    if start_run is None or not start_run.ended:
        return grade.criterion(spec['text'], False, why or 'the start program did not run to its end')
    ratio = cycle / (start_run.end - start_run.start)
    metrics['cycle_ratio_to_start'] = round(ratio, 3)
    return grade.criterion(spec['text'], ratio <= spec['max_ratio'],
                           f'{cycle:.2f} s against {start_run.end - start_run.start:.2f} s = {ratio:.0%}')
