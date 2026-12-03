#!/usr/bin/env python3
"""Cross-platform helper to create a venv, install requirements, and launch the app.

Usage:
    python setup_and_run.py [--host HOST] [--port PORT] [--no-debug]

This script avoids requiring shell activation by invoking the venv's python directly,
so it works the same on Windows, macOS and Linux.
"""
import sys
import subprocess
from pathlib import Path
import os

ROOT = Path(__file__).parent
VENV_DIR = ROOT / "venv"


def run(cmd, **kwargs):
    print("Running:", " ".join(cmd))
    subprocess.check_call(cmd, **kwargs)


def venv_python():
    if os.name == "nt":
        return str(VENV_DIR / "Scripts" / "python.exe")
    return str(VENV_DIR / "bin" / "python")


def ensure_venv():
    if not VENV_DIR.exists():
        print("Creating virtual environment in ./venv")
        run([sys.executable, "-m", "venv", str(VENV_DIR)])
    else:
        print("Using existing virtual environment in ./venv")


def install_requirements():
    vp = venv_python()
    run([vp, "-m", "pip", "install", "--upgrade", "pip"])
    run([vp, "-m", "pip", "install", "-r", "requirements.txt"])


def run_app(args):
    vp = venv_python()
    cmd = [vp, str(ROOT / "start.py")] + args
    print("Starting app with:", " ".join(cmd))
    run(cmd)


def main():
    args = sys.argv[1:]
    ensure_venv()
    install_requirements()
    run_app(args)


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as e:
        print("Command failed:", e)
        sys.exit(e.returncode)
