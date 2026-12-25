"""The runner's defence against a HexaStudio stuck in its exit (HexaStudio finding F-079), reproduced and checked.

A stand-in named HexaStudioDesktop.exe loads a DLL whose exit code waits for a thread that ExitProcess has
already killed (as a driver DLL can), and listens on a named pipe as the agent link does. The test ends it the
way Git Bash ends a native process (a thread injected at kernel32!ExitProcess), checks that it then hangs as
the real ones did - exit code set, one thread left, the pipe kept - and that
run_task.clear_stale_instances() ends it and frees the pipe. It also checks that run_task.start_detached()
leaves no living parent in the runner's tree.

  py -3 test_stale_instances.py      (gcc on PATH: the MinGW of the Qt install)

Exit code 0 = every check passed.
"""
import ctypes
import os
import shutil
import subprocess
import sys
import tempfile
import time
from ctypes import wintypes

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import run_task  # noqa: E402

DLL_SOURCE = r'''
#include <windows.h>
static HANDLE never_set;
BOOL WINAPI DllMain(HINSTANCE instance, DWORD reason, LPVOID reserved) {
    if (reason == DLL_PROCESS_ATTACH) {
        never_set = CreateEventW(NULL, TRUE, FALSE, NULL);
    } else if (reason == DLL_PROCESS_DETACH && reserved != NULL) {
        /* process exit: wait for a worker thread that ExitProcess has already killed */
        WaitForSingleObject(never_set, INFINITE);
    }
    return TRUE;
}
'''

HOST_SOURCE = r'''
#include <windows.h>
#include <stdio.h>
int wmain(int argc, wchar_t** argv) {
    if (argc < 3 || !LoadLibraryW(argv[1])) return 2;
    HANDLE pipe = CreateNamedPipeW(argv[2], PIPE_ACCESS_DUPLEX | FILE_FLAG_OVERLAPPED, PIPE_TYPE_BYTE,
                                   PIPE_UNLIMITED_INSTANCES, 4096, 4096, 0, NULL);
    if (pipe == INVALID_HANDLE_VALUE) return 3;
    OVERLAPPED listening = {0};
    listening.hEvent = CreateEventW(NULL, TRUE, FALSE, NULL);
    ConnectNamedPipe(pipe, &listening);   /* listening, as QLocalServer is */
    printf("ready\n");
    fflush(stdout);
    Sleep(INFINITE);
    return 0;
}
'''

PROCESS_ALL_FOR_THREAD = 0x0002 | 0x0400 | 0x0008 | 0x0020 | 0x0010   # create thread, query, VM op/write/read
failures = []


def check(name, ok, detail=''):
    print(f'  [{"OK" if ok else "FAIL"}] {name}' + (f' - {detail}' if detail and not ok else ''))
    if not ok:
        failures.append(name)


def pipe_exists(name):
    return name in os.listdir('\\\\.\\pipe\\')


def build(folder):
    gcc = shutil.which('gcc')
    if not gcc:
        sys.exit('gcc not found on PATH (add the MinGW bin folder of the Qt install)')
    dll = os.path.join(folder, 'hang_in_exit.dll')
    exe = os.path.join(folder, run_task.APP_IMAGE)
    for source, output, flags in ((DLL_SOURCE, dll, ['-shared']), (HOST_SOURCE, exe, ['-municode'])):
        src = output + '.c'
        with open(src, 'w', encoding='utf-8') as f:
            f.write(source)
        subprocess.run([gcc, *flags, '-O1', '-o', output, src], check=True)
    return exe, dll


def inject_exit_process(pid):
    """What Git Bash does to a native process it ends: a remote thread that runs ExitProcess."""
    kernel32 = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel32.OpenProcess.restype = wintypes.HANDLE
    kernel32.CreateRemoteThread.restype = wintypes.HANDLE
    kernel32.CreateRemoteThread.argtypes = [wintypes.HANDLE, ctypes.c_void_p, ctypes.c_size_t, ctypes.c_void_p,
                                            ctypes.c_void_p, wintypes.DWORD, ctypes.c_void_p]
    process = kernel32.OpenProcess(PROCESS_ALL_FOR_THREAD, False, pid)
    exit_process = ctypes.cast(kernel32.ExitProcess, ctypes.c_void_p).value   # same address in every process
    thread = kernel32.CreateRemoteThread(process, None, 0, exit_process, None, 0, None)
    kernel32.CloseHandle(thread)
    kernel32.CloseHandle(process)
    return bool(thread)


def main():
    folder = tempfile.mkdtemp(prefix='hexa_stuck_exit_')
    exe, dll = build(folder)
    pipe = f'HexaStudio.AgentLink.stuckexit.{os.getpid()}'

    print('A HexaStudio ended by an injected ExitProcess:')
    host = subprocess.Popen([exe, dll, '\\\\.\\pipe\\' + pipe], stdout=subprocess.PIPE, text=True)
    check('the stand-in is up and listens on its pipe', host.stdout.readline().strip() == 'ready' and pipe_exists(pipe))
    check('ExitProcess injected', inject_exit_process(host.pid))
    time.sleep(1.0)
    check('it hangs in its exit (exit code set, a thread left)', run_task.stuck_in_exit(host.pid))
    check('it keeps the pipe', pipe_exists(pipe))
    # The real ones (2026-12-09) also ignored TerminateProcess; this stand-in does not reproduce that part,
    # so the cleanup is checked on it as it hangs.

    print('clear_stale_instances():')
    run_task.clear_stale_instances()
    deadline = time.time() + 5.0
    while time.time() < deadline and (run_task.thread_ids(host.pid) or pipe_exists(pipe)):
        time.sleep(0.1)
    check('the stuck process has no thread left', not run_task.thread_ids(host.pid))
    check('the pipe is free again', not pipe_exists(pipe))

    print('start_detached():')
    sleeper = run_task.start_detached([sys.executable, '-c', 'import time; time.sleep(60)'], folder)
    parent = next((ppid for pid, ppid, _ in run_task.processes() if pid == sleeper.pid), None)
    living = {pid for pid, _, _ in run_task.processes()}
    check('it runs', sleeper.poll() is None)
    check('its parent is not this runner', parent is not None and parent != os.getpid(), f'parent {parent}')
    check('its parent is no longer alive', parent not in living, f'parent {parent} alive')
    sleeper.terminate()
    sleeper.wait(timeout=10)
    check('it stops on terminate()', sleeper.poll() is not None)

    host.kill()
    shutil.rmtree(folder, ignore_errors=True)   # the stand-in's files; the folder was made by this test
    print('ALL OK' if not failures else f'FAILED: {failures}')
    return 1 if failures else 0


if __name__ == '__main__':
    sys.exit(main())
