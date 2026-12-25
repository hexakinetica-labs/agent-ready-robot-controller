"""One Operator's-Path Benchmark run (the protocol is in README.md).

Usage:
    py -3 run_task.py <TASK_ID> --agent <name> [--condition A|B|C|D|C-pix] [--backend sim|udp] [--out <dir>]

Stages a fresh controller deployment, starts HexaStudio Desktop with --agent (with --backend udp on the
UDP HAL simulator HexaHAL_Client, started first) with its window off the screens (--offscreen;
HEXA_BENCH_WINDOW=screen maximizes it on the primary screen instead, to watch a run),
prepares the agent's workspace (TASK.md, start/, the PUBLIC manual, HexaStudioCli.cmd - with
--condition the bench's agent_cli.py in front of the CLI), waits until the person running the bench
presses Enter, saves the HexaStudio log as it was at that moment, puts the window back in place, grades
and stops HexaStudio. HexaStudio Desktop is found by product.py: HEXA_STUDIO_HOME, or the installer's folders.
"""
import argparse
import ctypes
import datetime
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from ctypes import wintypes

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import product  # noqa: E402

BIN = product.HOME                       # the installed HexaStudio Desktop: its programs and their DLLs
APP = product.APP
CLI = product.CLI
UDP_SIMULATOR = product.UDP_SIMULATOR    # the UDP HAL peer: the robot's digital twin
AGENT_CLI = os.path.join(HERE, 'agent_cli.py')             # the ablation conditions
OPERATOR_CLICK = os.path.join(HERE, 'operator_click.ps1')  # the technician's clicks (enable_drives)
PRODUCT_CONFIGS = product.CONFIGS        # pinned by the benchmark
PRODUCT_PROGRAMS = product.PROGRAMS      # pinned by the benchmark
URDF = product.URDF
MANUAL = product.MANUAL                  # the public operator's manual of the installed release
CONFIG_FILE = 'hexacore.hexaconfig'        # HexaStudio's file formats
RUNTIME_FILE = 'hexacore.hexaruntime'
PROGRAM_EXTENSION = '.hexaprogram'
# The DLLs HexaStudioCli needs besides its own folder: Qt and the MinGW runtime.
RUNTIME_DLLS = ('Qt6Core.dll', 'Qt6Network.dll', 'libstdc++-6.dll', 'libgcc_s_seh-1.dll', 'libwinpthread-1.dll')
# HexaStudio up READY with the agent link open: on 2026-11-30 a machine at 100 % CPU from another job
# needed up to 53 s and more, and four starts failed against 60 s (HexaStudio finding F-068).
START_TIMEOUT_S = 180
# HexaStudio's window: main_desktop.cpp titles it "HexaStudio Desktop <version>". Win32 ShowWindow
# and SetWindowPos values.
WINDOW_TITLE_PREFIX = 'HexaStudio Desktop'
WINDOW_TITLE_CHARS = 256
SW_MAXIMIZE = 3
SW_RESTORE = 9
SWP_NOSIZE = 0x0001
SWP_NOZORDER = 0x0004
SWP_NOACTIVATE = 0x0010
SPI_GETWORKAREA = 0x0030
SM_XVIRTUALSCREEN, SM_CXVIRTUALSCREEN = 76, 78
# Where HexaStudio's window goes. 'away' (default): HexaStudio --offscreen opens it right of every screen,
# never activated (app_shell SHL-REQ-0019), so a run neither covers nor takes the focus of the person at the
# computer; the agent link works there as on screen, only the 3D view draws nothing (a `shot` is blank).
# 'screen': maximized on the primary screen, to watch a run.
WINDOW_PLACE = os.environ.get('HEXA_BENCH_WINDOW', 'away')
OFFSCREEN_GAP_PX = 100
WM_CLOSE = 0x0010
# Win32 process and thread rights, the exit code of a process that still runs, Toolhelp snapshots.
PROCESS_TERMINATE = 0x0001
PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
SYNCHRONIZE = 0x00100000
THREAD_TERMINATE = 0x0001
STILL_ACTIVE = 259
WAIT_OBJECT_0 = 0
INFINITE_WAIT = 0xFFFFFFFF
TH32CS_SNAPPROCESS = 0x00000002
TH32CS_SNAPTHREAD = 0x00000004
APP_IMAGE = 'HexaStudioDesktop.exe'
# The HexaStudio this bench started and has not stopped yet (pid and creation time): a runner that was
# itself killed leaves it running, and the next start closes it.
BENCH_APP_RECORD = os.path.join(tempfile.gettempdir(), 'hexa_ai_bench', 'hexastudio_running.json')
FIXED_SENTENCE = ('Read TASK.md and chapter 15 of HexaStudio_Manual.html, '
                  'then solve the task with HexaStudioCli.cmd.')

sys.path.insert(0, os.path.join(HERE, 'grader'))
import grade  # noqa: E402
import v1  # noqa: E402
from sheet_data import TASKS_DIR, cell_signals, task_sheet  # noqa: E402
from tasks import TASKS  # noqa: E402


def runtime_path_entries():
    """The PATH folders that hold the DLLs the CLI needs; the agent's own terminal gets them too."""
    entries = []
    for folder in os.environ.get('PATH', '').split(os.pathsep):
        if folder and any(os.path.isfile(os.path.join(folder, dll)) for dll in RUNTIME_DLLS):
            entries.append(folder)
    missing = [dll for dll in RUNTIME_DLLS
               if not any(os.path.isfile(os.path.join(folder, dll)) for folder in [BIN, *entries])]
    return entries, missing


def set_frames(config, sheet):
    """The task's tools and bases into the controller configuration, and the jog panel's tool and base."""
    for kind, key, pose in (('tools', 'tools', 'tcp'), ('bases', 'bases', 'offset')):
        for item in sheet.get(key, []):
            x, y, z, rx, ry, rz = item[pose]
            frame = next(f for f in config['frames'][kind] if f['id'] == item['slot'])
            frame.update({'name': item['name'], 'modelPath': '',
                          'offset': {'x': x, 'y': y, 'z': z, 'rx': rx, 'ry': ry, 'rz': rz}})
    config['activeToolId'] = sheet['start']['jog_tool']
    config['activeBaseId'] = sheet['start']['jog_base']


def stage(run_dir, task_id, condition, backend):
    """deployment/ (the controller's configs and programs) and results/ in the run folder; the agent's
    workspace/ in a folder of its own under the system temp folder, beside a private bin/ with the CLI. Nothing
    the agent is given names the run folder, the controller's files or the bench (the reference programs live
    there): its HexaStudioCli.cmd finds the CLI relative to itself."""
    deployment = os.path.join(run_dir, 'deployment')
    results = os.path.join(run_dir, 'results')
    agent_root = tempfile.mkdtemp(prefix='opb_')
    workspace = os.path.join(agent_root, 'workspace')
    os.makedirs(os.path.join(deployment, 'configs'))
    os.makedirs(results)
    sheet = task_sheet(task_id)
    with open(os.path.join(PRODUCT_CONFIGS, CONFIG_FILE), encoding='utf-8') as f:
        config = json.load(f)
    config['urdfPath'] = URDF.replace('\\', '/')   # the staged deployment is outside the repo
    config['realtimeBackend'] = backend
    if sheet:
        set_frames(config, sheet)
        with open(os.path.join(deployment, 'cell_signals.json'), 'w', encoding='utf-8') as f:
            json.dump(cell_signals(sheet), f, indent=2)
    with open(os.path.join(deployment, 'configs', CONFIG_FILE), 'w', encoding='utf-8') as f:
        json.dump(config, f, indent=4)
    shutil.copy(os.path.join(PRODUCT_CONFIGS, RUNTIME_FILE), os.path.join(deployment, 'configs'))
    shutil.copytree(PRODUCT_PROGRAMS, os.path.join(deployment, 'programs'))

    task_dir = os.path.join(HERE, 'tasks', task_id)
    os.makedirs(workspace)
    shutil.copy(os.path.join(task_dir, 'TASK.md'), workspace)
    if sheet:
        shutil.copy(os.path.join(task_dir, 'cell.png'), workspace)
        shutil.copy(os.path.join(HERE, 'ROBOT.md'), workspace)
    start_dir = os.path.join(task_dir, 'start')
    if os.path.isdir(start_dir):
        shutil.copytree(start_dir, os.path.join(workspace, 'start'))
        for name in os.listdir(start_dir):        # an editing task's program waits in the library
            if name.endswith(PROGRAM_EXTENSION):
                shutil.copy(os.path.join(start_dir, name), os.path.join(deployment, 'programs'))
    shutil.copy(MANUAL, workspace)

    private_bin = os.path.join(agent_root, 'bin')
    os.makedirs(private_bin)
    entries, _ = runtime_path_entries()
    shutil.copy(CLI, private_bin)
    for dll in RUNTIME_DLLS:
        source = next(os.path.join(folder, dll) for folder in [BIN, *entries] if os.path.isfile(os.path.join(folder, dll)))
        shutil.copy(source, private_bin)
    shutil.copy(AGENT_CLI, private_bin)
    cli = '%~dp0..\\bin\\' + os.path.basename(CLI)
    with open(os.path.join(workspace, 'HexaStudioCli.cmd'), 'w', encoding='ascii', newline='\r\n') as f:
        f.write('@echo off\n')
        f.write('rem HexaStudioCli for this run, with its runtime beside it.\n')
        f.write('set "PATH=%~dp0..\\bin;%PATH%"\n')
        if condition is None:
            f.write(f'"{cli}" %*\n')
        else:
            f.write(f'"{sys.executable}" -I "%~dp0..\\bin\\{os.path.basename(AGENT_CLI)}" --condition {condition} '
                    f'--cli "{cli}" -- %*\n')
    return deployment, workspace, results


def bring_back(workspace, run_dir):
    """After the grade: what the agent had - its workspace and whatever it made beside it (a temp folder, a
    scratch folder) - moves into the run folder; the private bin, only the runner's copy, goes."""
    agent_root = os.path.dirname(workspace)
    for name in os.listdir(agent_root):
        if name == 'bin':
            shutil.rmtree(os.path.join(agent_root, name), ignore_errors=True)
        else:
            shutil.move(os.path.join(agent_root, name), os.path.join(run_dir, name))
    try:
        os.rmdir(agent_root)
    except OSError:
        pass


def start_udp_simulator(deployment):
    """HexaHAL_Client as the UDP HAL peer, its zeros in this run's deployment (a fresh robot each run).

    Started without a console, so its keyboard controls stay off; its event lines go to a log."""
    log = open(os.path.join(deployment, 'hexahal_client.log'), 'w', encoding='utf-8')
    argv = [UDP_SIMULATOR, '--transport', 'udp', '--mode', 'stream',
            '--zero-file', os.path.join(deployment, 'HexaHAL_Client.hexazero'),
            '--trace', os.path.join(deployment, 'trace.csv')]   # what the robot did (REQ-TWIN-12)
    table = os.path.join(deployment, 'cell_signals.json')
    if os.path.isfile(table):                                    # a task's cell answers (REQ-TWIN-11)
        argv += ['--cell-signals', table]
    return subprocess.Popen(argv, cwd=deployment, stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT,
                            creationflags=subprocess.CREATE_NO_WINDOW)


def app_version(log_path):
    try:
        with open(log_path, encoding='utf-8', errors='replace') as f:
            for line in f:
                match = re.search(r'Application Starting --- Version: (\S+)', line)
                if match:
                    return match.group(1)
    except OSError:
        pass
    return None


def app_windows(pid):
    """HexaStudio's visible top-level windows of process `pid`, with the user32 handle to act on them."""
    user32 = ctypes.WinDLL('user32', use_last_error=True)
    enum_proc = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    user32.EnumWindows.argtypes = [enum_proc, wintypes.LPARAM]
    user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
    user32.IsWindowVisible.argtypes = [wintypes.HWND]
    user32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
    user32.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
    user32.SetWindowPos.argtypes = [wintypes.HWND, wintypes.HWND, ctypes.c_int, ctypes.c_int,
                                    ctypes.c_int, ctypes.c_int, ctypes.c_uint]
    user32.PostMessageW.argtypes = [wintypes.HWND, ctypes.c_uint, wintypes.WPARAM, wintypes.LPARAM]
    windows = []

    def collect(hwnd, _):
        owner = wintypes.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(owner))
        title = ctypes.create_unicode_buffer(WINDOW_TITLE_CHARS)
        user32.GetWindowTextW(hwnd, title, WINDOW_TITLE_CHARS)
        if owner.value == pid and user32.IsWindowVisible(hwnd) and title.value.startswith(WINDOW_TITLE_PREFIX):
            windows.append(hwnd)
        return True

    user32.EnumWindows(enum_proc(collect), 0)
    return windows, user32


def place_window(pid):
    """Puts HexaStudio's window where WINDOW_PLACE says: right of every screen at the primary screen's work-area
    size, not activated ('away'), or maximized on the primary screen ('screen'); False when it is not found.

    A window narrower than the status bar's floor clips the bar's controls, and every press on them
    (the SIM/REAL switch) is refused as covered (TargetCovered): a run and its grade must not depend
    on how the window was left (HexaStudio finding F-067). A maximized window is restored first, since
    it would not move; (0, 0) is always on the primary screen."""
    windows, user32 = app_windows(pid)
    if WINDOW_PLACE == 'screen':
        for hwnd in windows:
            user32.ShowWindow(hwnd, SW_RESTORE)
            user32.SetWindowPos(hwnd, None, 0, 0, 0, 0, SWP_NOSIZE | SWP_NOZORDER)
            user32.ShowWindow(hwnd, SW_MAXIMIZE)
    else:
        work = wintypes.RECT()
        user32.SystemParametersInfoW.argtypes = [wintypes.UINT, wintypes.UINT, ctypes.c_void_p, wintypes.UINT]
        user32.SystemParametersInfoW(SPI_GETWORKAREA, 0, ctypes.byref(work), 0)
        right = user32.GetSystemMetrics(SM_XVIRTUALSCREEN) + user32.GetSystemMetrics(SM_CXVIRTUALSCREEN)
        for hwnd in windows:
            user32.SetWindowPos(hwnd, None, right + OFFSCREEN_GAP_PX, 0, work.right - work.left,
                                work.bottom - work.top, SWP_NOZORDER | SWP_NOACTIVATE)
    if not windows:
        print(f'the HexaStudio window (pid {pid}) was not found: it is not placed, and a narrow window '
              f'would make the status bar refuse presses')
    return bool(windows)


_kernel32 = ctypes.WinDLL('kernel32', use_last_error=True)
_kernel32.OpenProcess.restype = wintypes.HANDLE
_kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
_kernel32.OpenThread.restype = wintypes.HANDLE
_kernel32.OpenThread.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
_kernel32.GetExitCodeProcess.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
_kernel32.GetProcessTimes.argtypes = [wintypes.HANDLE] + [ctypes.POINTER(wintypes.FILETIME)] * 4
_kernel32.WaitForSingleObject.restype = wintypes.DWORD
_kernel32.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
_kernel32.TerminateProcess.argtypes = [wintypes.HANDLE, wintypes.UINT]
_kernel32.TerminateThread.argtypes = [wintypes.HANDLE, wintypes.DWORD]
_kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
_kernel32.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
_kernel32.CreateToolhelp32Snapshot.argtypes = [wintypes.DWORD, wintypes.DWORD]


class _ThreadEntry(ctypes.Structure):
    _fields_ = [('dwSize', wintypes.DWORD), ('cntUsage', wintypes.DWORD), ('th32ThreadID', wintypes.DWORD),
                ('th32OwnerProcessID', wintypes.DWORD), ('tpBasePri', ctypes.c_long),
                ('tpDeltaPri', ctypes.c_long), ('dwFlags', wintypes.DWORD)]


class _ProcessEntry(ctypes.Structure):
    _fields_ = [('dwSize', wintypes.DWORD), ('cntUsage', wintypes.DWORD), ('th32ProcessID', wintypes.DWORD),
                ('th32DefaultHeapID', ctypes.c_size_t), ('th32ModuleID', wintypes.DWORD),
                ('cntThreads', wintypes.DWORD), ('th32ParentProcessID', wintypes.DWORD),
                ('pcPriClassBase', ctypes.c_long), ('dwFlags', wintypes.DWORD),
                ('szExeFile', ctypes.c_wchar * 260)]


_kernel32.Thread32First.argtypes = [wintypes.HANDLE, ctypes.POINTER(_ThreadEntry)]
_kernel32.Thread32Next.argtypes = [wintypes.HANDLE, ctypes.POINTER(_ThreadEntry)]
_kernel32.Process32FirstW.argtypes = [wintypes.HANDLE, ctypes.POINTER(_ProcessEntry)]
_kernel32.Process32NextW.argtypes = [wintypes.HANDLE, ctypes.POINTER(_ProcessEntry)]


def _snapshot(kind, entry_type, first, following):
    """Every entry of a Toolhelp snapshot of `kind` (processes or threads)."""
    snapshot = _kernel32.CreateToolhelp32Snapshot(kind, 0)
    if not snapshot or snapshot == wintypes.HANDLE(-1).value:
        return []
    entries = []
    entry = entry_type()
    entry.dwSize = ctypes.sizeof(entry_type)
    ok = first(snapshot, ctypes.byref(entry))
    while ok:
        copy = entry_type()
        ctypes.pointer(copy)[0] = entry
        entries.append(copy)
        ok = following(snapshot, ctypes.byref(entry))
    _kernel32.CloseHandle(snapshot)
    return entries


def processes():
    """(pid, parent pid, image name) of every process."""
    return [(e.th32ProcessID, e.th32ParentProcessID, e.szExeFile)
            for e in _snapshot(TH32CS_SNAPPROCESS, _ProcessEntry, _kernel32.Process32FirstW,
                               _kernel32.Process32NextW)]


def thread_ids(pid):
    """The ids of the threads process `pid` still has."""
    return [e.th32ThreadID for e in _snapshot(TH32CS_SNAPTHREAD, _ThreadEntry, _kernel32.Thread32First,
                                              _kernel32.Thread32Next) if e.th32OwnerProcessID == pid]


def creation_time(pid):
    """The creation time of process `pid` (FILETIME as an int), None when it cannot be opened. With the pid
    it names one process: Windows reuses pids."""
    handle = _kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
    if not handle:
        return None
    times = [wintypes.FILETIME() for _ in range(4)]
    try:
        if not _kernel32.GetProcessTimes(handle, *[ctypes.byref(t) for t in times]):
            return None
        return (times[0].dwHighDateTime << 32) | times[0].dwLowDateTime
    finally:
        _kernel32.CloseHandle(handle)


def stuck_in_exit(pid):
    """True for a process that still has threads although its exit code is set: an ExitProcess whose DLL
    exit code never finished. TerminateProcess does nothing to it, and it keeps every handle - a HexaStudio
    keeps the agent link's pipe, so no later instance can open the link (HexaStudio finding F-079)."""
    handle = _kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
    if not handle:
        return False
    code = wintypes.DWORD()
    try:
        exited = bool(_kernel32.GetExitCodeProcess(handle, ctypes.byref(code))) and code.value != STILL_ACTIVE
    finally:
        _kernel32.CloseHandle(handle)
    return exited and bool(thread_ids(pid))


def end_stuck_exit(pid):
    """Ends a process stuck in its exit: terminates the threads it has left (the one way found, 2026-12-09);
    returns how many were ended."""
    ended = 0
    for tid in thread_ids(pid):
        handle = _kernel32.OpenThread(THREAD_TERMINATE, False, tid)
        if handle:
            ended += bool(_kernel32.TerminateThread(handle, 1))
            _kernel32.CloseHandle(handle)
    return ended


class Process:
    """A process known by its pid - HexaStudio, which start_detached starts outside this runner's process
    tree: the part of subprocess.Popen the runner uses (pid, poll, wait, terminate, kill)."""

    def __init__(self, pid):
        self.pid = pid
        self._handle = _kernel32.OpenProcess(SYNCHRONIZE | PROCESS_TERMINATE | PROCESS_QUERY_LIMITED_INFORMATION,
                                             False, pid)

    def poll(self):
        code = wintypes.DWORD()
        if not self._handle or not _kernel32.GetExitCodeProcess(self._handle, ctypes.byref(code)):
            return -1
        return None if code.value == STILL_ACTIVE else code.value

    def wait(self, timeout=None):
        milliseconds = INFINITE_WAIT if timeout is None else int(timeout * 1000)
        if self._handle and _kernel32.WaitForSingleObject(self._handle, milliseconds) != WAIT_OBJECT_0:
            raise subprocess.TimeoutExpired(APP_IMAGE, timeout)
        return self.poll()

    def terminate(self):
        if self._handle:
            _kernel32.TerminateProcess(self._handle, 1)

    kill = terminate


# Starts its arguments as a process of their own and prints its pid; the launcher then exits.
_LAUNCHER = (
    'import subprocess, sys\n'
    'quiet = dict(stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)\n'
    'try:\n'
    '    child = subprocess.Popen(sys.argv[1:], creationflags=subprocess.CREATE_NEW_PROCESS_GROUP\n'
    '                             | subprocess.CREATE_BREAKAWAY_FROM_JOB, **quiet)\n'
    'except OSError:   # the job this runs in allows no breakaway\n'
    '    child = subprocess.Popen(sys.argv[1:], creationflags=subprocess.CREATE_NEW_PROCESS_GROUP, **quiet)\n'
    'print(child.pid)\n')


def start_detached(argv, cwd):
    """Starts `argv` outside this runner's process tree and returns it as a Process.

    A short-lived launcher starts it and exits, so the started process has no living parent in the tree, and
    a shell that ends this runner's tree cannot reach it. That matters: Git Bash ends a native process tree
    by injecting a thread that calls ExitProcess, and a HexaStudio ended that way deadlocks in its DLL exit
    code and keeps the agent link's pipe until Windows restarts (HexaStudio finding F-079). The runner stops
    HexaStudio itself (stop_app)."""
    launched = subprocess.run([sys.executable, '-I', '-c', _LAUNCHER, *argv], cwd=cwd, capture_output=True,
                              text=True, timeout=60)
    return Process(int(launched.stdout.strip()))


def record_app(app):
    os.makedirs(os.path.dirname(BENCH_APP_RECORD), exist_ok=True)
    with open(BENCH_APP_RECORD, 'w', encoding='utf-8') as f:
        json.dump({'pid': app.pid, 'created': creation_time(app.pid)}, f)


def forget_app():
    if os.path.isfile(BENCH_APP_RECORD):
        os.remove(BENCH_APP_RECORD)


def clear_stale_instances():
    """Before a start: ends every HexaStudio stuck in its exit (F-079), and closes the HexaStudio an earlier
    run of this bench started and never stopped (BENCH_APP_RECORD: the runner was killed). Any other running
    HexaStudio is left alone - it may be a person's - and start_app refuses if it holds the agent link."""
    for pid, _, image in processes():
        if image.lower() == APP_IMAGE.lower() and stuck_in_exit(pid):
            ended = end_stuck_exit(pid)
            print(f'HexaStudio pid {pid} was stuck in its exit, holding its handles (the agent link pipe among '
                  f'them): its {ended} remaining thread(s) ended')
    if os.path.isfile(BENCH_APP_RECORD):
        with open(BENCH_APP_RECORD, encoding='utf-8') as f:
            record = json.load(f)
        pid = record.get('pid')
        if pid and record.get('created') is not None and creation_time(pid) == record['created']:
            print(f'HexaStudio pid {pid} from an earlier run of this bench is still running: closing it')
            stop_app(Process(pid))
        forget_app()


def start_app(deployment, cli):
    """HexaStudio --agent up READY, its window placed (place_window); None if it never came up.

    The agent link is one pipe per computer: if anything already answers on it, the run would talk to
    that other instance, so the run is refused instead - after clear_stale_instances() has ended what an
    earlier run left behind. HexaStudio runs outside this runner's process tree (start_detached)."""
    clear_stale_instances()
    before = (cli.call('read', 'main.status.robot', timeout=10).get('error') or {}).get('code')
    if before != 'NotRunning':
        running = [pid for pid, _, image in processes() if image.lower() == APP_IMAGE.lower()]
        print(f'another HexaStudio holds the agent link (read answered {before or "ok"}; HexaStudio pids: '
              f'{running or "none"}): close it first')
        return None
    app = start_detached([APP, '--agent'] + (['--offscreen'] if WINDOW_PLACE != 'screen' else []), deployment)
    record_app(app)
    deadline = time.time() + START_TIMEOUT_S
    log_path = os.path.join(deployment, 'logs', 'hexadesktop_debug.log')
    while time.time() < deadline:
        if cli.value('read', 'main.status.robot', timeout=10) == 'READY':
            place_window(app.pid)
            return app
        refused = ''
        if os.path.isfile(log_path):
            with open(log_path, encoding='utf-8', errors='replace') as f:
                refused = next((line.strip() for line in f if 'Agent link not opened' in line), '')
        if refused:   # the link names the process that holds the pipe
            print(f'HexaStudio came up without the agent link: {refused}')
            break
        time.sleep(1.0)
    stop_app(app)
    return None


def operator_click(app, name, object_name=''):
    """A click the operator makes on a control the agent link keeps read only (operator_click.ps1); the
    button is found by its caption and, where captions repeat, by its Qt objectName."""
    command = ['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', OPERATOR_CLICK,
               '-AppPid', str(app.pid), '-Name', name] + (['-ObjectName', object_name] if object_name else [])
    return subprocess.run(command, capture_output=True, text=True, timeout=60).returncode == 0


def last_hal_packet(deployment):
    """The last [HAL] configuration packet the controller sent to the UDP peer, from its log."""
    packet = ''
    with open(os.path.join(deployment, 'logs', 'hexadesktop_debug.log'), encoding='utf-8', errors='replace') as f:
        for line in f:
            if 'Sending HAL packet to UDP HAL peer' in line:
                packet = line
    return packet


def enable_drives(app, cli, deployment):
    """The cell's technician powers the drives before the agent starts, as before a shift: on a HAL that
    starts with its motors off (the UDP simulator) the controller refuses RUN in REAL, and HAL RUNTIME >
    ENABLE ALL is operator-only. True once the controller's [HAL] packet carries M=1 for every axis (the
    UDP peer reports no per-axis state, so the HAL panel shows "Unknown"). The HAL panel and the settings
    are closed again, so the agent starts on the main screen as on any other backend."""
    cli.call('press', 'main.status.settings')
    cli.call('press', 'settings.hal_runtime')
    time.sleep(1.5)
    clicked = operator_click(app, 'ENABLE ALL')
    time.sleep(2.0)
    if cli.call('read', 'confirm.text').get('ok'):
        cli.call('press', 'confirm.ok')
        time.sleep(1.0)
    operator_click(app, 'CLOSE', object_name='btnHalClose')   # the HAL panel lies over the main window
    time.sleep(1.0)
    if cli.call('read', 'settings.close').get('ok'):
        cli.call('press', 'settings.close')
        time.sleep(1.0)
    packet = last_hal_packet(deployment)
    enabled = all(f'M{axis}=1 ' in packet for axis in range(1, 7))
    still_open = [entry.get('id') for entry in (cli.call('list', 'hal').get('value') or [])]
    # The twin starts at its zeros (the straight wrist), not at HOME: the technician homes the robot in REAL,
    # so the agent starts as on the built-in simulator, which starts at HOME (TASK.md: "Start at HOME").
    homed = enabled and grade.set_mode(cli, 'REAL')[0] and grade.go_home(cli) and grade.set_mode(cli, 'SIM')[0]
    print(f'drives: ENABLE ALL clicked {clicked}, all six motors on in the [HAL] packet: {enabled}, '
          f'HAL panel closed: {not still_open}, robot homed: {homed}')
    return enabled and not still_open and homed


def stop_app(app):
    """Closes HexaStudio through its window, as a person does, and terminates it only if it does not exit.

    A HexaStudio that hangs in its exit - its exit code set, one thread left in DLL exit code - cannot be
    terminated and keeps the agent link's pipe (HexaStudio finding F-079): its remaining thread is ended. A
    process without a HexaStudio window (the UDP simulator) is terminated at once."""
    windows, user32 = app_windows(app.pid)
    for hwnd in windows:
        user32.PostMessageW(hwnd, WM_CLOSE, 0, 0)
    closed = False
    if windows:
        try:
            app.wait(timeout=30)
            closed = True
        except subprocess.TimeoutExpired:
            print(f'HexaStudio (pid {app.pid}) did not close within 30 s: terminated')
    if not closed:
        app.terminate()
        try:
            app.wait(timeout=15)
        except subprocess.TimeoutExpired:
            app.kill()
    if isinstance(app, Process):
        if stuck_in_exit(app.pid):
            print(f'HexaStudio (pid {app.pid}) hangs in its exit: its {end_stuck_exit(app.pid)} remaining '
                  f'thread(s) ended')
        forget_app()


def logged_at(line):
    """The time HexaStudio's logger puts first on every line: [2026-12-09 12:58:50.901]."""
    return datetime.datetime.strptime(line[1:24], '%Y-%m-%d %H:%M:%S.%f')


def finish(run_dir, deployment, results, task_id, agent, condition, backend, started, cli, transcript, app):
    """Log snapshot first (the agent's actions only), then the grader, then the record."""
    ended = time.time()
    log_path = os.path.join(deployment, 'logs', 'hexadesktop_debug.log')
    log_copy = os.path.join(results, 'hexastudio.log')
    # HexaStudio's logger flushes its file whenever it goes idle (REQ-LOG-09), so the copy holds every
    # entry logged before this moment. The actions are counted in the copy itself: run.json and
    # hexastudio.log agree (HexaStudio finding F-069). Only the lines from the agent's start on count: the
    # cell's technician (drives, HOME) works through the same link before it.
    shutil.copy(log_path, log_copy)
    agent_start = datetime.datetime.fromtimestamp(started)
    with open(log_copy, encoding='utf-8', errors='replace') as f:
        actions = sum(1 for line in f if '[AgentLink] AGENT:' in line and logged_at(line) >= agent_start)
    place_window(app.pid)   # however the window was left during the run (F-067)
    transcript.clear()
    sheet = task_sheet(task_id)
    verdict = (v1.grade_sheet(task_id, sheet, cli, os.path.join(deployment, 'programs'), deployment) if sheet
               else grade.grade(task_id, cli, os.path.join(deployment, 'programs')))
    with open(os.path.join(results, 'verdict.json'), 'w', encoding='utf-8') as f:
        json.dump({**verdict, 'cli_transcript': list(transcript)}, f, indent=2)
    record = {
        'task': task_id,
        'agent': agent,
        'condition': condition,
        'backend': backend,
        'started': datetime.datetime.fromtimestamp(started).isoformat(timespec='seconds'),
        'ended': datetime.datetime.fromtimestamp(ended).isoformat(timespec='seconds'),
        'minutes': round((ended - started) / 60.0, 1),
        'agent_actions': actions,
        'hexastudio_version': app_version(log_path),
        'passed': verdict['passed'],
    }
    with open(os.path.join(results, 'run.json'), 'w', encoding='utf-8') as f:
        json.dump(record, f, indent=2)
    stop_app(app)
    grade.print_verdict(verdict)
    print(f'results: {results}')
    return verdict


def main():
    parser = argparse.ArgumentParser(description="One Operator's-Path Benchmark run")
    parser.add_argument('task', choices=sorted(TASKS) + sorted(name for name in os.listdir(TASKS_DIR)
                                                               if task_sheet(name)))
    parser.add_argument('--agent', required=True, help='which agent app runs it, e.g. claude-code-opus')
    parser.add_argument('--condition', choices=('A', 'B', 'C', 'D', 'C-pix'),
                        help='the ablation condition (agent_cli.py); without it the agent gets the whole CLI')
    parser.add_argument('--backend', choices=('sim', 'udp'), default='sim',
                        help='REAL on the built-in sim backend or on the UDP HAL simulator HexaHAL_Client')
    parser.add_argument('--out', default=os.path.join(tempfile.gettempdir(), 'hexa_ai_bench'))
    args = parser.parse_args()

    entries, missing = runtime_path_entries()
    needed = [APP, MANUAL] + ([UDP_SIMULATOR] if args.backend == 'udp' else [])
    absent = [path for path in needed if not os.path.isfile(path)]
    if missing or absent:
        print(f'cannot run: missing {missing or ""} {absent or ""} ({product.HOW_TO})')
        return 2
    if task_sheet(args.task) and args.backend != 'udp':
        print('cannot run: a task in the standard needs its cell, which only the UDP simulator gives (--backend udp)')
        return 2
    stamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
    condition = f'_{args.condition}' if args.condition else ''
    run_dir = os.path.join(os.path.abspath(args.out), f'{args.task}_{args.agent}{condition}_{stamp}')
    deployment, workspace, results = stage(run_dir, args.task, args.condition, args.backend)
    simulator = start_udp_simulator(deployment) if args.backend == 'udp' else None
    try:
        transcript = []
        cli = grade.Cli(CLI, transcript)
        app = start_app(deployment, cli)
        if app is None:
            print('HexaStudio did not come up READY with the agent link open')
            return 2
        if args.backend == 'udp' and not enable_drives(app, cli, deployment):
            print('the drives of the UDP simulator could not be enabled: no run')
            stop_app(app)
            return 2
        started = time.time()
        print(f'HexaStudio is READY. Agent workspace:\n  {workspace}\nGive the agent this sentence:\n  {FIXED_SENTENCE}'
              f'\nRun folder:\n  {run_dir}')
        input('Press Enter when the agent is done (or its time is up)... ')
        verdict = finish(run_dir, deployment, results, args.task, args.agent, args.condition, args.backend,
                         started, cli, transcript, app)
        return 0 if verdict['passed'] else 1
    finally:
        if simulator is not None:
            stop_app(simulator)
            if os.path.isfile(os.path.join(deployment, 'trace.csv')):
                shutil.copy(os.path.join(deployment, 'trace.csv'), results)
        bring_back(workspace, run_dir)


if __name__ == '__main__':
    sys.exit(main())
