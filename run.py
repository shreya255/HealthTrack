"""Set up and start HealthTrack locally (API and Streamlit app together).

Usage, from this folder:  python run.py          (start with the current data)
                          python run.py --seed   (also load the demo patients)
Press Ctrl+C to stop both servers.
"""

import argparse
import os
import signal
import socket
import subprocess
import sys
import time
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BACKEND = ROOT / "backend"
VENV_PYTHON = ROOT / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
API_PORT = 8000
APP_PORT = 8501
APP_URL = f"http://localhost:{APP_PORT}"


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
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(process.pid)], capture_output=True)
    else:
        os.killpg(process.pid, signal.SIGTERM)
    process.wait(timeout=10)


def check_requirements() -> None:
    if sys.version_info < (3, 11):
        sys.exit("Python 3.11 or newer is required.")
    for port in (API_PORT, APP_PORT):
        if port_in_use(port):
            sys.exit(
                f"Port {port} is already in use, probably by an earlier HealthTrack window. "
                "Close that window (or press Ctrl+C in it) and run this again."
            )


def install_dependencies(seed: bool) -> None:
    if not VENV_PYTHON.exists():
        run_step([sys.executable, "-m", "venv", ".venv"], ROOT)
    run_step(
        [VENV_PYTHON, "-m", "pip", "install", "--quiet", "--disable-pip-version-check", "-r", "requirements.txt"],
        ROOT,
    )
    if seed:
        run_step([VENV_PYTHON, "seed.py"], BACKEND)


def main() -> None:
    parser = argparse.ArgumentParser(description="Start the HealthTrack API and Streamlit app.")
    parser.add_argument("--seed", action="store_true", help="load fictional demo data for P001 and P002")
    parser.add_argument("--no-browser", action="store_true", help="do not open the browser")
    args = parser.parse_args()

    check_requirements()
    try:
        install_dependencies(args.seed)
    except subprocess.CalledProcessError:
        sys.exit("\nSetup failed. The error is shown above.")

    api = start_server([VENV_PYTHON, "-m", "uvicorn", "app.main:app", "--port", str(API_PORT)], BACKEND)
    app = start_server(
        [VENV_PYTHON, "-m", "streamlit", "run", "frontend/streamlit_app.py", "--server.headless", "true"],
        ROOT,
    )
    try:
        if not (wait_for_port(API_PORT) and wait_for_port(APP_PORT)):
            sys.exit("A server did not start. Check the messages above.")
        print(f"\nHealthTrack is running at {APP_URL}  (press Ctrl+C to stop)\n")
        if not args.no_browser:
            webbrowser.open(APP_URL)
        warned_about_api = False
        # Keep the app running if the API stops, so it can show its connection
        # error and Retry button instead of disappearing.
        while app.poll() is None:
            if api.poll() is not None and not warned_about_api:
                print("\nThe API stopped. The app will show connection errors until HealthTrack is restarted.")
                warned_about_api = True
            time.sleep(1)
        print("\nThe Streamlit app stopped. Check the messages above.")
    except KeyboardInterrupt:
        print("\nStopping HealthTrack...")
    finally:
        stop_server(app)
        stop_server(api)


if __name__ == "__main__":
    main()
