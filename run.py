"""Set up and start HealthTrack locally (API and Streamlit app together).

Usage, from this folder:  python run.py                 (start with the current data)
                          python run.py --seed          (also load the demo patients)
                          python run.py --setup-google  (save Google login settings)
Press Ctrl+C to stop both servers.
"""

import argparse
import getpass
import os
import secrets
import signal
import socket
import subprocess
import sys
import time
import tomllib
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BACKEND = ROOT / "backend"
VENV_PYTHON = ROOT / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
API_PORT = 8000
APP_PORT = 8501
APP_URL = f"http://localhost:{APP_PORT}"
SECRETS_FILE = ROOT / ".streamlit" / "secrets.toml"
GOOGLE_REDIRECT_URI = f"http://localhost:{APP_PORT}/oauth2callback"


def setup_google() -> None:
    """Ask for the Google OAuth client and write .streamlit/secrets.toml (ignored by Git)."""
    print("Google login setup. Create an OAuth client of type 'Web application' in Google Cloud,")
    print(f"with this authorised redirect URI: {GOOGLE_REDIRECT_URI}  (see README, 'Google login').\n")
    client_id = input("Client ID: ").strip()
    if not client_id.endswith(".apps.googleusercontent.com"):
        sys.exit("A Google client ID ends with .apps.googleusercontent.com. Nothing was saved.")
    client_secret = getpass.getpass("Client secret (not shown while typing): ").strip()
    if not client_secret:
        sys.exit("The client secret is empty. Nothing was saved.")
    SECRETS_FILE.write_text(
        "[auth]\n"
        f'redirect_uri = "{GOOGLE_REDIRECT_URI}"\n'
        f'cookie_secret = "{secrets.token_urlsafe(32)}"\n'
        'expose_tokens = "id"\n\n'
        "[auth.google]\n"
        f'client_id = "{client_id}"\n'
        f'client_secret = "{client_secret}"\n'
        'server_metadata_url = "https://accounts.google.com/.well-known/openid-configuration"\n'
    )
    print(f"\nSaved to {SECRETS_FILE.relative_to(ROOT)}. Start the app with: python run.py")


def google_client_id() -> str:
    """The API needs the same client ID to check Google tokens; read it from the app's secrets."""
    if not SECRETS_FILE.exists():
        return ""
    with SECRETS_FILE.open("rb") as file:
        return tomllib.load(file).get("auth", {}).get("google", {}).get("client_id", "")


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


def start_server(command: list, cwd: Path, env: dict | None = None) -> subprocess.Popen:
    # A separate process group lets us stop the server and everything it started.
    if os.name == "nt":
        return subprocess.Popen(command, cwd=cwd, env=env, creationflags=subprocess.CREATE_NEW_PROCESS_GROUP)
    return subprocess.Popen(command, cwd=cwd, env=env, start_new_session=True)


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
    parser.add_argument("--setup-google", action="store_true", help="save Google login settings, then exit")
    args = parser.parse_args()
    if args.setup_google:
        setup_google()
        return

    check_requirements()
    try:
        install_dependencies(args.seed)
    except subprocess.CalledProcessError:
        sys.exit("\nSetup failed. The error is shown above.")

    client_id = google_client_id()
    api_env = {**os.environ, "GOOGLE_CLIENT_ID": client_id} if client_id else None
    print("Google login:", "on" if client_id else "off (run: python run.py --setup-google)")
    api = start_server([VENV_PYTHON, "-m", "uvicorn", "app.main:app", "--port", str(API_PORT)], BACKEND, api_env)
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
