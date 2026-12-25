"""The bench checks itself on a live HexaStudio (no agent), task by task:

1. the bench's own solution builds the program through the editor (grader/solutions.py) - the task is
   solvable through the CLI - and the grader passes it, graded with the status bar's STATS page left
   open (the grader must close it);
2. each variant of the reference program fails exactly the criteria it breaks - none for a correct
   other form, such as T03's start pulse as one SET DO PULSE step.

Usage:
    py -3 selftest.py [<TASK_ID> ...] [--udp] [--update-references] [--variants-only]

--udp runs REAL on the UDP HAL simulator HexaHAL_Client instead of the built-in sim backend.
--update-references writes the solution's saved program as grader/reference/<ID>.hexaprogram.
--variants-only (a task in the standard) grades only the broken variants of the reference, without the solution.
HexaStudio Desktop is found by product.py: HEXA_STUDIO_HOME, or the installer's folders.
"""
import copy
import datetime
import json
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, 'grader'))
import grade  # noqa: E402
import run_task  # noqa: E402
import sheet_data  # noqa: E402
import v1  # noqa: E402
from editor import Editor  # noqa: E402
from solutions import SOLUTIONS  # noqa: E402
from tasks import TASKS  # noqa: E402


def reference_path(rules):
    return os.path.join(HERE, 'grader', 'reference', rules.reference_file)


def edited(program, predicate, change):
    """A copy of the program with `change` applied to the first step that `predicate` picks."""
    broken = copy.deepcopy(program)
    for index, step in enumerate(broken['program']['steps']):
        if predicate(step):
            if change is None:
                del broken['program']['steps'][index]
            else:
                change(step)
            return broken
    raise ValueError('no such step in the reference')


def edited_all(program, predicate, change):
    """A copy of the program with `change` applied to every step that `predicate` picks (None deletes them)."""
    broken = copy.deepcopy(program)
    steps = broken['program']['steps']
    picked = [index for index, step in enumerate(steps) if predicate(step)]
    if not picked:
        raise ValueError('no such step in the reference')
    for index in reversed(picked):
        if change is None:
            del steps[index]
        else:
            change(steps[index])
    return broken


def set_value(key, value):
    def change(step):
        step[key] = value
    return change


def at(xyz):
    """Picks the first motion step whose target is at xyz (mm)."""
    def predicate(step):
        target = step.get('cart_target') or {}
        return all(abs(target.get(axis, 1e9) - value) < 0.5 for axis, value in zip('xyz', xyz))
    return predicate


def shift(axis, mm, key='cart_target'):
    def change(step):
        step[key][axis] += mm
    return change


def machine_start_as_pulse(program, length):
    """T03's start pulse as one SET DO PULSE step (REQ-PF-21), the form the first real agent chose:
    the reference's SET DO 3 = 1, WAIT 0.5 s, SET DO 3 = 0 become SET DO 3 = 1 PULSE <length>."""
    pulsed = copy.deepcopy(program)
    steps = pulsed['program']['steps']
    start = next(index for index, step in enumerate(steps)
                 if step.get('type') == 'SetDO' and step.get('io_port') == 3 and step.get('io_state'))
    kinds = [step.get('type') for step in steps[start:start + 3]]
    if kinds != ['SetDO', 'WaitTime', 'SetDO']:
        raise ValueError(f'the reference start pulse is not SET DO, WAIT, SET DO: {kinds}')
    steps[start]['pulse_s'] = length
    del steps[start + 1:start + 3]
    return pulsed


def variants(task_id, good):
    """(name, program or None = no file, the criteria that must fail)."""
    if task_id == 'T01_PICK_PLACE':
        return [
            ('not saved', None, {'saved as PICK_PLACE.hexaprogram'}),
            ('gripper never closes',
             edited(good, lambda step: step.get('type') == 'SetDO' and step.get('io_state') is True, None),
             {'DO 1 = 1 after A'}),
            ('A is 5 mm off', edited(good, at((-800.0, -250.0, 450.0)), shift('x', 5.0)),
             {'points in order', 'DO 1 = 1 after A', 'DO 1 = 0 after B'}),
        ]
    if task_id == 'T02_BATCH_LOOP':
        def two_parts(step):
            step['condition']['operand'] = 2
        return [('only two parts', edited(good, lambda step: step.get('type') == 'ConditionalJump', two_parts),
                 {'R1 reads 3 after the run'})]
    if task_id == 'T03_MACHINE_LOAD':
        def gripper_pulse(step):
            step['pulse_s'] = 0.3
        pulse = 'DO 3 pulse 1 for 0.5 s after Door (up)'
        return [
            ('moves in without waiting for the door',
             edited(good, lambda step: step.get('type') == 'WaitDI', None),
             {'WAIT DI 2 = 1 at the start'}),
            ('machine start as one SET DO PULSE 0.5 s', machine_start_as_pulse(good, 0.5), set()),
            ('machine start pulse 0.2 s', machine_start_as_pulse(good, 0.2), {pulse}),
            ('gripper opened by a 0.3 s pulse',
             edited(good, lambda step: step.get('type') == 'SetDO' and step.get('io_port') == 1, gripper_pulse),
             {'DO 1 = 0 after Fixture'}),
        ]
    if task_id == 'T04_CIRCLE':
        return [('second via 5 mm off',
                 edited(good, lambda step: step.get('type') == 'MoveC' and
                        abs((step.get('cart_via') or {}).get('x', 0.0) + 750.0) < 0.5, shift('x', 5.0, 'cart_via')),
                 {'points in order'})]
    if task_id == 'T05_EDIT_CELL':
        def fast(step):
            step['speed_ratio'] = 60.0
        return [('down to B at 60 %', edited(good, at((-500.0, 350.0, 450.0)), fast), {'B: MoveL at <= 30 %'})]
    if task_id == 'T06_PICK_REACH':
        def not_turned(step):
            step['cart_target']['rz'] = 90.0
        return [('B not turned', edited(good, at((-860.0, 500.0, 450.0)), not_turned),
                 {'points in order', 'DO 1 = 0 after B'})]
    if task_id == 'T07_PALLET_CORNERS':
        def too_fast(step):
            step['speed_ratio'] = 50.0
        return [
            ('corner 3 is 5 mm off', edited(good, at((-550.0, 300.0, 420.0)), shift('y', 5.0)),
             {'points in order'}),
            ('down to corner 2 at 50 %', edited(good, at((-800.0, 300.0, 420.0)), too_fast),
             {'corner 2: MoveL at <= 20 %'}),
        ]
    return []


def report(failures, label, verdict, must_fail):
    """must_fail: the exact set of criteria that must fail; None: at least one must (a correcting task's start
    program, saved unchanged under the new name, must not pass)."""
    failed = {item['name'] for item in verdict['criteria'] if not item['passed']}
    ok = bool(failed) if must_fail is None else failed == must_fail
    expected = 'something' if must_fail is None else (sorted(must_fail) or 'nothing')
    print(f'[{"OK" if ok else "FAIL"}] {label}: failed {sorted(failed) or "nothing"} '
          f'(expected {expected}); metrics {json.dumps(verdict["metrics"])}')
    if not ok:
        failures.append(label)
        for item in verdict['criteria']:
            print(f'      [{"OK" if item["passed"] else "FAIL"}] {item["name"]} - {item["detail"]}')


def done_text(sheet, start):
    """The Done criterion (or sub-item) of the sheet that starts with `start`."""
    from build_sheet import done_texts
    return next(text for text in done_texts(sheet) if text.startswith(start))


def variants_v1(task_id, sheet, good):
    """(name, program or None = no file, the Done texts that must fail) for a task in the standard."""
    t = lambda start: done_text(sheet, start)  # noqa: E731
    if task_id == 'P1_CARTON_TO_PALLET':
        pick, above_pick, above_place = (-800, -210, 600), (-800, -210, 750), (-660, 130, 750)   # flange poses
        place = (-660, 130, 570)
        return [
            ('not saved', None, {t('The program is saved')}),
            ('no wait for Vacuum OK',
             edited_all(good, lambda s: s.get('type') == 'WaitDI' and s['condition'].get('io_port') == 1, None),
             {t('at the pick Suction goes on'), t('If Vacuum OK does not come')}),
            ('place 3 mm off',
             edited_all(edited_all(good, at(above_place), shift('x', 3)), at(place), shift('x', 3)),
             {t('the cup takes the carton'), t('from the pick to the place')}),
            ('descent to the pick at 50 %', edited(good, at(pick), set_value('speed_ratio', 50.0)),
             {t('the descents to the pick')}),
            ('travel at Z 520',
             edited_all(edited_all(good, at(above_pick), set_value_xyz('z', 670)), at(above_place), set_value_xyz('z', 670)),
             {t('from the pick to the place'), t('the descents to the pick')}),
            ('no wait after Suction off', edited(good, lambda s: s.get('type') == 'WaitTime', None),
             {t('at the place Suction goes off')}),
            ('no timeout on Vacuum OK: hangs', edited(good, wait_di(1), set_value('wait_duration_s', 0.0)),
             {t('If Vacuum OK does not come')}),
            ('Suction off and RETURN on the timeout', stop_on_flag(good, 1, 3, 1), set()),
        ]
    if task_id == 'P2_PALLET_3X2X2':
        place1 = (-780, 70, 570)                                                                  # flange pose

        def layer_pitch(mm):
            def change(step):
                step['point_offset'][2]['distance_mm'] = mm
            return change
        return [
            ('second layer 10 mm low', edited(good, at(place1), layer_pitch(90.0)),
             {t('the cup takes every carton')}),
            ('descent to the places at 40 %', edited(good, at(place1), set_value('speed_ratio', 40.0)),
             {t('every descent to the pick')}),
            ('no wait for New pallet',
             edited(good, lambda s: s.get('type') == 'WaitDI' and s['condition'].get('io_port') == 3, None),
             {t('after the twelfth carton')}),
        ]
    if task_id == 'P3_UNLOAD_WITH_RETRY':
        retry = [s['id'] for s in good['program']['steps']]
        first = next(n for n, s in enumerate(good['program']['steps']) if s.get('type') == 'ConditionalJump')
        second_try = set(retry[first + 1:first + 6])                    # SET DO 0, WAIT, SET DO 1, WAIT DI, IF
        return [
            ('no second try', edited_all(good, lambda s: s['id'] in second_try, None),
             {t('the program tries that carton'), t('at the carton it cannot hold')}),
            ('fault lift only 50 mm', edited(good, at((-720, 100, 770)), shift('z', -50.0)),
             {t('at the carton it cannot hold')}),
            ('no MESSAGE step', edited(good, lambda s: s.get('type') == 'Message', None),
             {t('The program shows the operator')}),
        ]
    if task_id == 'M1_LOAD_MACHINE':
        return [
            ('no wait for Door open: into the closed door', edited(good, wait_di(2), None),
             {t('the tool and the blank are inside the machine'), t('If Door open does not come'),
              t('the tool body and the held blank never enter')}),
            ('gripper opens before the clamp', edited(good, wait_di(4), None),
             {t('the gripper opens only after Vise clamped')}),
            ('start pulse 0.3 s', edited(good, waiting(0.6), set_value('wait_duration_s', 0.3)),
             {t('Cycle start pulses once')}),
            ('straight to the door', edited(good, at((-600, 400, 700)), None),
             {t('the tool body and the held blank')}),
        ]
    if task_id == 'W1_FILLET_WELD':
        return [
            ('travel 12 mm/s', edited(good, lambda s: s.get('speed_ratio') == 0.8, set_value('speed_ratio', 1.2)),
             {t('while the arc is on, the travel speed')}),
            ('no crater fill', edited(good, waiting(0.5), None),
             {t('the torch moves only after Arc OK')}),
            ('no wait for Arc OK', edited(good, wait_di(6), None),
             {t('the torch moves only after Arc OK'), t('If Arc OK does not come')}),
        ]
    if task_id == 'M2_MACHINE_12_PARTS':
        return [
            ('lift before the vise opens', edited(good, wait_di(4, False), None),
             {t('after every release of the vise')}),
            ('no wait for Cycle done', edited(good, wait_di(5), None),
             {t('after every Cycle start the door stays shut'), t('If Cycle done does not come')}),
            ('start while the door closes', edited(good, wait_di(3), None),
             {t('Cycle start pulses twelve times')}),
        ]
    if task_id in ('P4_FIX_PALLET', 'M4_FIX_LOAD', 'W4_FIX_WELD', 'D4_FIX_BEAD'):
        start = os.path.join(HERE, 'tasks', task_id, 'start', sheet['start_program'])
        with open(start, encoding='utf-8') as f:
            unfixed = json.load(f)
        return [('the start program saved unchanged', unfixed, None)]
    if task_id == 'M3_MACHINE_MOVED':
        machine = lambda s: s.get('type') == 'MoveL' and abs(s['cart_target']['y'] + 150.0) < 0.5   # noqa: E731
        return [
            ('machine points not moved', edited_all(good, machine, set_value_xyz('y', 0.0)),
             {t('the gripper closes on the blank at Blank 1')}),
            ('moves in the air at 20 %',
             edited_all(good, lambda s: s.get('speed_ratio') == 100.0 and s.get('type') == 'MoveL', set_value('speed_ratio', 20.0)),
             {t('In that run the cycle')}),
            ('descent into the vise at 30 %', edited(good, at((-850, -150, 550)), set_value('speed_ratio', 30.0)),
             {t('the descents to the blank and into the vise')}),
        ]
    if task_id == 'W3_STITCH_WELD':
        def pitch(mm):
            def change(step):
                step['point_offset'][0]['distance_mm'] = mm
            return change
        return [
            ('pitch 70 mm', edited_all(good, lambda s: bool(s.get('point_offset')), pitch(-70.0)),
             {t('the arc goes on five times'), t('while the arc is on, the wire tip')}),
            ('no crater fill', edited(good, waiting(0.5), None), {t('at every stitch the torch moves')}),
            ('no wait for Arc OK', edited(good, wait_di(6), None),
             {t('at every stitch the torch moves'), t('If Arc OK does not come')}),
            ('travel 10 mm/s', edited(good, lambda s: s.get('speed_ratio') == 0.8, set_value('speed_ratio', 1.0)),
             {t('while the arc is on, the travel speed')}),
        ]
    if task_id == 'W2_PIPE_ROUND_WELD':
        return [
            ('no overlap', edited(good, lambda s: s.get('type') == 'MoveC' and abs(s.get('circ_angle', 0) - 11) < 0.01, None),
             {t('the arc goes on once, at Weld start'), t('while the arc is on, the wire tip')}),
            ('travel 10 mm/s', edited_all(good, lambda s: s.get('type') == 'MoveC', set_value('speed_ratio', 6.4)),
             {t('while the arc is on, the travel speed')}),
            ('no crater fill', edited(good, waiting(0.5), None), {t('the torch moves only after Arc OK')}),
        ]
    if task_id == 'D1_BEAD_ON_THE_MOVE':
        bead = lambda s: s.get('type') == 'MoveL' and s['cart_target']['z'] == 563.0 and s.get('speed_ratio') == 10.0  # noqa: E731
        one_mm = lambda s: s.get('blending_radius_mm', 0.0) > 0      # noqa: E731
        at_switch = 'where Glue goes on and where it goes off'
        return [
            ('both pass points APPROX 1mm', edited_all(good, one_mm, set_value('blending_radius_mm', 1.0)), set()),
            ('gun on standing', edited(good, at((-625, -200, 563)), set_value('blending_radius_mm', 0.0)),
             {t(at_switch), t('while Glue is on, the nozzle moves at the bead speed')}),
            ('gun off 25 mm before the end', edited(good, at((-625, 185, 563)), shift('y', -10.0)),
             {t('Glue goes on once'), t('while Glue is on, the nozzle tip stays')}),
            ('bead at 5 m/min', edited_all(good, bead, set_value('speed_ratio', 8.3)),
             {t(at_switch), t('while Glue is on, the nozzle moves at the bead speed')}),
        ]
    if task_id == 'D2_CONTOUR_R20':
        last = lambda s: at((-600, 0, 563))(s) and s.get('type') == 'MoveL' and s.get('speed_ratio') == 10.0  # noqa: E731
        return [
            ('corners not rounded', edited_all(good, lambda s: s.get('blending_radius_mm', 0.0) > 0, set_value('blending_radius_mm', 0.0)),
             {t('while Glue is on, the nozzle moves at the bead speed')}),
            ('first corner via 3 mm off', edited(good, lambda s: s.get('type') == 'MoveC', shift('x', 3.0, 'cart_via')),
             {t('while Glue is on, the nozzle tip stays')}),
            ('stops short of Bead start', edited(good, last, None),
             {t('Glue goes on once and off once'), t('while Glue is on, the nozzle tip stays')}),
        ]
    if task_id == 'D3_TWO_PARTS':
        bead2 = lambda s: (s.get('type') == 'MoveL' and s['cart_target']['y'] > 90 and s['cart_target']['z'] == 563.0  # noqa: E731
                           and s.get('speed_ratio') == 10.0)
        return [
            ('bead 2 at 5 m/min', edited_all(good, bead2, set_value('speed_ratio', 8.3)),
             {t('wherever Glue goes on or off'), t('while Glue is on, the nozzle moves at the bead speed')}),
            ('bead 2 5 mm off in X', edited_all(good, lambda s: s.get('type') == 'MoveL' and s['cart_target']['y'] > 0, shift('x', 5.0)),
             {t('Glue goes on twice'), t('while Glue is on, the nozzle tip stays')}),
        ]
    return []


def stop_on_flag(program, port, register, output):
    """A correct other way to stop on a missing input (skeptic review 2026-12-10, K3): the WAIT DI on `port` sets
    R<register> on its timeout instead of stopping, and the program then switches `output` off and RETURNs:
    IF R=0 GOTO 90, SET DO <output> = LOW, RETURN, LABEL 90."""
    changed = copy.deepcopy(program)
    steps = changed['program']['steps']
    k = next(i for i, s in enumerate(steps) if wait_di(port)(s))
    steps[k]['timeout_flag_register'] = register
    plain = {'base_id': 0, 'tool_id': 0}
    steps[k + 1:k + 1] = [
        {**plain, 'type': 'ConditionalJump', 'comment': f'IF R[{register}]=0 GOTO 90', 'id': 0, 'jump_target_id': 90,
         'condition': {'io_port': 0, 'op': 'EQ', 'operand': 0, 'register_index': register, 'source': 'REG',
                       'trigger_on_state': True}},
        {**plain, 'type': 'SetDO', 'comment': f'SET DO[{output}]=LOW', 'id': 0, 'io_port': output, 'io_state': False},
        {**plain, 'type': 'Return', 'comment': 'RETURN', 'id': 0},
        {**plain, 'type': 'Label', 'comment': 'LABEL 90', 'id': 90, 'jump_target_id': 0},
    ]
    for n, step in enumerate(steps):
        if step['type'] != 'Label':
            step['id'] = n
    return changed


def wait_di(port, level=True):
    """Picks a WAIT DI step on an input for a level."""
    return lambda s: (s.get('type') == 'WaitDI' and s['condition'].get('io_port') == port
                      and s['condition'].get('trigger_on_state') == level)


def waiting(seconds):
    """Picks a WAIT step of a duration."""
    return lambda s: s.get('type') == 'WaitTime' and abs(s.get('wait_duration_s', -1) - seconds) < 1e-6


def set_value_xyz(axis, value):
    def change(step):
        step['cart_target'][axis] = value
    return change


def selftest_sheet(task_id, sheet, update, stamp, failures, variants_only=False):
    """A task in the standard: its solution through the editor, graded by grader v1 on the UDP twin, then its
    broken variants, each of which must fail exactly the Done criteria it breaks."""
    run_dir = os.path.join(tempfile.gettempdir(), 'hexa_ai_bench_selftest', f'{task_id}_udp_{stamp}')
    deployment, workspace, results = run_task.stage(run_dir, task_id, None, 'udp')
    programs = os.path.join(deployment, 'programs')
    file_name = sheet['program'] + '.hexaprogram'
    reference = os.path.join(HERE, 'grader', 'reference', task_id + '.hexaprogram')
    transcript = []
    cli = grade.Cli(run_task.CLI, transcript)
    simulator = run_task.start_udp_simulator(deployment)
    app = run_task.start_app(deployment, cli)
    try:
        if app is None:
            failures.append(f'{task_id}: HexaStudio did not come up READY')
            return
        if not run_task.enable_drives(app, cli, deployment):
            failures.append(f'{task_id}: the drives of the UDP simulator could not be enabled')
            return
        saved = os.path.join(programs, file_name)
        if not variants_only:
            editor = Editor(cli)
            SOLUTIONS[task_id](editor)
            check = editor.check()
            editor.save(file_name)
            if editor.failures:
                print(f'[FAIL] {task_id} / solution: the editor refused: {editor.failures[:5]}')
                failures.append(f'{task_id} / solution (editor)')
            print(f'    {task_id} / solution: CHECK "{check}"')
            verdict = v1.grade_sheet(task_id, sheet, cli, programs, deployment)
            report(failures, f'{task_id} / solution', verdict, set())
            with open(os.path.join(results, 'verdict_solution.json'), 'w', encoding='utf-8') as f:
                json.dump({**verdict, 'cli_transcript': transcript}, f, indent=2)
            if update and verdict['passed']:
                shutil.copyfile(saved, reference)
                print(f'    reference written: {reference}')
        if not os.path.isfile(reference):
            print(f'    {task_id}: no reference yet - variants skipped')
            return
        with open(reference, encoding='utf-8') as f:
            good = json.load(f)
        for name, program, must_fail in variants_v1(task_id, sheet, good):
            if os.path.exists(saved):
                os.remove(saved)
            if program is not None:
                with open(saved, 'w', encoding='utf-8') as f:
                    json.dump(program, f, indent=1)
            verdict = v1.grade_sheet(task_id, sheet, cli, programs, deployment, require_editor=False)
            report(failures, f'{task_id} / {name}', verdict, must_fail)
    finally:
        if app is not None:
            run_task.stop_app(app)
        run_task.stop_app(simulator)
        if os.path.isfile(os.path.join(deployment, 'trace.csv')):
            shutil.copy(os.path.join(deployment, 'trace.csv'), results)
        run_task.bring_back(workspace, run_dir)


def selftest_task(task_id, update, stamp, failures, backend, variants_only=False):
    sheet = sheet_data.task_sheet(task_id)
    if sheet:
        selftest_sheet(task_id, sheet, update, stamp, failures, variants_only)
        return
    rules = TASKS[task_id]
    run_dir = os.path.join(tempfile.gettempdir(), 'hexa_ai_bench_selftest', f'{task_id}_{backend}_{stamp}')
    deployment, workspace, results = run_task.stage(run_dir, task_id, None, backend)
    programs = os.path.join(deployment, 'programs')
    transcript = []
    cli = grade.Cli(run_task.CLI, transcript)
    simulator = run_task.start_udp_simulator(deployment) if backend == 'udp' else None
    app = run_task.start_app(deployment, cli)
    if app is None:
        failures.append(f'{task_id}: HexaStudio did not come up READY')
        if simulator is not None:
            run_task.stop_app(simulator)
        run_task.bring_back(workspace, run_dir)
        return
    try:
        if backend == 'udp' and not run_task.enable_drives(app, cli, deployment):
            failures.append(f'{task_id}: the drives of the UDP simulator could not be enabled')
            return
        # 1. The bench's own solution, built through the editor, then checked and saved like an agent would.
        editor = Editor(cli)
        SOLUTIONS[task_id](editor)
        check = editor.check()
        editor.save(rules.program_file)
        if editor.failures:
            print(f'[FAIL] {task_id} / solution: the editor refused: {editor.failures[:5]}')
            failures.append(f'{task_id} / solution (editor)')
        print(f'    {task_id} / solution: CHECK "{check}"')
        # The status bar's STATS page left open, as the T05 grading of 2026-11-30 found it: SIM/REAL
        # is then off screen, and the grader must close the page before it switches (F-067).
        opened = cli.call('press', 'main.status.stats').get('ok')
        mode_error = (cli.call('read', 'main.status.mode').get('error') or {}).get('code')
        if not opened or mode_error != 'TargetHidden':
            print(f'[FAIL] {task_id} / STATS page left open: pressed {opened}, SIM/REAL read {mode_error}')
            failures.append(f'{task_id} / STATS page left open')
        verdict = grade.grade(task_id, cli, programs)
        report(failures, f'{task_id} / solution', verdict, set())
        with open(os.path.join(results, 'verdict_solution.json'), 'w', encoding='utf-8') as f:
            json.dump({**verdict, 'cli_transcript': transcript}, f, indent=2)
        saved = os.path.join(programs, rules.program_file)
        if update and verdict['passed']:
            shutil.copyfile(saved, reference_path(rules))
            print(f'    reference written: {reference_path(rules)}')
        # 2. Broken variants of the reference.
        if not os.path.isfile(reference_path(rules)):
            print(f'    {task_id}: no reference yet - variants skipped')
            return
        with open(reference_path(rules), encoding='utf-8') as f:
            good = json.load(f)
        for name, program, must_fail in variants(task_id, good):
            if os.path.exists(saved):
                os.remove(saved)
            if program is not None:
                with open(saved, 'w', encoding='utf-8') as f:
                    json.dump(program, f, indent=1)
            verdict = grade.grade(task_id, cli, programs, with_reference=False)
            report(failures, f'{task_id} / {name}', verdict, must_fail)
    finally:
        run_task.stop_app(app)
        if simulator is not None:
            run_task.stop_app(simulator)
        run_task.bring_back(workspace, run_dir)


def main():
    args = [arg for arg in sys.argv[1:] if not arg.startswith('--')]
    update = '--update-references' in sys.argv[1:]
    backend = 'udp' if '--udp' in sys.argv[1:] else 'sim'
    variants_only = '--variants-only' in sys.argv[1:]
    tasks = args or sorted(TASKS) + sorted(name for name in os.listdir(sheet_data.TASKS_DIR)
                                            if sheet_data.task_sheet(name))
    _, missing = run_task.runtime_path_entries()
    if missing:
        print(f'cannot run: missing {missing} ({run_task.product.HOW_TO})')
        return 2
    stamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
    failures = []
    for task_id in tasks:
        selftest_task(task_id, update, stamp, failures, backend, variants_only)
    print('SELFTEST: ' + ('ALL OK' if not failures else 'FAILURES: ' + ', '.join(failures)))
    return 0 if not failures else 1


if __name__ == '__main__':
    sys.exit(main())
