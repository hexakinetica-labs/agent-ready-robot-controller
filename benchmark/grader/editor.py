"""The program editor driven through HexaStudioCli, the way an agent must drive it: CMD steps, + TEACH,
the point's fields on EDIT, every value answered on the on-screen keyboard (manual chapter 15).

Used by the bench's own solutions (solutions.py): a task counts as solvable only when a scripted
solution builds it this way - never by writing a program file.
"""
import time

import grade

AXES = ('x', 'y', 'z', 'rx', 'ry', 'rz')


class Editor:
    def __init__(self, cli):
        self.cli = cli
        self.failures = []

    def ok(self, *args, **kwargs):
        response = self.cli.call(*args, **kwargs)
        if not response.get('ok'):
            self.failures.append(f'{" ".join(str(arg) for arg in args)}: {response.get("error")}')
        return response.get('value')

    def press_when_enabled(self, target, timeout_s=15.0):
        """A control the robot's state disables for a moment (+ TEACH while moving) is pressed once it
        takes the press - the agent waits the way an operator does."""
        deadline = time.time() + timeout_s
        while True:
            response = self.cli.call('press', target)
            code = (response.get('error') or {}).get('code')
            if response.get('ok') or code != 'TargetDisabled' or time.time() > deadline:
                if not response.get('ok'):
                    self.failures.append(f'press {target}: {response.get("error")}')
                return
            time.sleep(grade.POLL_PERIOD_S)

    def keyboard(self, value):
        self.cli.poll('keyboard.prompt', bool, 10.0)
        self.ok('set', 'keyboard.input', str(value))
        self.ok('press', 'keyboard.enter')

    def confirm_if_open(self):
        if self.cli.call('read', 'confirm.text').get('ok'):
            self.ok('press', 'confirm.ok')
        elif self.cli.call('read', 'dialog').get('ok'):
            self.ok('press', 'dialog.ok')

    def mode(self, mode):
        switched, why = grade.set_mode(self.cli, mode)
        if not switched:
            self.failures.append(f'could not switch to {mode}: {why}')

    def clear(self):
        """CLEAR only when there are steps: on an empty program the button is disabled."""
        self.ok('press', 'main.editor.run')
        if self.cli.value('read', 'main.editor.rows'):
            self.ok('press', 'main.editor.clear')
            self.confirm_if_open()

    def cmd(self, button, *answers):
        """A CMD step after the selected row; each answer goes to the keyboard prompt it opens."""
        self.ok('press', 'main.editor.cmd')
        self.ok('press', f'main.editor.cmd.{button}')
        for answer in answers:
            self.keyboard(answer)

    def edit(self, field, *values):
        """An EDIT field of the selected step; each value answers the keyboard prompt it opens
        (an offset axis asks two: register, then mm)."""
        self.ok('press', 'main.editor.edit')
        self.ok('press', f'main.editor.edit.{field}')
        for value in values:
            self.keyboard(value)

    def zone(self, label):
        """The selected step's blend zone: FINE or APPROX <n>mm (a drop-down on EDIT)."""
        self.ok('press', 'main.editor.edit')
        self.ok('set', 'main.editor.edit.zone', label)

    def passing(self):
        """The selected SET DO switches on the move (SWITCH: AT STOP -> PASSING)."""
        self.ok('press', 'main.editor.edit')
        self.ok('press', 'main.editor.edit.switch')

    def teach(self, motion, pose=None, speed=None):
        """+ TEACH: a point at the current pose after the selected row, then its exact numbers."""
        self.ok('press', 'main.editor.teach')
        self.ok('set', 'main.editor.teach.motion', motion)
        self.press_when_enabled('main.editor.teach.point')
        if pose is not None:
            for axis, value in zip(AXES, pose):
                self.edit(axis, value)
        if speed is not None:
            self.edit('vel', speed)

    def angle(self, degrees):
        """ANGLE of the CIRC points taught next (TEACH tab): a part of the circle or 360 for a full one."""
        self.ok('press', 'main.editor.teach')
        self.ok('press', 'main.editor.teach.angle')
        self.keyboard(degrees)

    def move_selected(self, direction):
        """MOVE the selected step up or down by one row (TEACH tab)."""
        self.ok('press', 'main.editor.teach')
        self.ok('press', f'main.editor.teach.move_{direction}')

    def teach_via(self):
        self.ok('press', 'main.editor.teach')
        self.press_when_enabled('main.editor.teach.via')

    def wait(self, seconds):
        self.cmd('wait_time')
        self.edit('wait_time', seconds)

    def wait_di(self, port, level, timeout_s=None):
        """WAIT DI after the selected row; with a timeout the program stops when the input does not come."""
        self.cmd('wait_di', port, level)
        if timeout_s is not None:
            self.edit('timeout', timeout_s)

    def jog_tool(self, name):
        """The jog panel's tool, chosen by its name: the points taught next are stored in it."""
        self.ok('press', 'main.jog.tool')
        self.cli.poll('chooser.title', bool, 10.0)
        self.ok('set', 'chooser.list', name)
        self.ok('press', 'chooser.select')

    def select_line(self, line):
        self.ok('press', 'main.editor.run')
        self.ok('press', 'main.editor.goto_line')
        self.keyboard(line)

    def delete_selected(self):
        self.ok('press', 'main.editor.teach')
        self.ok('press', 'main.editor.teach.delete')
        self.confirm_if_open()

    def cycle_text(self):
        """The STATS cycle cell - the last completed run, e.g. "0.75 s"; '' before any run."""
        self.ok('press', 'main.status.stats')
        text = self.cli.value('read', 'main.stats.cycle') or ''
        self.ok('press', 'main.stats.close')
        return text

    def run_from_selected(self, timeout_s=60.0):
        """SET PP: the program runs from the selected line - how the robot is brought to a pose.

        A short SET PP run (a helper LIN of half a second) can end before the robot status is ever
        read as MOVING (HexaStudio finding F-014), so the run counts as done when the robot is READY
        again AND the STATS cycle cell shows a new completed run. Two runs of exactly the same shown
        cycle time in a row would read as "no new run" - the helper then reports a failure."""
        before = self.cycle_text()
        self.ok('press', 'main.editor.teach')
        self.press_when_enabled('main.editor.teach.set_pp')
        deadline = time.time() + timeout_s
        status = None
        while time.time() < deadline:
            status = self.cli.value('read', 'main.status.robot')
            if status == 'ERROR':
                break
            if status == 'READY':
                after = self.cycle_text()
                if after and after != before:
                    return
            time.sleep(grade.POLL_PERIOD_S)
        self.failures.append(f'SET PP run did not end READY with a new cycle time: {status}')

    def check(self):
        return self.cli.poll('main.editor.check', lambda text: bool(text) and 'checking' not in text.lower(), 30.0)

    def save(self, file_name):
        self.ok('press', 'main.editor.file')
        self.ok('press', 'main.editor.file.save')
        self.keyboard(file_name)
        self.confirm_if_open()
        self.ok('press', 'main.editor.run')
        saved = self.cli.poll('main.editor.program', lambda text: text.startswith(file_name), 15.0)
        if not saved.startswith(file_name):
            self.failures.append(f'not saved as {file_name}: "{saved}"')

    def load(self, file_name):
        if not grade.load_through_file_tab(self.cli, file_name):
            self.failures.append(f'could not load {file_name}')
