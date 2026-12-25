"""The grader of the Operator's-Path Benchmark (GRADER_VERSION): checks a task's saved program and runs it through
HexaStudioCli.

Usage:
    py -3 grade.py <TASK_ID> --cli <HexaStudioCli.exe|.cmd> [--programs <dir>] [--out <verdict.json>]

The verdict never trusts the agent's report: the saved file is read from the controller's programs
folder, and the program is loaded through the FILE tab, checked and run in REAL by the grader itself.
HexaStudio must be running with --agent (run_task.py starts it). REAL runs on the built-in sim
backend or a twin; the controller does not tell them from hardware.
"""
import argparse
import filecmp
import json
import math
import os
import re
import shutil
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tasks import TASKS  # noqa: E402  (the rules sit next to this file)

# v0.1 (2026-11-30): pulses (HexaStudio finding F-066), the STATS page and named status-bar refusals
# (F-067). The verdict carries it, so a re-grade is told from the first grading.
GRADER_VERSION = '0.1'
HERE = os.path.dirname(os.path.abspath(__file__))
TASKS_DIR = os.path.join(os.path.dirname(HERE), 'tasks')
MOTION_TYPES = ('MoveJ', 'MoveL', 'MoveC', 'MoveS', 'Home')
JUMP_TYPES = ('ConditionalJump', 'JumpToLabel')
CLI_TIMEOUT_S = 30.0
POLL_PERIOD_S = 0.3
# Two times are the same when they differ by less than this (a WAIT or a pulse length against a rule).
TIME_EPSILON_S = 1e-9
# The reference runs in the same session under this name, then its file is removed again.
REFERENCE_PREFIX = '_REFERENCE_'


class Cli:
    """HexaStudioCli: one command per call, one JSON line back (manual chapter 15)."""

    def __init__(self, cli_path, transcript):
        self.cli_path = cli_path
        self.transcript = transcript

    def call(self, *args, timeout=CLI_TIMEOUT_S):
        command = [self.cli_path, *args]
        if self.cli_path.lower().endswith('.cmd'):
            command = ['cmd', '/c', *command]
        try:
            result = subprocess.run(command, capture_output=True, text=True, encoding='utf-8',
                                    timeout=timeout + 10)
            line = result.stdout.strip()
            response = json.loads(line)
        except subprocess.TimeoutExpired:
            line, response = '', {'ok': False, 'error': {'code': 'CliTimeout', 'message': 'no answer'}}
        except json.JSONDecodeError:
            response = {'ok': False, 'error': {'code': 'NoJson', 'message': line or result.stderr.strip()}}
        self.transcript.append({'args': list(args), 'answer': response})
        return response

    def value(self, *args, timeout=CLI_TIMEOUT_S):
        response = self.call(*args, timeout=timeout)
        return response.get('value') if response.get('ok') else None

    def poll(self, target, done, timeout_s):
        """Re-reads a target until done(text) or the time is up; returns the last text."""
        deadline = time.time() + timeout_s
        text = self.value('read', target) or ''
        while not done(text) and time.time() < deadline:
            time.sleep(POLL_PERIOD_S)
            text = self.value('read', target) or ''
        return text


def criterion(name, passed, detail):
    return {'name': name, 'passed': bool(passed), 'detail': detail}


# ---- static checks: the saved file ------------------------------------------------------------

def load_program(path):
    """The steps of a saved program file (envelope formatVersion + program), or None and why."""
    try:
        with open(path, encoding='utf-8') as f:
            envelope = json.load(f)
        return envelope['program']['steps'], ''
    except (OSError, ValueError, KeyError, TypeError) as error:
        return None, f'{type(error).__name__}: {error}'


def _position(pose):
    return (pose.get('x', 0.0), pose.get('y', 0.0), pose.get('z', 0.0))


def target_matches(step, point, rules):
    target = step.get('cart_target')
    if not isinstance(target, dict):
        return False
    rotation = max(abs(a - b) for a, b in zip(
        (target.get('rx', 0.0), target.get('ry', 0.0), target.get('rz', 0.0)), point.rxyz_deg))
    if math.dist(_position(target), point.xyz_mm) > rules.position_tolerance_mm:
        return False
    if rotation > rules.orientation_tolerance_deg:
        return False
    if point.via_xyz_mm:
        via = step.get('cart_via')
        if not isinstance(via, dict) or math.dist(_position(via), point.via_xyz_mm) > rules.position_tolerance_mm:
            return False
    return True


def signal_name(signal):
    if signal.kind == 'PulseDO':
        what = f'DO {signal.port} pulse {int(signal.state)} for {signal.min_dwell_s:g} s'
    else:
        what = f'{"DO" if signal.kind == "SetDO" else "WAIT DI"} {signal.port} = {int(signal.state)}'
    return f'{what} after {signal.after_point}' if signal.after_point else f'{what} at the start'


def pulse_length(step):
    """A SET DO's pulse length in seconds (REQ-PF-21): the output goes back after it; 0 = steady."""
    return float(step.get('pulse_s') or 0.0)


def signal_matches(step, signal):
    if signal.kind == 'WaitDI':
        condition = step.get('condition') or {}
        return (step.get('type') == 'WaitDI' and condition.get('source', 'DI') == 'DI' and
                condition.get('io_port') == signal.port and bool(condition.get('trigger_on_state')) == signal.state)
    if step.get('type') != 'SetDO' or step.get('io_port') != signal.port:
        return False
    if bool(step.get('io_state')) != signal.state:
        return False
    # A SET DO PULSE leaves its level by itself, so it is never a steady SET DO; a pulse rule takes
    # both forms - pulse_check judges the length and, for a steady SET DO, the way back.
    return signal.kind == 'PulseDO' or pulse_length(step) == 0.0


def pulse_in_place_of_steady(program, first, end, signal, line):
    """A steady SET DO rule that only a SET DO PULSE would meet: the verdict says why it does not."""
    for position in range(first, end):
        step = program[position]
        if (step.get('type') == 'SetDO' and step.get('io_port') == signal.port and
                bool(step.get('io_state')) == signal.state and pulse_length(step) > 0.0):
            return (f'; line {line[id(step)]} is a SET DO PULSE {pulse_length(step):g} s - '
                    f'its output goes back by itself, it is not a steady SET DO')
    return ''


def wait_after(program, position):
    """The WAIT seconds right after a step, up to the next motion or SET DO."""
    dwell = 0.0
    for step in program[position + 1:]:
        if step.get('type') in MOTION_TYPES or step.get('type') == 'SetDO':
            break
        if step.get('type') == 'WaitTime':
            dwell += float(step.get('wait_duration_s', 0.0))
    return dwell


def pulse_check(program, found, end, signal, line):
    """A pulse rule against the SET DO found for it: one SET DO PULSE of at least the asked length, or
    a steady SET DO, a WAIT of at least that length and a steady SET DO back before `end` - the
    output does the same. Returns (passed, detail, the position where the pulse ends)."""
    step = program[found]
    where = f'line {line[id(step)]}'
    length = pulse_length(step)
    if length > 0.0:
        return (length + TIME_EPSILON_S >= signal.min_dwell_s,
                f'{where}: SET DO PULSE {length:g} s (at least {signal.min_dwell_s:g} s)', found)
    dwell = wait_after(program, found)
    detail = f'{where}, then WAIT {dwell:g} s (at least {signal.min_dwell_s:g} s)'
    back_state = not signal.state
    back = next((position for position in range(found + 1, end)
                 if program[position].get('type') == 'SetDO' and program[position].get('io_port') == signal.port
                 and bool(program[position].get('io_state')) == back_state
                 and pulse_length(program[position]) == 0.0), None)
    if back is None:
        return False, f'{detail}, never set back to {int(back_state)} in this order', found
    return (dwell + TIME_EPSILON_S >= signal.min_dwell_s,
            f'{detail}, back to {int(back_state)} at line {line[id(program[back])]}', back)


def static_checks(rules, steps):
    criteria = []
    program = [step for step in steps if step.get('type') != 'Comment']
    line = {id(step): index + 1 for index, step in enumerate(steps)}   # the editor's line number

    if rules.home_first_and_last:
        first = program[0].get('type') if program else None
        last = program[-1].get('type') if program else None
        criteria.append(criterion('HOME first and last', first == 'Home' and last == 'Home',
                                  f'first step {first}, last step {last}'))

    # The required points in order: each is the first later motion step whose target matches.
    reached = {}
    cursor = 0
    for point in rules.points:
        found = next((position for position in range(cursor, len(program))
                      if program[position].get('type') in MOTION_TYPES and
                      target_matches(program[position], point, rules)), None)
        if found is None:
            break
        reached[point.name] = found
        cursor = found + 1
    missing = [point.name for point in rules.points if point.name not in reached]
    criteria.append(criterion('points in order', not missing,
                              'all reached' if not missing else f'not reached in order: {", ".join(missing)}'))

    for point in rules.points:
        limited = point.step_type or point.max_speed_percent < 100.0 or point.min_speed_percent > 0.0
        if point.name not in reached or not limited:
            continue
        step = program[reached[point.name]]
        speed = float(step.get('speed_ratio', 100.0))
        window = (f'{point.min_speed_percent:g}-{point.max_speed_percent:g} %' if point.min_speed_percent > 0.0
                  else f'<= {point.max_speed_percent:g} %')
        criteria.append(criterion(
            f'{point.name}: {point.step_type or "motion"} at {window}',
            (not point.step_type or step.get('type') == point.step_type) and
            point.min_speed_percent <= speed <= point.max_speed_percent,
            f'line {line[id(step)]}: {step.get("type")} at {speed:g} %'))

    previous = -1   # the signals appear in the listed order
    for signal in rules.signals:
        name = signal_name(signal)
        start = reached.get(signal.after_point) if signal.after_point else -1
        end = reached.get(signal.before_point) if signal.before_point else len(program)
        if start is None or end is None:
            criteria.append(criterion(name, False, 'its points are not reached'))
            continue
        first = max(start, previous) + 1
        found = next((position for position in range(first, end)
                      if signal_matches(program[position], signal)), None)
        if found is None:
            where = f'before "{signal.before_point}"' if signal.before_point else 'before the end'
            detail = f'not in the program in this order, {where}'
            if signal.kind == 'SetDO':
                detail += pulse_in_place_of_steady(program, first, end, signal, line)
            criteria.append(criterion(name, False, detail))
            continue
        previous = found
        detail = f'line {line[id(program[found])]}'
        passed = True
        if signal.kind == 'PulseDO':
            passed, detail, previous = pulse_check(program, found, end, signal, line)
        elif signal.kind == 'SetDO' and signal.min_dwell_s > 0.0:
            dwell = wait_after(program, found)
            passed = dwell + TIME_EPSILON_S >= signal.min_dwell_s
            detail += f', then WAIT {dwell:g} s (at least {signal.min_dwell_s:g} s)'
        criteria.append(criterion(name, passed, detail))

    if rules.counter is not None:
        criteria.append(counter_structure(rules, program, reached))
    return criteria


def counter_structure(rules, program, reached):
    """The repeated part is counted in the register: set before it, increased in it, a jump back."""
    counter = rules.counter
    name = f'R{counter.register} counts the repeated part'
    first = reached.get(rules.points[0].name)
    last = reached.get(rules.points[-1].name)
    if first is None or last is None:
        return criterion(name, False, 'the points are not reached')
    labels = {step.get('id'): position for position, step in enumerate(program) if step.get('type') == 'Label'}
    loop_label = next((labels.get(step.get('jump_target_id')) for position, step in enumerate(program)
                       if position > last and step.get('type') in JUMP_TYPES and
                       labels.get(step.get('jump_target_id'), len(program)) < first), None)
    if loop_label is None:
        return criterion(name, False, 'no jump after the last point back to a LABEL before the first one')
    set_before = any(step.get('type') == 'SetVar' and step.get('reg_index') == counter.register and
                     step.get('reg_value') == counter.start for step in program[:loop_label])
    increased = any(step.get('type') == 'IncVar' and step.get('reg_index') == counter.register
                    for step in program[loop_label + 1:])
    missing = [what for what, present in ((f'SET R{counter.register} = {counter.start} before the LABEL', set_before),
                                          (f'INC R{counter.register} in the repeated part', increased)) if not present]
    return criterion(name, not missing, 'loop found' if not missing else 'missing: ' + ', '.join(missing))


# ---- dynamic checks: the program loaded, checked and run by the grader ---------------------------

def close_dialogs(cli):
    """Whatever the agent left open is cancelled: the keyboard, a confirmation, a chooser, any message
    box, and the status bar's STATS page - while it is open, the SIM/REAL switch and SPEED are off
    screen and the link answers TargetHidden for them (F-067)."""
    for _ in range(5):
        if cli.call('read', 'keyboard.prompt').get('ok'):
            cli.call('press', 'keyboard.cancel')
        elif cli.call('read', 'confirm.text').get('ok'):
            cli.call('press', 'confirm.cancel')
        elif cli.call('read', 'chooser.title').get('ok'):
            cli.call('press', 'chooser.cancel')
        elif cli.call('read', 'dialog').get('ok'):
            cli.call('press', 'dialog.close')
        elif cli.call('read', 'main.stats.close').get('ok'):
            cli.call('press', 'main.stats.close')
        else:
            return


def refusal(response, target):
    """Why the link refused a target, as the verdict names it: the target, the error code, its message."""
    error = response.get('error') or {}
    return f'{target} - {error.get("code")}: {error.get("message")}'


def control_text(cli, target):
    """(what the control shows, '') when it is on screen, ('', why not) when the link refuses it."""
    response = cli.call('read', target)
    if response.get('ok'):
        return response.get('value') or '', ''
    return '', refusal(response, target)


def clear_error(cli):
    if (cli.value('read', 'main.status.robot') or '') == 'ERROR':
        cli.call('press', 'main.status.robot')
        cli.call('press', 'diagnostics.reset_error')
        cli.call('press', 'diagnostics.close')
        cli.poll('main.status.robot', lambda text: text == 'READY', 15.0)


def set_mode(cli, mode):
    """SIM/REAL through the status bar's switch; returns (switched, why not)."""
    current, why = control_text(cli, 'main.status.mode')
    if why:
        return False, why
    if current == mode:
        return True, ''
    pressed = cli.call('press', 'main.status.mode')
    if not pressed.get('ok'):
        return False, refusal(pressed, 'main.status.mode')
    if mode == 'REAL' and cli.call('read', 'confirm.text').get('ok'):
        cli.call('press', 'confirm.ok')
    shown = cli.poll('main.status.mode', lambda text: text == mode, 10.0)
    if shown != mode:
        return False, f'main.status.mode reads "{shown}" 10 s after the press'
    return True, ""


def load_through_file_tab(cli, file_name):
    # The FILE tab asks the controller for the list each time it is opened: leave it first, so a file
    # written a moment ago (the reference) is listed.
    cli.call('press', 'main.editor.run')
    cli.call('press', 'main.editor.file')
    cli.poll('main.editor.file.folder', bool, 10.0)
    deadline = time.time() + 10.0
    while not cli.call('set', 'main.editor.file.list', file_name).get('ok'):
        if time.time() > deadline:
            return False
        time.sleep(POLL_PERIOD_S)
    cli.call('press', 'main.editor.file.load')
    if cli.call('read', 'dialog').get('ok'):          # LOAD over unsaved edits asks first
        cli.call('press', 'dialog.ok')
    cli.call('press', 'main.editor.run')               # the program title is on the RUN page
    return cli.poll('main.editor.program', lambda text: text.startswith(file_name), 15.0).startswith(file_name)


def go_home(cli, timeout_s=60.0):
    """GO HOME (jog panel, after its confirmation), so that a measured cycle starts at HOME; True once the
    robot is READY. The built-in simulator starts at HOME, but the UDP twin starts at its zeros (the straight
    wrist) and an agent may leave the robot anywhere: the program's first HOME step then adds that move to
    the cycle. On the twin T05's reference measured 95 % of CELL_V1 for that reason, CELL_V1 being run
    second, from HOME (2026-12-09; skeptic review 2026-12-08, finding 21)."""
    if not cli.call('press', 'main.jog.home').get('ok'):
        return False
    if cli.call('read', 'confirm.text').get('ok'):
        cli.call('press', 'confirm.ok')
    status = cli.value('wait', 'main.status.robot', '--equals', 'MOVING', '--timeout', '5', timeout=10.0)
    if status == 'MOVING':
        cli.value('wait', 'main.status.robot', '--equals', 'READY', '--timeout', str(int(timeout_s)),
                  timeout=timeout_s + 5.0)
    return (cli.value('read', 'main.status.robot') or '') == 'READY'


def run_once(cli, timeout_s):
    """RUN to the end in REAL from HOME; returns (ended READY, cycle seconds or None, the fault text)."""
    if not go_home(cli):
        print(f'GO HOME before the run failed (status {cli.value("read", "main.status.robot")}): the cycle may '
              f'include the move to HOME')
    cli.call('press', 'main.editor.run')
    deadline = time.time() + 15.0
    while not cli.call('press', 'main.editor.run.run').get('ok') and time.time() < deadline:
        time.sleep(POLL_PERIOD_S)
    status = cli.value('wait', 'main.status.robot', '--equals', 'MOVING', '--timeout', '10', timeout=15.0)
    if status == 'MOVING':
        status = cli.value('wait', 'main.status.robot', '--equals', 'READY', '--timeout', str(int(timeout_s)),
                           timeout=timeout_s + 5.0)
    if status != 'READY':
        fault = ''
        if (cli.value('read', 'main.status.robot') or '') == 'ERROR':
            cli.call('press', 'main.status.robot')
            fault = cli.value('read', 'diagnostics.message') or ''
            cli.call('press', 'diagnostics.close')
        return False, None, fault or f'status {cli.value("read", "main.status.robot")}'
    cli.call('press', 'main.status.stats')
    cycle_text = cli.poll('main.stats.cycle', lambda text: text.endswith(' s'), 10.0)
    cli.call('press', 'main.stats.close')
    try:
        return True, float(cycle_text.split()[0]), ''
    except (ValueError, IndexError):
        return True, None, f'no cycle time ("{cycle_text}")'


def register_value(cli, register):
    """A register after the run: the editor's annotation strip shows the non-zero ones (R1=3 · ...)."""
    text = cli.value('read', 'main.editor.registers') or ''
    match = re.search(rf'\bR{register}=(-?\d+)', text)
    return (int(match.group(1)) if match else 0), text


def measured_cycle(rules, cli, file_name):
    """Load a program from the library and run it in REAL; its cycle, or None."""
    if not load_through_file_tab(cli, file_name):
        return None
    switched, _ = set_mode(cli, 'REAL')
    if not switched:
        return None
    ready, cycle, _ = run_once(cli, rules.run_timeout_s)
    set_mode(cli, 'SIM')
    return cycle if ready else None


def dynamic_checks(rules, cli, file_name):
    criteria = []
    metrics = {}
    close_dialogs(cli)
    clear_error(cli)
    loaded = load_through_file_tab(cli, file_name)
    criteria.append(criterion('loads through the FILE tab', loaded, file_name))
    if not loaded:
        return criteria, metrics
    check = cli.poll('main.editor.check', lambda text: bool(text) and 'checking' not in text.lower(), 30.0)
    criteria.append(criterion('CHECK reads OK', check.startswith('CHECK  OK'), check))
    speed, why = control_text(cli, 'main.status.speed')
    metrics['speed'] = speed or why
    switched, why = set_mode(cli, 'REAL')
    if not switched:
        criteria.append(criterion('runs in REAL and ends READY', False, f'could not switch to REAL: {why}'))
        return criteria, metrics
    ready, cycle, fault = run_once(cli, rules.run_timeout_s)
    criteria.append(criterion('runs in REAL and ends READY', ready, fault or f'cycle {cycle} s'))
    metrics['cycle_s'] = cycle
    if rules.counter is not None:
        value, text = register_value(cli, rules.counter.register)
        criteria.append(criterion(f'R{rules.counter.register} reads {rules.counter.value_after_run} after the run',
                                  ready and value == rules.counter.value_after_run,
                                  f'R{rules.counter.register} = {value} ("{text}")'))
    set_mode(cli, 'SIM')
    return criteria, metrics


def start_checks(rules, cli, programs_dir, task_id, cycle):
    """An editing task: the start program is unchanged, and the new cycle is short enough against it."""
    criteria = []
    original = os.path.join(TASKS_DIR, task_id, 'start', rules.start_file)
    in_library = os.path.join(programs_dir, rules.start_file)
    unchanged = os.path.isfile(in_library) and filecmp.cmp(original, in_library, shallow=False)
    criteria.append(criterion(f'{rules.start_file} unchanged', unchanged,
                              'identical to the start program' if unchanged else 'changed or missing'))
    metrics = {}
    if rules.max_cycle_ratio_to_start > 0.0:
        name = f'cycle at most {rules.max_cycle_ratio_to_start:.0%} of {rules.start_file}'
        start_cycle = measured_cycle(rules, cli, rules.start_file) if (unchanged and cycle) else None
        metrics['start_cycle_s'] = start_cycle
        if cycle and start_cycle:
            ratio = round(cycle / start_cycle, 3)
            metrics['cycle_ratio_to_start'] = ratio
            criteria.append(criterion(name, ratio <= rules.max_cycle_ratio_to_start,
                                      f'{cycle} s against {start_cycle} s = {ratio:.0%}'))
        else:
            criteria.append(criterion(name, False, 'no cycle to compare (the run failed or the start program changed)'))
    return criteria, metrics


def reference_cycle(rules, cli, programs_dir):
    """The reference program runs in the same session and at the same SPEED; its file is removed again."""
    name = REFERENCE_PREFIX + rules.reference_file
    target = os.path.join(programs_dir, name)
    shutil.copyfile(os.path.join(HERE, 'reference', rules.reference_file), target)
    try:
        return measured_cycle(rules, cli, name)
    finally:
        os.remove(target)


def grade(task_id, cli, programs_dir=None, file_name=None, with_reference=True):
    rules = TASKS[task_id]
    file_name = file_name or rules.program_file
    started = time.time()
    if programs_dir is None:
        cli.call('press', 'main.editor.file')
        programs_dir = cli.poll('main.editor.file.folder', bool, 10.0)
    path = os.path.join(programs_dir, file_name)
    steps, why = load_program(path) if os.path.isfile(path) else (None, 'no such file')
    criteria = [criterion('saved as ' + file_name, steps is not None, why or path)]
    metrics = {}
    if steps is not None:
        criteria += static_checks(rules, steps)
        metrics['steps'] = sum(1 for step in steps if step.get('type') != 'Comment')
        dynamic, metrics_run = dynamic_checks(rules, cli, file_name)
        criteria += dynamic
        metrics.update(metrics_run)
        if rules.start_file:
            start, metrics_start = start_checks(rules, cli, programs_dir, task_id, metrics.get('cycle_s'))
            criteria += start
            metrics.update(metrics_start)
        reference = os.path.join(HERE, 'reference', rules.reference_file)
        if with_reference and metrics.get('cycle_s') and os.path.isfile(reference):
            metrics['reference_cycle_s'] = reference_cycle(rules, cli, programs_dir)
            if metrics['reference_cycle_s']:
                metrics['cycle_ratio'] = round(metrics['cycle_s'] / metrics['reference_cycle_s'], 3)
    return {
        'task': task_id,
        'grader': GRADER_VERSION,
        'program_file': file_name,
        'passed': all(item['passed'] for item in criteria),
        'criteria': criteria,
        'metrics': metrics,
        'grading_s': round(time.time() - started, 1),
    }


def print_verdict(verdict):
    print(f'{verdict["task"]}: {"PASSED" if verdict["passed"] else "FAILED"} (grader v{verdict["grader"]})')
    for item in verdict['criteria']:
        print(f'  [{"OK" if item["passed"] else "FAIL"}] {item["name"]} - {item["detail"]}')
    print(f'  metrics: {json.dumps(verdict["metrics"])}')


def main():
    parser = argparse.ArgumentParser(description=f"Operator's-Path Benchmark grader v{GRADER_VERSION}")
    parser.add_argument('task', choices=sorted(TASKS))
    parser.add_argument('--cli', required=True, help='HexaStudioCli.exe or the workspace HexaStudioCli.cmd')
    parser.add_argument('--programs', help='the controller programs folder (default: read from the FILE tab)')
    parser.add_argument('--out', help='write the verdict JSON here')
    args = parser.parse_args()
    transcript = []
    verdict = grade(args.task, Cli(args.cli, transcript), args.programs)
    print_verdict(verdict)
    if args.out:
        with open(args.out, 'w', encoding='utf-8') as f:
            json.dump({**verdict, 'cli_transcript': transcript}, f, indent=2)
    return 0 if verdict['passed'] else 1


if __name__ == '__main__':
    sys.exit(main())
