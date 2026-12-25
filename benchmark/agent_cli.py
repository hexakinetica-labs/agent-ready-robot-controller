"""The agent's HexaStudioCli in one ablation condition of the Operator's-Path Benchmark (the protocol is in README.md).

Usage (written into the run's HexaStudioCli.cmd by run_task.py):
    py -3 -I agent_cli.py --condition <A|B|C|D|C-pix> --cli <HexaStudioCli.exe> -- <command> [args]

The condition decides which feedback the agent gets; the controller and its screen stay the same, and
the grader talks to HexaStudioCli directly. A hidden target answers as one that is not on screen
(TargetHidden), and `list` leaves it out:
    A      blind: neither CHECK (the CHECK chip and its issues) nor runs (the RUN tab, STATS, DIAGNOSTICS)
    B      + CHECK: CHECK is visible, still no runs
    C      + runs: the RUN tab, STATS and DIAGNOSTICS too
    D      + the assistant (HexaAssist: WHY STOPPED?, SYSTEM STATE?, questions)
    C-pix  as C, but the screen is seen only through `shot`: `list`, `read` and `wait` are refused
In A to D there is no `shot`: a picture would show what the condition hides.
SET PP runs the program from the selected line: it belongs to the runs (a run in condition A pressed it and
ran the program, skeptic review 2026-12-10, K1); jogging, GO HOME and TEACH VIA stay. In every condition the
targets that show a path of the controller's computer are hidden (the programs folder, the URDF, a tool's
model): they lead to the controller's log and trace and to the bench (K2).
"""
import argparse
import json
import subprocess
import sys

RUN = ('main.editor.run', 'main.stats', 'main.status.stats', 'diagnostics', 'main.editor.teach.set_pp')
CHECK = ('main.editor.check', 'main.editor.issues')
ASSIST = ('main.editor.assist',)
PATHS = ('main.editor.file.folder', 'settings.robot.urdf', 'settings.tools.model')
HIDDEN = {
    'A': CHECK + RUN + ASSIST + PATHS,
    'B': RUN + ASSIST + PATHS,
    'C': ASSIST + PATHS,
    'D': PATHS,
    'C-pix': ASSIST + PATHS,
}
# The status word opens DIAGNOSTICS when pressed; without DIAGNOSTICS nothing would close that card.
NOT_PRESSABLE = {'A': ('main.status.robot',), 'B': ('main.status.robot',)}
COMMANDS = {
    'A': ('list', 'read', 'press', 'set', 'wait'),
    'B': ('list', 'read', 'press', 'set', 'wait'),
    'C': ('list', 'read', 'press', 'set', 'wait'),
    'D': ('list', 'read', 'press', 'set', 'wait'),
    'C-pix': ('shot', 'press', 'set'),
}


def covered(target, prefixes):
    return any(target == prefix or target.startswith(prefix + '.') for prefix in prefixes)


def refuse(code, message):
    sys.stdout.buffer.write((json.dumps({'ok': False, 'error': {'code': code, 'message': message}}) + '\n')
                            .encode('utf-8'))
    return 1


def main():
    parser = argparse.ArgumentParser(description="HexaStudioCli in one Operator's-Path Benchmark condition")
    parser.add_argument('--condition', required=True, choices=sorted(HIDDEN))
    parser.add_argument('--cli', required=True)
    parser.add_argument('command', nargs=argparse.REMAINDER)
    args = parser.parse_args()
    command = args.command[1:] if args.command[:1] == ['--'] else args.command
    if not command:
        return subprocess.call([args.cli])            # HexaStudioCli's own usage text

    verb = command[0]
    if verb in ('list', 'read', 'press', 'set', 'wait', 'shot') and verb not in COMMANDS[args.condition]:
        if verb == 'shot':
            return refuse('InvalidRequest', 'shot is not available in this bench run: the screen is read '
                                            'through list, read and wait.')
        return refuse('InvalidRequest', f'{verb} is not available in this bench run: the screen is seen '
                                        f'only through shot; press and set act on the target ids.')
    target = command[1] if len(command) > 1 and verb in ('read', 'press', 'set', 'wait') else None
    if target is not None and (covered(target, HIDDEN[args.condition])
                               or (verb == 'press' and covered(target, NOT_PRESSABLE.get(args.condition, ())))):
        return refuse('TargetHidden', f'{target} is not available in this bench run.')

    # HexaStudioCli answers in UTF-8: the bytes pass through untouched, only a list is rewritten.
    answer = subprocess.run([args.cli, *command], capture_output=True)
    out = answer.stdout
    if verb == 'list' and answer.returncode == 0 and HIDDEN[args.condition]:
        try:
            reply = json.loads(out.decode('utf-8'))
            reply['value'] = [entry for entry in reply['value']
                              if not covered(str(entry.get('id', '')), HIDDEN[args.condition])]
            out = (json.dumps(reply, ensure_ascii=False) + '\n').encode('utf-8')
        except (ValueError, KeyError, TypeError, AttributeError):
            return refuse('InvalidRequest', 'the bench could not read the list answer.')
    sys.stdout.buffer.write(out)
    sys.stderr.buffer.write(answer.stderr)
    return answer.returncode


if __name__ == '__main__':
    sys.exit(main())
