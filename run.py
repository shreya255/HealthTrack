"""Set up and start HealthTrack locally (backend and frontend together).

Usage, from this folder:  python run.py          (start with the current data)
                          python run.py --seed   (also load the demo patients)
Press Ctrl+C to stop both servers.
"""

import argparse
import os
import shutil
import signal
import socket
import subprocess
import sys
import time
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BACKEND = ROOT / "backend"
FRONTEND = ROOT / "frontend"
VENV_PYTHON = BACKEND / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
BACKEND_PORT = 8000
FRONTEND_PORT = 5173
APP_URL = f"http://localhost:{FRONTEND_PORT}"


def run_step(command: list, cwd: Path) -> None:
    print(f"\n> {' '.join(str(part) for part in command)}")
    subprocess.run(command, cwd=cwd, check=True)


def port_in_use(port: int) -> bool:
    with socket.socket() as sock:
        return sock.connect_ex(("127.0.0.1", port)) == 0


def wait_for_port(port: int, timeout_seconds: int = 60) -> bool:
    deadline = time.time() + timeout_seconds
    while time.time() < deadline:
        if port_in_use(port):
            return True
        time.sleep(0.5)
    return False


def start_server(command: list, cwd: Path) -> subprocess.Popen:
    # A separate process group lets us stop the server and everything it started.
    if os.name == "nt":
        return subprocess.Popen(command, cwd=cwd, creationflags=subprocess.CREATE_NEW_PROCESS_GROUP)
    return subprocess.Popen(command, cwd=cwd, start_new_session=True)


def stop_server(process: subprocess.Popen) -> None:
    if process.poll() is not None:
        return
    if os.name == "nt":
        # npm runs Vite as a child process; /T stops the whole tree so port 5173 is freed.
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(process.pid)], capture_output=True)
    else:
        os.killpg(process.pid, signal.SIGTERM)
    process.wait(timeout=10)


def check_requirements() -> str:
    if sys.version_info < (3, 11):
        sys.exit("Python 3.11 or newer is required.")
    npm = shutil.which("npm")
    if npm is None:
        sys.exit("npm was not found. Install Node.js 20.19+ or 22.12+ and open a new terminal.")
    for port in (BACKEND_PORT, FRONTEND_PORT):
        if port_in_use(port):
            sys.exit(
                f"Port {port} is already in use, probably by an earlier HealthTrack window. "
                "Close that window (or press Ctrl+C in it) and run this again."
            )
    return npm


def install_dependencies(npm: str, seed: bool) -> None:
    if not VENV_PYTHON.exists():
        run_step([sys.executable, "-m", "venv", ".venv"], BACKEND)
    run_step(
        [VENV_PYTHON, "-m", "pip", "install", "--quiet", "--disable-pip-version-check", "-r", "requirements.txt"],
        BACKEND,
    )
    if seed:
        run_step([VENV_PYTHON, "seed.py"], BACKEND)
    if not (FRONTEND / "node_modules").exists():
        run_step([npm, "install"], FRONTEND)


def main() -> None:
    parser = argparse.ArgumentParser(description="Start the HealthTrack backend and frontend.")
    parser.add_argument("--seed", action="store_true", help="load fictional demo data for P001 and P002")
    parser.add_argument("--no-browser", action="store_true", help="do not open the browser")
    args = parser.parse_args()

    npm = check_requirements()
    try:
        install_dependencies(npm, args.seed)
    except subprocess.CalledProcessError:
        sys.exit("\nSetup failed. The error is shown above.")

    backend = start_server(
        [VENV_PYTHON, "-m", "uvicorn", "app.main:app", "--port", str(BACKEND_PORT)], BACKEND
    )
    frontend = start_server([npm, "run", "dev"], FRONTEND)
    try:
        if not (wait_for_port(BACKEND_PORT) and wait_for_port(FRONTEND_PORT)):
            sys.exit("A server did not start. Check the messages above.")
        print(f"\nHealthTrack is running at {APP_URL}  (press Ctrl+C to stop)\n")
        if not args.no_browser:
            webbrowser.open(APP_URL)
        while backend.poll() is None and frontend.poll() is None:
            time.sleep(1)
        print("\nA server stopped unexpectedly. Check the messages above.")
    except KeyboardInterrupt:
        print("\nStopping HealthTrack...")
    finally:
        stop_server(frontend)
        stop_server(backend)


if __name__ == "__main__":
    main()
