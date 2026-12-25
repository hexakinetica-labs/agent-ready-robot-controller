"""A task in the standard (STANDARD.md) as data: its task.json, the simulator's table of the cell's inputs from it
(HexaStudio requirement REQ-TWIN-11) and the places of its pattern. One source for the runner, the grader and
the sheet generator.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
BENCH = os.path.dirname(HERE)
TASKS_DIR = os.path.join(BENCH, 'tasks')
sys.path.insert(0, os.path.join(BENCH, 'sheet'))
from build_sheet import pattern_places  # noqa: E402,F401  (the sheet numbers the places, the grader checks them)


def task_sheet(task_id):
    """The task's task.json; None for the seven earlier tasks, which have none."""
    path = os.path.join(TASKS_DIR, task_id, 'task.json')
    if not os.path.isfile(path):
        return None
    with open(path, encoding='utf-8') as f:
        return json.load(f)


def port_number(port):
    """'DO 3' -> 3."""
    return int(port.split()[1])


def simulator_source(source, slow=False):
    """A sheet's input source as the simulator takes it: outputs as numbers; a device that answers within a range
    (delay_s to delay_max_s) at the quick end, or with `slow` at the slow end."""
    out = dict(source)
    for key in ('follows', 'latch'):
        if key in out:
            out[key] = port_number(out[key])
    if 'until' in out:
        out['until'] = [port_number(port) for port in out['until']]
    for key in ('delay', 'off_delay'):
        slowest = out.pop(f'{key}_max_s', None)
        if slow and slowest is not None:
            out[f'{key}_s'] = slowest
    return out


def cell_signals(sheet, changes=None, slow=False):
    """{"inputs": {"<n>": <source>}} from the inputs the sheet says the cell or the operator drive, with a
    scenario's changes ({"DI 1": <source>}) on top. The agent's cell answers at the quick end of each range, the
    grader's (slow=True) at the slow end: a fixed wait tuned to what the agent saw fails, a WAIT DI does not."""
    inputs = {}
    for signal in sheet['signals']:
        if signal['port'].startswith('DI') and 'source' in signal:
            inputs[str(port_number(signal['port']))] = simulator_source(signal['source'], slow)
    for port, source in (changes or {}).items():
        inputs[str(port_number(port))] = simulator_source(source, slow)
    return {'inputs': inputs}
