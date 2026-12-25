"""Operator's-Path Benchmark task sheets (STANDARD.md).

  py -3 sheet/build_sheet.py <task folder>        task.json -> TASK.md and cell.png beside it
  py -3 sheet/build_sheet.py --robot <out folder> ROBOT.md from the controller configuration
  py -3 sheet/build_sheet.py --checks <bench>     CHECKS.md: what the grader checks in every task

task.json is checked against sheet/schema.json first (the subset of JSON Schema the schema uses).
"""
import argparse
import json
import math
import os
import re
import sys
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import product  # noqa: E402

CONFIGS = product.CONFIGS

CANNOT_SEE = ("You do not see the cell. HexaStudio shows only the robot and its tool. The objects below exist only "
              "in this sheet: the controller does not know them, so CHECK and RUN will not warn you if the tool or a "
              "part it holds would hit one. The grader checks the tool body (the cylinder in the Tool table) and the "
              "part it holds against them; the robot arm itself is not checked.")
CLOSING = ("Build the program in the program editor, the way an operator does; never write program files yourself. "
           "Nobody can answer questions during the task. If something is unclear, choose, and name your choice in "
           "your last message.")
KINDS = {'fixed': 'keep out',
         'part': 'a workpiece where it starts, touched only at its pick',
         'target': 'where parts go, empty at the start, touched only at its places'}


# --- the schema check (the subset schema.json uses) ---------------------------------------------------------------

def check(value, schema, root, path='task'):
    if '$ref' in schema:
        schema = root['$defs'][schema['$ref'].split('/')[-1]]
    if 'anyOf' in schema:
        errors = [check(value, s, root, path) for s in schema['anyOf']]
        return [] if any(not e for e in errors) else [f'{path}: matches none of the allowed forms']
    errors = []
    types = schema.get('type')
    if types:
        names = types if isinstance(types, list) else [types]
        kinds = {'object': dict, 'array': list, 'string': str, 'null': type(None), 'boolean': bool}
        ok = False
        for name in names:
            if name in ('number', 'integer'):
                ok |= isinstance(value, (int, float)) and not isinstance(value, bool) and (name == 'number' or float(value).is_integer())
            else:
                ok |= isinstance(value, kinds[name])
        if not ok:
            return [f'{path}: expected {types}, got {type(value).__name__}']
    if 'const' in schema and value != schema['const']:
        errors.append(f'{path}: must be {schema["const"]!r}')
    if 'enum' in schema and value not in schema['enum']:
        errors.append(f'{path}: must be one of {schema["enum"]}')
    if 'pattern' in schema and isinstance(value, str) and not re.search(schema['pattern'], value):
        errors.append(f'{path}: {value!r} does not match {schema["pattern"]}')
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if 'minimum' in schema and value < schema['minimum']:
            errors.append(f'{path}: below {schema["minimum"]}')
        if 'maximum' in schema and value > schema['maximum']:
            errors.append(f'{path}: above {schema["maximum"]}')
        if 'exclusiveMinimum' in schema and value <= schema['exclusiveMinimum']:
            errors.append(f'{path}: must be above {schema["exclusiveMinimum"]}')
    if isinstance(value, list):
        if len(value) < schema.get('minItems', 0) or len(value) > schema.get('maxItems', 10 ** 9):
            errors.append(f'{path}: {len(value)} items, allowed {schema.get("minItems", 0)}..{schema.get("maxItems", "any")}')
        if 'items' in schema:
            for i, item in enumerate(value):
                errors += check(item, schema['items'], root, f'{path}[{i}]')
    if isinstance(value, dict):
        for key in schema.get('required', []):
            if key not in value:
                errors.append(f'{path}: {key} missing')
        props = schema.get('properties', {})
        for key, item in value.items():
            if key in props:
                errors += check(item, props[key], root, f'{path}.{key}')
            elif schema.get('additionalProperties') is False:
                errors.append(f'{path}: {key} is not part of the standard')
    return errors


def done_texts(t):
    """Every "Done means" criterion and sub-item, as written."""
    out = []
    for c in t['done']:
        out += [c] if isinstance(c, str) else [c['text']] + c['items']
    return out


def consistency(t):
    """What the schema cannot say: names that must exist, inputs the simulator can answer, and no check of the
    grader that tests something the sheet does not say."""
    errors = []
    ports = {s['port'] for s in t['signals']}
    for i, s in enumerate(t['signals']):
        if 'source' in s and 'timing' in s:
            errors.append(f'task.signals[{i}]: timing is written from the source; give one, not both')
        if 'source' in s and not s['port'].startswith('DI'):
            errors.append(f'task.signals[{i}]: only an input has a source')
        for key in ('follows', 'latch'):
            if key in s.get('source', {}) and s['source'][key] not in ports:
                errors.append(f'task.signals[{i}].source: {s["source"][key]} is not in the signal table')
    if t.get('grade'):
        texts = set(done_texts(t))
        g = t['grade']
        named = list(g['texts'].values()) + [h['text'] for h in g.get('has_step', [])] + \
            ([g['cycle']['text']] if g.get('cycle') else []) + [c['text'] for s in g['scenarios'] for c in s['checks']]
        for text in named:
            if text not in texts:
                errors.append(f'task.grade: a check tests "{text[:60]}...", which is not a Done criterion')
        for text in sorted(texts - set(named)):
            errors.append(f'task.done: no check of the grader tests "{text[:60]}..."')
    names = {m['name'] for m in t['measurements']}
    if t.get('pattern') and t['pattern']['from'] not in names:
        errors.append(f'task.pattern.from: no measurement named {t["pattern"]["from"]!r}')
    if t.get('pattern') and sorted(t['pattern']['order']) != ['X', 'Y', 'Z']:
        errors.append('task.pattern.order: must name X, Y and Z once each')
    slots = {tool['slot'] for tool in t['tools']} | {0}
    for i, m in enumerate(t['measurements']):
        if m['tool'] not in slots:
            errors.append(f'task.measurements[{i}].tool: tool {m["tool"]} is not in the task')
    return errors


# --- shared ---------------------------------------------------------------------------------------------------

def num(v):
    return str(int(v)) if float(v).is_integer() else f'{v:.2f}'.rstrip('0').rstrip('.')


def fence_text(fence):
    parts = []
    for i, axis in enumerate('XYZ'):
        lo, hi = fence['min'][i], fence['max'][i]
        if lo is not None and hi is not None:
            parts.append(f'{num(lo)} ≤ {axis} ≤ {num(hi)}')
        elif lo is not None:
            parts.append(f'{axis} ≥ {num(lo)}')
        elif hi is not None:
            parts.append(f'{axis} ≤ {num(hi)}')
    return ', '.join(parts[:-1]) + ' and ' + parts[-1] if len(parts) > 1 else parts[0]


def driven(signal):
    return {'program': 'the program', 'operator': 'the operator'}.get(signal['driven_by']) or f'the {signal.get("device", "cell")}'


def timing_text(signal, t):
    """The Timing cell of an input, written from its source - what the simulator does, in words."""
    source = signal.get('source')
    if not source:
        return signal.get('timing', '-')
    names = {s['port']: s['name'] for s in t['signals']}

    def after(seconds):
        return 'at once' if not seconds else f'{num(seconds)} s after'

    if 'constant' in source:
        return f'always {source["constant"]}'
    delay = source.get('delay_s', 0)

    def span(quick, slow):
        """A delay, or a range when the device answers sometimes quicker, sometimes slower."""
        return f'{num(quick)} s' if slow is None or slow <= quick else f'{num(quick)} to {num(slow)} s'
    if 'follows' in source:
        other = names[source['follows']]
        on, off = (0, 1) if source.get('invert') else (1, 0)
        off_delay = source.get('off_delay_s', delay)
        off_max = source.get('off_delay_max_s', source.get('delay_max_s') if 'off_delay_s' not in source else None)

        def when(level, seconds, slowest):
            if not seconds and not slowest:
                return f'when {other} goes to {level}'
            return f'once {other} has been {level} for {span(seconds, slowest)}'
        return f'{on} {when(1, delay, source.get("delay_max_s"))}, {off} {when(0, off_delay, off_max)}'
    other = names[source['latch']]
    resets = [other] + [names[p] for p in source.get('until', [])]
    rise = 'at once' if not delay and not source.get('delay_max_s') else f'{span(delay, source.get("delay_max_s"))} after'
    return (f'1 {rise} {other} goes to 1; 0 again when ' + ' or '.join(resets) + ' goes to 1')


def pattern_places(t):
    """The derived places of the pattern, numbered in its order: [(n, x, y, z)]. The grader uses the same."""
    p = t.get('pattern')
    if not p:
        return []
    origin = next(m['pose'] for m in t['measurements'] if m['name'] == p['from'])
    axes = {'X': 0, 'Y': 1, 'Z': 2}
    first, second, third = (axes[a] for a in p['order'])
    places = []
    for k in range(p['counts'][third]):
        for j in range(p['counts'][second]):
            for i in range(p['counts'][first]):
                step = [0, 0, 0]
                step[first], step[second], step[third] = i, j, k
                places.append((len(places) + 1,) + tuple(origin[a] + step[a] * p['pitch'][a] for a in range(3)))
    return places


def pattern_text(p):
    runs = []
    for a, axis in enumerate('XYZ'):
        if p['counts'][a] > 1:
            sign = '+' if p['pitch'][a] > 0 else '-'
            runs.append(f'{p["counts"][a]} along {sign}{axis} {num(abs(p["pitch"][a]))} mm apart')
    total = p['counts'][0] * p['counts'][1] * p['counts'][2]
    return (f'{p["name"]}: {total} places, {", ".join(runs)}, starting at {p["from"]}; numbered along '
            f'{p["order"][0]} first, then {p["order"][1]}, then {p["order"][2]} (cell.png).')


# --- TASK.md --------------------------------------------------------------------------------------------------

def task_md(t):
    side = 'along X' if t['view']['side'] == 'YZ' else 'along Y'
    out = [f'# {t["id"]} - {t["title"]}', '',
           f'Family: {t["family"]} · Time limit: {t["time_limit_min"]} minutes · '
           f'Program: `{t["program"]}.hexaprogram` · Sheet {t["sheet"]}', '',
           '## The cell in brief', '', ' '.join(t['brief']) + f' `cell.png` shows the cell from above and {side}.', '',
           '## What you cannot see', '', CANNOT_SEE, '', '## Objects', '', 'Robot base frame, millimetres.', '',
           '| Object | Kind | X from | X to | Y from | Y to | Z from | Z to |',
           '| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: |']
    signal_names = {sig['port']: sig['name'] for sig in t['signals']}
    for o in t['objects']:
        notes = [o['note']] if o.get('note') else []
        if o.get('present_while'):          # a door: a wall only while its sensor says it is not open
            cond = o['present_while']
            notes.append(f'there only while {signal_names.get(cond["signal"], cond["signal"])} is {cond["level"]}')
        name = o['name'] + (f' ({"; ".join(notes)})' if notes else '')
        out.append(f'| {name} | {o["kind"]} | ' + ' | '.join(num(o[k][i]) for i in range(3) for k in ('min', 'max')) + ' |')
    kinds = [k for k in KINDS if any(o['kind'] == k for o in t['objects'])]
    out += ['', 'Kinds: ' + '; '.join(f'{k} - {KINDS[k]}' for k in kinds) + '.', '',
            f'The fence: the tool body and a held part stay at {fence_text(t["fence"])}.', '', 'Rules of the cell:', '']
    out += [f'- {r}' for r in t['cell_rules']] or ['None.']
    out += ['', '## Tool and bases', '',
            '| Slot | Name | TCP from the flange (X, Y, Z mm; RX, RY, RZ °) | Body | Driven by |',
            '| :--- | :--- | :--- | :--- | :--- |']
    for tool in t['tools']:
        tcp = ', '.join(num(v) for v in tool['tcp'][:3]) + '; ' + ', '.join(num(v) for v in tool['tcp'][3:])
        out.append(f'| {tool["slot"]} | {tool["name"]} | {tcp} | cylinder, radius {num(tool["body_radius_mm"])} mm, '
                   f'flange to TCP | {tool["driven_by"]} |')
    out += [''] + [tool['note'] for tool in t['tools'] if tool.get('note')]
    if t.get('bases'):
        out += ['', '| Base | Name | Offset in the world (X, Y, Z mm; RX, RY, RZ °) |', '| :--- | :--- | :--- |']
        out += [f'| {b["slot"]} | {b["name"]} | ' + ', '.join(num(v) for v in b['offset'][:3]) + '; '
                + ', '.join(num(v) for v in b['offset'][3:]) + ' |' for b in t['bases']]
    else:
        out += ['', 'Bases: only base 0 (the world).']
    out += ['', '## Signals', '']
    if t['signals']:
        out += ['| Signal | Port | Meaning | Timing | Driven by |', '| :--- | :--- | :--- | :--- | :--- |']
        out += [f'| {s["name"]} | {s["port"]} | {s["meaning"]} | {timing_text(s, t)} | {driven(s)} |' for s in t['signals']]
    else:
        out.append('None.')
    out += ['', '## Measurements', '']
    if t['measurements']:
        out += ['Taken by the technician with the robot, as printed from the pendant; angles as in ROBOT.md.', '',
                '| Point | What the tool touches | Tool | Base | X | Y | Z | RX | RY | RZ |',
                '| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |']
        out += [f'| {m["name"]} | {m["touches"]} | {m["tool"]} | {m["base"]} | ' + ' | '.join(num(v) for v in m['pose']) + ' |'
                for m in t['measurements']]
    else:
        out.append('None.')
    drawing = ([pattern_text(t['pattern'])] if t.get('pattern') else []) + t['drawing']
    out += ['', '## Drawing data', ''] + ([f'- {d}' for d in drawing] or ['None.'])
    if t.get('process_document'):
        out += ['', f'Process document: {t["process_document"]}.']
    out += ['', '## The job', '', t['job']['goal'], ''] + [f'- {r}' for r in t['job']['rules']]
    s = t['start']
    out += ['', '## Start state', '',
            f'{s["mode"]}. The robot {s["robot"]}. Tool {s["jog_tool"]} and base {s["jog_base"]} selected in the jog panel. '
            f'{s["outputs"]}. The program editor {s["editor"]}. SPEED {num(s["speed_pct"])} %.', '', '## Done means', '']
    for c in t['done']:
        if isinstance(c, str):
            out.append(f'- {c}')
        else:
            out.append(f'- {c["text"]}')
            out += [f'  - {i}' for i in c['items']]
    out += ['', CLOSING, '']
    return '\n'.join(out)


# --- cell.png ---------------------------------------------------------------------------------------------------

def cell_png(t, path):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.patches import Circle, Rectangle

    ink, muted, grid = '#1f2933', '#6b7785', '#d5dbe1'
    fills = {'fixed': '#d3dde8', 'part': '#e8b84a', 'target': 'none'}
    edges = {'fixed': ink, 'part': ink, 'target': '#a8781c'}
    styles = {'fixed': '-', 'part': '-', 'target': (0, (4, 3))}
    h = 0 if t['view']['side'] == 'XZ' else 1           # the side view's horizontal axis
    fence = t['fence']
    xs = [v for o in t['objects'] for v in (o['min'][0], o['max'][0])] + [-120, 280]   # the base and its axis arrows
    ys = [v for o in t['objects'] for v in (o['min'][1], o['max'][1])] + [-160, 280]
    zs = [v for o in t['objects'] for v in (o['min'][2], o['max'][2])] + [0] + [lv['z'] for lv in t['view'].get('levels', [])]
    for i, vals in enumerate((xs, ys, zs)):
        vals += [v for v in (fence['min'][i], fence['max'][i]) if v is not None]
    pad = 90
    lim = [(min(v) - pad, max(v) + pad) for v in (xs, ys, zs)]

    fig, (top, side) = plt.subplots(1, 2, figsize=(13, 6.4))

    def rect(ax, a0, a1, b0, b1, kind, z):
        ax.add_patch(Rectangle((a0, b0), a1 - a0, b1 - b0, fc=fills[kind], ec=edges[kind], lw=1.0, ls=styles[kind], zorder=z))

    for n, o in enumerate(sorted(t['objects'], key=lambda o: (o['kind'] == 'target', o['max'][2]))):
        z = 2 + n * 0.01
        rect(top, o['min'][0], o['max'][0], o['min'][1], o['max'][1], o['kind'], z)
        rect(side, o['min'][h], o['max'][h], o['min'][2], o['max'][2], o['kind'], z)
        if o['kind'] == 'fixed':
            top.text(o['min'][0] + 12, o['min'][1] + 8, o['name'], fontsize=8.5, color=ink, va='bottom', zorder=9)
        elif o['kind'] == 'part':
            top.text(o['max'][0] + 12, (o['min'][1] + o['max'][1]) / 2, o['name'], fontsize=8, color=ink, va='center', zorder=9)
    for m in t['measurements']:
        x, y, zz = m['pose'][:3]
        for ax, a, b in ((top, x, y), (side, (x, y)[h], zz)):
            ax.plot(a, b, marker='+', color=ink, ms=11, mew=1.6, zorder=10)
        top.text(x + 14, y - 14, m['name'], fontsize=8, color=ink, va='top', zorder=10,
                 bbox=dict(fc='white', ec='none', alpha=0.75, pad=0.6))
        side.text((x, y)[h] + 14, zz + 14, m['name'], fontsize=8, color=ink, va='bottom', zorder=10,
                  bbox=dict(fc='white', ec='none', alpha=0.75, pad=0.6))
    # The pattern's numbers: one label per column of places, above the place so the measured mark stays clear.
    columns = {}
    for n, x, y, _ in pattern_places(t):
        columns.setdefault((round(x, 3), round(y, 3)), []).append(n)
    lift = 0.3 * abs(t['pattern']['pitch'][1]) if t.get('pattern') and t['pattern']['counts'][1] > 1 else 30
    for (x, y), numbers in columns.items():
        top.text(x, y + lift, ' / '.join(str(n) for n in numbers), fontsize=8, color=ink, ha='center', va='center', zorder=11)
    for lv in t['view'].get('levels', []):
        side.axhline(lv['z'], color='#b4562f', lw=1.1, ls=(0, (6, 4)), zorder=1)
        side.text(lim[h][0] + 20, lv['z'] + 10, lv['text'], fontsize=8, color='#b4562f', va='bottom')
    # The fence.
    f0 = [fence['min'][i] if fence['min'][i] is not None else lim[i][0] for i in range(3)]
    f1 = [fence['max'][i] if fence['max'][i] is not None else lim[i][1] for i in range(3)]
    top.add_patch(Rectangle((f0[0], f0[1]), f1[0] - f0[0], f1[1] - f0[1], fc='none', ec=muted, lw=1.0, ls=(0, (5, 4)), zorder=1))
    top.text(f0[0] + 15, f1[1] - 15, 'Fence: ' + fence_text(fence), fontsize=8, color=muted, va='top')
    for v in (fence['min'][h], fence['max'][h]):
        if v is not None:
            side.axvline(v, color=muted, lw=1.0, ls=(0, (5, 4)), zorder=1)
    if fence['max'][2] is not None:
        side.axhline(fence['max'][2], color=muted, lw=1.0, ls=(0, (5, 4)), zorder=1)
        side.text(lim[h][0] + 20, fence['max'][2] + 10, f'Fence: Z ≤ {num(fence["max"][2])}', fontsize=8, color=muted, va='bottom')
    # The robot base and the axes.
    top.add_patch(Circle((0, 0), 90, fc='white', ec=ink, lw=1.2, zorder=5))
    top.text(0, -110, 'Robot base', ha='center', va='top', fontsize=8.5, color=ink, zorder=9)
    for dx, dy, lab in ((220, 0, 'X'), (0, 220, 'Y')):
        top.annotate('', xy=(dx, dy), xytext=(0, 0), arrowprops=dict(arrowstyle='->', color=ink, lw=1.4), zorder=6)
        top.text(dx * 1.1 + (8 if dx else 0), dy * 1.1, lab, fontsize=10, color=ink, ha='center', va='center')
    side.plot(0, 0, marker='^', color=ink, ms=8, zorder=6, clip_on=False)
    side.text(0, -18, 'A1 axis', ha='center', va='top', fontsize=8, color=muted)
    side.axhline(0, color=ink, lw=1.0, zorder=1)
    side.text(lim[h][1] - 15, -15, 'floor Z 0', ha='right', va='top', fontsize=8, color=muted)
    top.set_xlim(*lim[0])
    top.set_ylim(*lim[1])
    side.set_xlim(*lim[h])
    side.set_ylim(min(-80, lim[2][0]), lim[2][1])
    top.set_title('Top view (robot base frame, mm)', fontsize=11, color=ink, loc='left')
    side.set_title(f'Side view along {"Y" if h == 0 else "X"} (mm)', fontsize=11, color=ink, loc='left')
    top.set_xlabel('X', color=muted)
    top.set_ylabel('Y', color=muted)
    side.set_xlabel('XY'[h], color=muted)
    side.set_ylabel('Z', color=muted)
    for ax in (top, side):
        ax.set_aspect('equal')
        ax.tick_params(labelsize=8, colors=muted)
        for spine in ax.spines.values():
            spine.set_color(grid)
        ax.grid(color=grid, lw=0.5, zorder=0)
        ax.set_axisbelow(True)
    fig.suptitle(f'{t["id"]}: {t["title"]}. Drawn from the task data; the numbers are in TASK.md.', fontsize=11,
                 color=ink, x=0.01, ha='left')
    fig.tight_layout(rect=[0, 0, 1, 0.95])
    fig.savefig(path, dpi=130)
    plt.close(fig)


# --- ROBOT.md ---------------------------------------------------------------------------------------------------

def robot_md():
    import numpy as np

    config = json.load(open(os.path.join(CONFIGS, 'hexacore.hexaconfig'), encoding='utf-8'))
    runtime = json.load(open(os.path.join(CONFIGS, 'hexacore.hexaruntime'), encoding='utf-8'))
    urdf_path = product.URDF
    limits = config['definition']['axisLimits']
    home = runtime['home_pose']
    k = runtime['kinematic_limits']
    robot = ET.parse(urdf_path).getroot()

    joints = {j.find('child').get('link'): j for j in robot.findall('joint')}
    parents = {j.find('parent').get('link') for j in joints.values()}
    link = [c for c in joints if c not in parents][0]
    chain = []
    while link in joints:
        chain.append(joints[link])
        link = joints[link].find('parent').get('link')
    chain.reverse()

    def rot(r, p, y):
        cx, sx, cy, sy, cz, sz = np.cos(r), np.sin(r), np.cos(p), np.sin(p), np.cos(y), np.sin(y)
        return (np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]]) @ np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
                @ np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]]))

    def about(axis, q):
        a = axis / np.linalg.norm(axis)
        m = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
        return np.eye(3) + np.sin(q) * m + (1 - np.cos(q)) * m @ m

    steps = []
    for j in chain:
        o = j.find('origin')
        steps.append((np.array([float(v) for v in o.get('xyz').split()]), rot(*[float(v) for v in o.get('rpy').split()]),
                      None if j.get('type') == 'fixed' else np.array([float(v) for v in j.find('axis').get('xyz').split()])))

    def fk(q_deg):
        rm, p, i = np.eye(3), np.zeros(3), 0
        for xyz, r0, axis in steps:
            p = p + rm @ xyz
            rm = rm @ r0
            if axis is not None:
                rm = rm @ about(axis, math.radians(q_deg[i]))
                i += 1
        return p * 1000, rm

    def within(q):
        return all(a <= v <= b for v, (a, b) in zip(q, limits))

    # HOME as a pose of the flange (tool 0): R = Rz*Ry*Rx.
    p_home, r_home = fk(home)
    ry = math.degrees(-math.asin(max(-1.0, min(1.0, r_home[2, 0]))))
    rx = math.degrees(math.atan2(r_home[2, 1], r_home[2, 2]))
    rz = math.degrees(math.atan2(r_home[1, 0], r_home[0, 0]))
    flange_up_at_home = r_home[2, 2] > 0.999

    # Reach with the flange facing down (RX 0, RY 0): A1 = A4 = 0, A5 keeps the flange level. A2, A3 and A5 turn about
    # parallel axes, so A5 = HOME's A5 + s2*A2 + s3*A3 for one pair of signs; take the pair that keeps the flange level.
    def level(q):
        return fk(q)[1][2, 2] > 0.9999
    s2, s3 = next((a, b) for a in (1, -1) for b in (1, -1) if level([0, 20, 30, 0, home[4] + a * 20 + b * 30, 0]))
    best = {}
    for a2 in range(int(limits[1][0]), int(limits[1][1]) + 1):
        for a3 in range(int(limits[2][0]), int(limits[2][1]) + 1):
            q = [0, a2, a3, 0, home[4] + s2 * a2 + s3 * a3, 0]
            if not within(q):
                continue
            p, _ = fk(q)
            if p[0] >= 0:                       # the arm reaches along -X at A1 = 0
                continue
            zb = int(round(p[2] / 100.0)) * 100
            if abs(p[2] - zb) <= 8:
                best[zb] = max(best.get(zb, 0.0), -p[0])
    reach_rows = '\n'.join(f'| {zb} | {int(best[zb] // 10 * 10)} |' for zb in sorted(best) if 0 < zb <= 1400)

    tools, bases = config['frames']['tools'], config['frames']['bases']
    rows = '\n'.join(f'| A{i + 1} | {num(a)} | {num(b)} |' for i, (a, b) in enumerate(limits))
    v_lin, v_ptp = k['cart_velocity_nominal_mm_s'], k['joint_velocity_nominal_deg_s']
    return f"""# ROBOT.md - the robot

Written by `sheet/build_sheet.py --robot` from the controller configuration of this release
(`HexaMotion/configs`) and the robot's URDF (`{robot.get('name')}`); its numbers are never typed.

## Type

A six-axis articulated arm, axes A1 to A6, standing on the floor. The base coordinate system (base 0,
"{bases[0]['name']}") lies on the robot's mounting surface: Z up, A1 turns about Z, the floor is Z 0. At A1 = 0
the arm reaches along -X.

## Axis ranges

| Axis | Min (°) | Max (°) |
| :--- | ---: | ---: |
{rows}

## HOME

A1 to A6 = {', '.join(num(round(v, 2)) for v in home)}°. With tool 0 the flange is then at X {num(round(p_home[0], 1))},
Y {num(round(p_home[1], 1))}, Z {num(round(p_home[2], 1))}, RX {num(round(rx, 2) + 0.0)}, RY {num(round(ry, 2) + 0.0)}, RZ {num(round(rz, 2))}. GO HOME and the HOME step move there; HOME is a robot
property, not a program point.

## Speeds

| Motion | 100 % means | Acceleration at SPEED 100 % |
| :--- | :--- | :--- |
| LIN, CIRC, SPLINE | {num(v_lin)} mm/s along the path, {num(k['cart_rot_velocity_nominal_deg_s'])}°/s turning | {num(k['cart_accel_nominal_mm_s2'])} mm/s², {num(k['cart_rot_accel_nominal_deg_s2'])}°/s² |
| PTP, HOME | {num(v_ptp)}°/s on the axis with the longest way; the others arrive with it | {num(k['joint_accel_nominal_deg_s2'])}°/s² |

- A step's VEL is a percentage with one decimal, 0.1 to 100. A LIN, CIRC or SPLINE runs down to 0.1 % ({num(v_lin / 1000)} mm/s).
- SPEED on the status bar (5 to 100 %) scales the speed of every step and the acceleration by SPEED squared.
  A step's VEL scales its speed only. Example: a LIN step at 20 % runs at {num(v_lin * 0.2)} mm/s with SPEED 100 %
  and at {num(v_lin * 0.1)} mm/s with SPEED 50 %.

## Reach with the flange facing down

RX 0 and RY 0, with A1 = 0 and A4 = 0. The farthest the flange centre gets from the A1 axis at each flange
height (computed from the URDF, rounded down to 10 mm). A tool pointing straight down with its TCP L mm below
the flange reaches the same distance at TCP height Z - L. A tilted tool, or another wrist configuration,
reaches differently.

| Flange Z (mm) | Farthest from the A1 axis (mm) |
| ---: | ---: |
{reach_rows}

Above flange Z {max(zb for zb in best if zb <= 1400)} the flange cannot face down with A4 = 0: A5 reaches its limit.

## Orientation and the flange

- A pose is X, Y, Z (mm) and RX, RY, RZ (°) of the TCP in the active base. RX, RY and RZ are rotations
  about the fixed axes X, Y and Z of the base, applied in that order (R = Rz·Ry·Rx).
- The flange's Z axis points back into the wrist{' (at HOME it points straight up)' if flange_up_at_home else ''}: a tool sticks out
  along the flange's -Z. With RX 0 and RY 0 the flange faces down and such a tool points straight down; RZ
  then turns it about the vertical. (ISO 9787 has the flange Z axis pointing out of the flange; this robot does not.)
- A tool's TCP offset is given in the flange frame: X, Y, Z (mm) and RX, RY, RZ (°).

## Tools, bases, signals, registers

- {len(tools)} tool slots: tool 0 is the bare flange. {len(bases)} base slots: base 0 is the world. A task's tools and bases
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
"""


# --- CHECKS.md: what the grader checks, task by task ---------------------------------------------------------------

def checks_md(bench):
    """Every task in the standard: each Done criterion as the agent reads it, how grader v1 judges it, in which
    scenario of the cell, and which broken program of the self-test must fail it. The page is written from the
    tasks' task.json and selftest.py, so it says what the bench runs, never more."""
    sys.path.insert(0, bench)
    import selftest                                   # the broken programs; it imports the grader too
    ids = sorted((name for name in os.listdir(os.path.join(bench, 'tasks'))
                  if os.path.isfile(os.path.join(bench, 'tasks', name, 'task.json'))),
                 key=lambda name: ('PMWD'.index(name[0]), name))
    tasks = [json.load(open(os.path.join(bench, 'tasks', name, 'task.json'), encoding='utf-8')) for name in ids]
    head, rows, sections, total = [], [], [], {'criteria': 0, 'scenarios': 0, 'checks': 0, 'broken': 0, 'caught': 0}
    for t in tasks:
        g = t['grade']
        reference = os.path.join(bench, 'grader', 'reference', t['id'] + '.hexaprogram')
        good = json.load(open(reference, encoding='utf-8')) if os.path.isfile(reference) else None
        variants = selftest.variants_v1(t['id'], t, good) if good else []
        broken = [(name, fails) for name, _, fails in variants if fails]
        must_pass = [name for name, _, fails in variants if fails == set()]
        any_fail = [name for name, _, fails in variants if fails is None]
        texts = done_texts(t)
        caught = sum(1 for text in texts if any(text in fails for _, fails in broken))
        checks = sum(len(s['checks']) for s in g['scenarios'])
        rows.append(f'| [{t["id"]}](#{t["id"].lower()}) | {t["family"]} | {t["level"]} | {len(texts)} | '
                    f'{len(g["scenarios"])} | {checks} | {len(broken) + len(any_fail)} | {caught} of {len(texts)} |')
        for key, n in (('criteria', len(texts)), ('scenarios', len(g['scenarios'])), ('checks', checks),
                       ('broken', len(broken) + len(any_fail)), ('caught', caught)):
            total[key] += n
        sections.append(task_checks(t, texts, broken, must_pass, any_fail))
    head.append(f'| **Total** | | | **{total["criteria"]}** | **{total["scenarios"]}** | **{total["checks"]}** | '
                f'**{total["broken"]}** | **{total["caught"]} of {total["criteria"]}** |')
    return CHECKS_INTRO.format(n=len(tasks), **total) + '\n'.join(rows + head) + '\n\n' + CHECKS_TERMS + \
        '\n'.join(sections)


CHECKS_INTRO = """# What the Operator's-Path Benchmark checks

Written by `sheet/build_sheet.py --checks` from every `tasks/<ID>/task.json` (what the grader checks) and
`selftest.py` (the broken programs that prove the checks fail when they should). Do not edit it by hand.

**How a run is judged.** What the agent says counts for nothing. When it stops, grader v1 (`grader/v1.py`) loads the
program the agent saved, reads CHECK, and runs the program in REAL on the UDP twin of the robot once per scenario of
the task. A scenario is the cell as the task sheet describes it (*normal*), or the cell with a fault the sheet warns
of: a carton the cup cannot hold, a door that stays shut, an arc that does not strike. The twin records every run -
the six axes, the outputs and the inputs, on the PC's clock - and the grader computes the tool's TCP from the axes by
the robot's URDF. Every check below judges that recording, not the program text. **A run passes only if every
criterion of its task passes.** A device of the cell that answers within a range (Vacuum OK 0.2 to 0.6 s after
Suction) answers the agent at the quick end and the grader at the slow end, so a fixed wait tuned to what the agent
saw fails.

**How the checks are checked.** For every task the self-test (`selftest.py`) builds the bench's own solution through
the editor, as an agent must, and it passes; then every broken program of the task - the solution with one mistake
put in - must fail exactly the criteria it breaks, no more and no fewer. A correct other way of doing the task must
pass. The last column counts the criteria that at least one broken program fails.

{n} tasks: four applications, four levels each. Levels 1 to 3 write a program from the task sheet; level 4 corrects
a colleague's program from the operators' report. Each task has one instance: every run of it gets the same sheet.

| Task | Application | Level | Criteria | Scenarios | Checks of the run | Broken programs | Criteria a broken program fails |
| :--- | :--- | :---: | ---: | ---: | ---: | ---: | ---: |
"""

CHECKS_TERMS = """
Terms used below: **TCP** - the tool's working point (the cup's face, the wire tip, the nozzle tip). An output **goes
on** or **off**; "each time" means every time it does so in the run. A **stretch** is one time an output is on from
start to end. The **tool body** is the cylinder from the flange to the TCP that the sheet gives for the tool; a held
part is the box the sheet gives for it. Lengths in mm, the robot's base frame; a request is one rise of the output an
input answers.

"""


def task_checks(t, texts, broken, must_pass, any_fail):
    """One task's section of CHECKS.md."""
    g = t['grade']
    names = {s['port']: s['name'] for s in t['signals']}
    sig = lambda port: f'{names.get(port, port)} ({port})'     # noqa: E731
    where = {}                                           # criterion text -> [(scenario, how)]
    for key, how in (('saved', 'the program file is there, the controller\'s log has it saved from the editor, and '
                               'the file has not changed since'),
                     ('check_ok', 'CHECK, run by the grader in the editor, shows no error'),
                     ('start_unchanged', 'the start program in the controller\'s library is byte for byte the '
                                         'original')):
        if key in g['texts']:
            where.setdefault(g['texts'][key], []).append(('the saved file' if key != 'check_ok' else 'the editor',
                                                          how))
    for need in g.get('has_step', []):
        where.setdefault(need['text'], []).append(('the saved file', f'the program has a {need["type"]} step'))
    if g.get('cycle'):
        c = g['cycle']
        how = (f'the cycle of the {c.get("scenario", "normal")} run, from RUN to the end, is at most '
               + (f'{c["max_s"]} s' if 'max_s' in c else
                  f'{c["max_ratio"]:g} x the start program\'s, which the grader runs and times in the same cell'))
        where.setdefault(c['text'], []).append((c.get('scenario', 'normal'), how))
    for s in g['scenarios']:
        for c in s['checks']:
            where.setdefault(c['text'], []).append((s['name'], check_text(c, t, sig)))
    out = [f'## {t["id"]}', '', f'**{t["title"]}.** {t["family"].capitalize()}, level {t["level"]}; '
           f'the agent has {t["time_limit_min"]} minutes. Scenarios:', '']
    for s in g['scenarios']:
        out.append(f'- *{s["name"]}*: {scenario_text(s, sig)}')
    out += ['', '| # | Done means (as TASK.md says it) | How the grader checks it | Scenario | Broken programs '
                'that fail it |', '| ---: | :--- | :--- | :--- | :--- |']
    for n, text in enumerate(texts, 1):
        hows = where.get(text, [])
        scenarios = sorted({scenario for scenario, _ in hows}, key=[s for s, _ in hows].index)
        fails = ', '.join(name for name, must in broken if text in must)
        cell = '<br>'.join(how for _, how in hows) or 'an intro to the items below, checked by them'
        out.append(f'| {n} | {md_cell(text)} | {md_cell(cell)} | {", ".join(scenarios)} | {fails} |')
    if must_pass:
        out += ['', 'Correct other ways that must pass: ' + '; '.join(must_pass) + '.']
    if any_fail:
        out += ['', 'Must fail at least one criterion: ' + '; '.join(any_fail) + '.']
    return '\n'.join(out) + '\n\n'


def md_cell(text):
    return text.replace('|', '\\|').replace('\n', ' ')


def scenario_text(s, sig):
    """What the cell does in a scenario: as the sheet says, or which inputs fail."""
    if not s.get('inputs'):
        return 'the cell as the sheet describes it'
    parts = []
    for port, source in s['inputs'].items():
        if 'constant' in source:
            parts.append(f'{sig(port)} stays {source["constant"]}')
        else:
            when = [f'request {n}' for n in source.get('fail_requests', [])] + \
                ([f'any request from the {ordinal(source["fail_from"])} on'] if 'fail_from' in source else [])
            parts.append(f'{sig(port)} does not answer ' + ' nor '.join(when))
    return '; '.join(parts)


def ordinal(n):
    return f'{n}{"th" if 10 <= n % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")}'


def points_text(spec, t):
    """A check's points as the sheet names them: measurements, pattern places, coordinates; repeats counted."""
    if spec == 'pattern':
        return f'the {len(pattern_places(t))} pattern places'
    items = []
    for item in spec:
        label = (f'place {item["place"]}' if isinstance(item, dict) else item if isinstance(item, str)
                 else '(' + ', '.join(num(v) for v in item[:3]) + ')')
        if items and items[-1][0] == label:
            items[-1][1] += 1
        else:
            items.append([label, 1])
    return ', '.join(label + (f' x{count}' if count > 1 else '') for label, count in items)


def check_text(c, t, sig):
    """How one check of grader v1 judges the run, in words, with its numbers."""
    kind = c['type']
    turn = f'each time {sig(c["port"])} goes {"on" if c.get("edge") == "rising" else "off"}' if c.get('port') else ''
    if c.get('near'):
        turn += f' at {points_text(c["near"], t)}'
    if kind in ('positions', 'switch_at'):
        order = ', in that order' if c['points'] == 'pattern' or len({str(p) for p in c['points']}) > 1 else ''
        return f'{turn}, the TCP is within {num(c.get("tol_mm", 0.5))} mm of {points_text(c["points"], t)}{order}'
    if kind == 'input_at':
        return f'{turn}, {sig(c["input"])} is {c["level"]}'
    if kind == 'still_until':
        return f'{turn}, the TCP stands (within 0.5 mm) until {sig(c["input"])} is {c.get("level", 1)}'
    if kind == 'holds_until':
        return f'{turn}, {sig(c["hold"])} stays {c["hold_level"]} until {sig(c["input"])} is {c.get("level", 1)}'
    if kind == 'moving_at':
        return f'{turn}, the TCP moves at {num(c["min_mm_s"])} mm/s or more'
    if kind == 'dwell':
        return f'{turn}, the TCP then stays at least {num(c["min_s"])} s'
    if kind == 'dwell_before':
        return f'{turn}, the TCP stood at least {num(c["min_s"])} s before'
    if kind == 'vertical':
        return (f'{turn}, the last {num(c["mm"])} mm down to that point and the first {num(c["mm"])} mm up are '
                f'vertical (within {num(c.get("xy_tol_mm", 0.5))} mm), the way down at most {num(c["max_mm_s"])} mm/s')
    if kind == 'min_z':
        span = f'from the first time {sig(c["between"])} goes on to the last time it goes off, ' if c.get('between') else ''
        return (f'{span}the TCP is at Z {num(c["z"])} or higher, except within {num(c.get("radius_mm", 1.0))} mm of '
                f'the vertical lines over {points_text(c["columns"], t)}')
    if kind == 'keep_out':
        body = f'the tool body (radius {num(c["body_radius_mm"])} mm' + \
            (f', its last {num(c["tip_free_mm"])} mm free' if c.get('tip_free_mm') else '') + ')'
        if c.get('held'):
            body += f' and the held part (while {sig(c["held"]["port"])} is on' + \
                (f' and {sig(c["held"]["while"])} is 1' if c['held'].get('while') else '') + ')'
        return f'at every sample of the run {body} {"are" if c.get("held") else "is"} outside every fixed object and ' \
            'inside the fence'
    if kind == 'inside_needs':
        what = 'the TCP, the tool body or the held part' if c.get('body') else 'the TCP'
        return f'whenever {what} is inside {c["box_name"]}, {sig(c["signal"])} is {c["level"]}'
    if kind == 'speed':
        trim = f', the first and last {c["trim"]:.0%} of each stretch left out' if c.get('trim') else ''
        return f'while {sig(c["port"])} is on, the TCP moves at {num(c["min_mm_s"])} to {num(c["max_mm_s"])} mm/s{trim}'
    if kind == 'orientation':
        seen = f', as seen from the centre {points_text([c["about"]["centre"]], t)}' if c.get('about') else ''
        return (f'while {sig(c["port"])} is on, the tool axis is within {num(c["tol_deg"])} deg of '
                f'{points_text([c["direction"]], t)}{seen}')
    if kind == 'path':
        shape = c['shape']
        if shape['kind'] == 'line':
            ends = list(zip(shape['from'], shape['to'])) if isinstance(shape['from'][0], list) else [(shape['from'], shape['to'])]
            what = ' and '.join(f'the line {points_text([a], t)} to {points_text([b], t)}' for a, b in ends)
            cover = f'each stretch covers its line end to end (within {num(c.get("cover_tol_mm", c["tol_mm"]))} mm)'
        elif shape['kind'] == 'circle':
            what = f'the circle round {points_text([shape["centre"]], t)}, radius {num(shape["radius"])} mm'
            cover = f'sweeping {num(shape["angle_deg"])} deg (within {num(c.get("angle_tol_deg", 1.0))} deg): not short, not twice'
        else:
            what = (f'the closed contour of {len(shape["points"])} corners rounded with {num(shape.get("corner_radius", 0))} mm, '
                    f'{num(shape["length_mm"])} mm long')
            cover = f'running it once (within {num(c.get("cover_tol_mm", c["tol_mm"]))} mm): not short, not twice'
        n = c.get('stretches', 1)
        return (f'{sig(c["port"])} is on {({1: "once", 2: "twice"}.get(n, f"{n} times"))}; meanwhile the TCP stays within '
                f'{num(c["tol_mm"])} mm of {what}, {cover}')
    if kind == 'on_for':
        upper = f' and at most {num(c["max_s"])} s' if 'max_s' in c else ''
        return f'each time {sig(c["port"])} is on, it stays on at least {num(c["min_s"])} s{upper}'
    if kind == 'count':
        times = {1: 'once', 2: 'twice'}.get(c['n'], f'{c["n"]} times')
        return f'{sig(c["port"])} goes {"on" if c["edge"] == "rising" else "off"} exactly {times}'
    if kind == 'ends':
        if c.get('stopped'):
            after = f' at most {num(c["within_s"])} s after {sig(c["after"])} last went on' if c.get('after') else ''
            return (f'the program stops of itself (an error stop, BREAK or RETURN){after}; a program still waiting when '
                    f'the run\'s time is up hangs, and fails')
        return 'the program runs to its end READY' + (' with the robot at HOME (within 0.05 deg per axis)'
                                                       if c.get('at_home') else '')
    raise ValueError(f'no words for a check of type {kind}')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('folder', help='a task folder with task.json; with --robot the folder for ROBOT.md; with --checks '
                                   'the bench folder')
    ap.add_argument('--robot', action='store_true', help='write ROBOT.md instead of a task sheet')
    ap.add_argument('--checks', action='store_true', help='write the bench\'s CHECKS.md instead of a task sheet')
    args = ap.parse_args()
    if args.checks:
        target = os.path.join(args.folder, 'CHECKS.md')
        text = checks_md(os.path.abspath(args.folder))   # first the text: a failure must not empty the file
        open(target, 'w', encoding='utf-8', newline='\n').write(text)
        print('written', target)
        return 0
    if args.robot:
        target = os.path.join(args.folder, 'ROBOT.md')
        text = robot_md()
        open(target, 'w', encoding='utf-8', newline='\n').write(text)
        print('written', target)
        return 0
    schema = json.load(open(os.path.join(HERE, 'schema.json'), encoding='utf-8'))
    task = json.load(open(os.path.join(args.folder, 'task.json'), encoding='utf-8'))
    errors = check(task, schema, schema)
    errors += consistency(task) if not errors else []
    if errors:
        print('task.json does not follow the standard:\n  ' + '\n  '.join(errors))
        return 1
    open(os.path.join(args.folder, 'TASK.md'), 'w', encoding='utf-8', newline='\n').write(task_md(task))
    cell_png(task, os.path.join(args.folder, 'cell.png'))
    print('written', os.path.join(args.folder, 'TASK.md'), 'and cell.png')
    return 0


if __name__ == '__main__':
    sys.exit(main())
