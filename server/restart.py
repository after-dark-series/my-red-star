"""Stop only this checkout's local API; scripts/server.sh starts its replacement."""
import fcntl
import os
from pathlib import Path
import shlex
import signal
import subprocess
import time


def listeners(port):
    result = subprocess.run(['lsof', '-nP', f'-iTCP:{port}', '-sTCP:LISTEN', '-t'],
                            capture_output=True, text=True)
    if result.returncode not in (0, 1) or (result.returncode == 1 and result.stderr.strip()):
        raise RuntimeError('Nelze zjistit proces na portu serveru: ' + result.stderr.strip())
    return sorted({int(line) for line in result.stdout.splitlines() if line.strip()})


def verify_owner(pid, root):
    result = subprocess.run(['ps', '-p', str(pid), '-o', 'uid=', '-o', 'command='],
                            capture_output=True, text=True, check=True)
    uid, command = result.stdout.strip().split(None, 1)
    args = shlex.split(command)
    cwd = subprocess.run(['lsof', '-a', '-p', str(pid), '-d', 'cwd', '-Fn'],
                         capture_output=True, text=True, check=True)
    directories = [Path(line[1:]).resolve() for line in cwd.stdout.splitlines() if line.startswith('n')]
    if int(uid) != os.getuid() or args[-2:] != ['-m', 'server'] or directories != [root]:
        raise RuntimeError(f'Port používá jiný proces nebo jiný repozitář (PID {pid}); nebyl ukončen.')


def stop_server(root, port, timeout=15):
    root = Path(root).resolve()
    if not 1 <= port <= 65535:
        raise ValueError('SERVER_PORT musí být 1 až 65535.')
    from render.cache import lock_path as cache_lock
    lock_path = cache_lock(root, 'planning.lock')
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    with lock_path.open('a') as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise RuntimeError('Probíhá generování nebo úprava XML; restart spusť po dokončení.') from None
        pids = listeners(port)
        for pid in pids:
            verify_owner(pid, root)
        for pid in pids:
            # Recheck immediately before signaling; never terminate another checkout.
            verify_owner(pid, root)
            os.kill(pid, signal.SIGTERM)
        deadline = time.monotonic() + timeout
        while listeners(port):
            if time.monotonic() >= deadline:
                raise RuntimeError('Server se ještě ukončuje; nový nebyl spuštěn. Zkus restart později.')
            time.sleep(0.1)
    print(f'Restart API na portu {port}.' if pids else f'API na portu {port} neběží; spouštím.', flush=True)


def main():
    try:
        stop_server(Path(__file__).resolve().parents[1], int(os.environ.get('SERVER_PORT', '8770')))
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
        raise SystemExit(f'ERROR: {exc}') from None


if __name__ == '__main__':
    main()
