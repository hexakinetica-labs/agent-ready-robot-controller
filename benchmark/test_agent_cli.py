"""Offline check of agent_cli.py, the ablation conditions: a fake HexaStudioCli answers every command,
and each condition must pass, hide or refuse exactly what the README's table says.

Usage: py -3 test_agent_cli.py   (exit code 0 = all checks pass)
"""
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
FAKE = r'''import json, sys
args = sys.argv[1:]
if args[:1] == ['list']:
    ids = ['main.status.robot', 'main.status.stats', 'main.editor.check', 'main.editor.issues',
           'main.editor.run', 'main.editor.run.run', 'main.editor.assist.why_stopped',
           'main.editor.teach.point', 'diagnostics.log', 'main.stats.cycle', 'main.editor.checkpoint']
    print(json.dumps({'ok': True, 'value': [{'id': i, 'kind': 'button'} for i in ids]}))
else:
    print(json.dumps({'ok': True, 'value': ' '.join(args) + ' ·'}))
'''

CASES = [
    # (condition, command, expected: 'pass' | 'hidden' | 'refused')
    ('A', ['read', 'main.editor.check'], 'hidden'),
    ('A', ['wait', 'main.editor.issues', '--changes'], 'hidden'),
    ('A', ['press', 'main.editor.run'], 'hidden'),
    ('A', ['press', 'main.editor.run.run'], 'hidden'),
    ('A', ['press', 'main.status.stats'], 'hidden'),
    ('A', ['read', 'diagnostics.log'], 'hidden'),
    ('A', ['press', 'main.status.robot'], 'hidden'),
    ('A', ['read', 'main.status.robot'], 'pass'),
    ('A', ['press', 'main.editor.teach.point'], 'pass'),
    ('A', ['read', 'main.editor.checkpoint'], 'pass'),      # a prefix only covers whole path levels
    ('A', ['shot'], 'refused'),
    ('B', ['read', 'main.editor.check'], 'pass'),
    ('B', ['press', 'main.editor.run.run'], 'hidden'),
    ('B', ['read', 'main.stats.cycle'], 'hidden'),
    ('B', ['press', 'main.status.robot'], 'hidden'),
    ('C', ['press', 'main.editor.run.run'], 'pass'),
    ('C', ['read', 'diagnostics.log'], 'pass'),
    ('C', ['press', 'main.status.robot'], 'pass'),
    ('C', ['press', 'main.editor.assist.why_stopped'], 'hidden'),
    ('C', ['shot'], 'refused'),
    ('D', ['press', 'main.editor.assist.why_stopped'], 'pass'),
    ('D', ['read', 'main.editor.check'], 'pass'),
    ('D', ['shot'], 'refused'),
    ('C-pix', ['shot'], 'pass'),
    ('C-pix', ['press', 'main.editor.run.run'], 'pass'),
    ('C-pix', ['read', 'main.status.robot'], 'refused'),
    ('C-pix', ['list'], 'refused'),
    ('C-pix', ['wait', 'main.status.robot', '--equals', 'READY'], 'refused'),
    ('C-pix', ['set', 'main.editor.assist.input', 'why'], 'hidden'),
]
LISTED = {
    'A': ['main.status.robot', 'main.editor.teach.point', 'main.editor.checkpoint'],
    'B': ['main.status.robot', 'main.editor.check', 'main.editor.issues', 'main.editor.teach.point',
          'main.editor.checkpoint'],
    'C': ['main.status.robot', 'main.status.stats', 'main.editor.check', 'main.editor.issues', 'main.editor.run',
          'main.editor.run.run', 'main.editor.teach.point', 'diagnostics.log', 'main.stats.cycle',
          'main.editor.checkpoint'],
}


def call(cli, condition, command):
    run = subprocess.run([sys.executable, '-I', os.path.join(HERE, 'agent_cli.py'), '--condition', condition,
                          '--cli', cli, '--', *command], capture_output=True)
    return run.returncode, json.loads(run.stdout.decode('utf-8'))


def main():
    failures = []
    with tempfile.TemporaryDirectory() as folder:
        fake = os.path.join(folder, 'fake_cli.py')
        with open(fake, 'w', encoding='utf-8') as f:
            f.write(FAKE)
        cli = os.path.join(folder, 'fake_cli.cmd')
        with open(cli, 'w', encoding='ascii') as f:
            f.write(f'@"{sys.executable}" -I "{fake}" %*\n')
        for condition, command, expected in CASES:
            code, answer = call(cli, condition, command)
            error = (answer.get('error') or {}).get('code')
            got = 'pass' if answer.get('ok') else ('hidden' if error == 'TargetHidden' else 'refused')
            if got != expected or (code == 0) != (got == 'pass'):
                failures.append(f'{condition} {" ".join(command)}: expected {expected}, got {got} (exit {code})')
        for condition, ids in LISTED.items():
            _, answer = call(cli, condition, ['list'])
            listed = [entry['id'] for entry in answer.get('value', [])]
            if listed != ids:
                failures.append(f'{condition} list: {listed}')
        _, answer = call(cli, 'D', ['read', 'main.status.robot'])
        if answer.get('value') != 'read main.status.robot ·':
            failures.append(f'UTF-8 pass-through: {answer!r}')
    for failure in failures:
        print(f'[FAIL] {failure}')
    print('AGENT_CLI: ' + ('ALL OK' if not failures else f'{len(failures)} FAILURES') +
          f' ({len(CASES)} commands, {len(LISTED)} lists)')
    return 0 if not failures else 1


if __name__ == '__main__':
    sys.exit(main())
