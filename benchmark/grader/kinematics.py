"""The robot as the controller has it, from its URDF: the flange pose and a tool's TCP for a set of axis angles,
and the run trace of the UDP simulator (HexaStudio requirement REQ-TWIN-12) read back.

Poses are X, Y, Z (mm) and RX, RY, RZ (deg) in the robot's base frame, R = Rz*Ry*Rx (ROBOT.md). A tool's TCP is
an offset in the flange frame, the same six numbers.
"""
import csv
import math
import xml.etree.ElementTree as ET

import numpy as np


def rotation(rx, ry, rz):
    """R = Rz*Ry*Rx from degrees."""
    x, y, z = (math.radians(v) for v in (rx, ry, rz))
    cx, sx, cy, sy, cz, sz = math.cos(x), math.sin(x), math.cos(y), math.sin(y), math.cos(z), math.sin(z)
    return (np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]]) @ np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
            @ np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]]))


def angles(r):
    """RX, RY, RZ in degrees of R = Rz*Ry*Rx."""
    ry = -math.asin(max(-1.0, min(1.0, r[2, 0])))
    rx = math.atan2(r[2, 1], r[2, 2])
    rz = math.atan2(r[1, 0], r[0, 0])
    return tuple(math.degrees(v) for v in (rx, ry, rz))


def _about(axis, q):
    a = axis / np.linalg.norm(axis)
    m = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + math.sin(q) * m + (1 - math.cos(q)) * m @ m


class Robot:
    """The kinematic chain base_link -> flange of the URDF."""

    def __init__(self, urdf_path):
        robot = ET.parse(urdf_path).getroot()
        joints = {j.find('child').get('link'): j for j in robot.findall('joint')}
        parents = {j.find('parent').get('link') for j in joints.values()}
        link = [c for c in joints if c not in parents][0]
        chain = []
        while link in joints:
            chain.append(joints[link])
            link = joints[link].find('parent').get('link')
        chain.reverse()
        self.name = robot.get('name')
        self.steps = []
        for j in chain:
            o = j.find('origin')
            rpy = [float(v) for v in o.get('rpy').split()]
            self.steps.append((np.array([float(v) for v in o.get('xyz').split()]),
                               rotation(*(math.degrees(v) for v in rpy)),
                               None if j.get('type') == 'fixed'
                               else np.array([float(v) for v in j.find('axis').get('xyz').split()])))

    def flange(self, q_deg):
        """The flange's position (mm) and rotation for axis angles A1..A6 (deg)."""
        r, p, i = np.eye(3), np.zeros(3), 0
        for xyz, r0, axis in self.steps:
            p = p + r @ xyz
            r = r @ r0
            if axis is not None:
                r = r @ _about(axis, math.radians(q_deg[i]))
                i += 1
        return p * 1000.0, r

    def tcp(self, q_deg, tool):
        """A tool's TCP position (mm) and rotation; `tool` is its offset X, Y, Z, RX, RY, RZ in the flange frame."""
        p, r = self.flange(q_deg)
        return p + r @ np.array(tool[:3], dtype=float), r @ rotation(*tool[3:])


def read_trace(path, start=None, end=None):
    """The trace's samples between two PC times (seconds, either may be None): dicts t, q (6 axes, deg), do, di
    (bit n-1 = port n). A sample holds until the next one - the robot did not move in between."""
    samples = []
    with open(path, encoding='utf-8', newline='') as f:
        for row in csv.DictReader(f):
            t = float(row['t_unix_s'])
            if (start is not None and t < start) or (end is not None and t > end):
                continue
            samples.append({'t': t, 'q': [float(row[f'a{i}_deg']) for i in range(1, 7)],
                            'do': int(row['do']), 'di': int(row['di'])})
    return samples


def last_before(path, time):
    """The last sample of the trace at or before `time` (where the robot stood then); None if there is none."""
    last = None
    with open(path, encoding='utf-8', newline='') as f:
        for row in csv.DictReader(f):
            if float(row['t_unix_s']) > time:
                break
            last = row
    if last is None:
        return None
    return {'t': float(last['t_unix_s']), 'q': [float(last[f'a{i}_deg']) for i in range(1, 7)],
            'do': int(last['do']), 'di': int(last['di'])}
