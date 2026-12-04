"""Ensure this checkout's API is running as a detached background process."""
import argparse
import fcntl
import os
from pathlib import Path
import subprocess
import sys
import time

from render.cache import lock_path
from . import restart


def start_server(root, port, *, force_restart=False, timeout=15):
    """Return the new child handle, or None when our server already listens."""
    root = Path(root).resolve()
    if not 1 <= port <= 65535:
        raise ValueError('SERVER_PORT musí být 1 až 65535.')
    # Serialize discovery, optional shutdown and readiness, including concurrent make calls.
    with lock_path(root, 'server.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if force_restart:
            restart.stop_server(root, port, timeout=timeout)
        else:
            pids = restart.listeners(port)
            for pid in pids:
                restart.verify_owner(pid, root)
            if pids:
                print(f'API už běží: http://127.0.0.1:{port} (PID {pids[0]}).', flush=True)
                return None

        log_path = root / 'cache' / 'server' / f'server-{port}.log'
        log_path.parent.mkdir(parents=True, exist_ok=True)
        with log_path.open('ab') as log:
            process = subprocess.Popen(
                [sys.executable, '-m', 'server'], cwd=root,
                env={**os.environ, 'SERVER_PORT': str(port)},
                stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT,
                start_new_session=True,
            )
        try:
            deadline = time.monotonic() + timeout
            while True:
                code = process.poll()
                if code is not None:
                    raise RuntimeError(f'Server se nespustil (exit {code}). Log: {log_path}')
                pids = restart.listeners(port)
                for pid in pids:
                    restart.verify_owner(pid, root)
                if process.pid in pids:
                    print(f'API běží na pozadí: http://127.0.0.1:{port} (PID {process.pid}).\n'
                          f'Log: {log_path}', flush=True)
                    return process
                if pids:
                    raise RuntimeError('Port mezitím obsadila jiná instance; nový server nebyl ponechán.')
                if time.monotonic() >= deadline:
                    raise RuntimeError(f'Server se nespustil do {timeout:g} s. Log: {log_path}')
                time.sleep(0.1)
        except BaseException:
            # Clean up only the child we just created, never a port's unrelated listener.
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()
            raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', nargs='?', choices=('start', 'restart'), default='start')
    args = parser.parse_args()
    try:
        start_server(Path(__file__).resolve().parents[1],
                     int(os.environ.get('SERVER_PORT', '8770')),
                     force_restart=args.action == 'restart')
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
        raise SystemExit(f'ERROR: {exc}') from None


if __name__ == '__main__':
    main()
