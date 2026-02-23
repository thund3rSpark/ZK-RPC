#!/usr/bin/env python3
"""
Safe dependency installer for ZK-RPC Hybrid (Python edition).

Usage:
    python scripts/install.py

This script:
  - Detects / creates a virtual environment (if not already active)
  - Installs dependencies from requirements.txt
  - Prints next steps for running the server and visualizer
"""

import os
import sys
import subprocess
import venv
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
VENV_DIR = ROOT / "venv"
REQUIREMENTS_FILE = ROOT / "requirements.txt"


def in_venv() -> bool:
    """Return True if running inside a virtual environment."""
    return sys.prefix != getattr(sys, "base_prefix", sys.prefix)


def create_venv():
    """Create a virtual environment in ./venv if it does not exist."""
    if VENV_DIR.exists():
        print(f"✅ Virtual environment already exists at {VENV_DIR}")
        return

    print(f"📦 Creating virtual environment at {VENV_DIR} ...")
    builder = venv.EnvBuilder(with_pip=True)
    builder.create(str(VENV_DIR))
    print("✅ Virtual environment created.")


def get_venv_python() -> str:
    """Return the path to the Python executable inside the venv."""
    if os.name == "nt":
        return str(VENV_DIR / "Scripts" / "python.exe")
    return str(VENV_DIR / "bin" / "python")


def install_requirements(python_exe: str):
    """Install dependencies using the given python executable."""
    if not REQUIREMENTS_FILE.exists():
        print(f"❌ requirements.txt not found at {REQUIREMENTS_FILE}")
        sys.exit(1)

    print("📥 Installing dependencies from requirements.txt ...")
    cmd = [python_exe, "-m", "pip", "install", "--upgrade", "pip"]
    subprocess.check_call(cmd)

    cmd = [python_exe, "-m", "pip", "install", "-r", str(REQUIREMENTS_FILE)]
    subprocess.check_call(cmd)
    print("✅ Dependencies installed.")


def main():
    print("🔐 ZK-RPC Hybrid - Installer")
    print("=" * 40)

    # If already in a venv, just use current interpreter
    if in_venv():
        python_exe = sys.executable
        print("📦 Using existing virtual environment.")
    else:
        create_venv()
        python_exe = get_venv_python()
        print(f"📦 Using virtual environment at {VENV_DIR}")

    install_requirements(python_exe)

    print("\n🎉 Setup complete!")
    print("\nNext steps:")
    print("  1) Activate the virtual environment:")
    if os.name == "nt":
        print("       venv\\Scripts\\activate")
    else:
        print("       source venv/bin/activate")
    print("  2) Start the server:")
    print("       python run_server.py")
    print("  3) In another terminal, start the visualizer:")
    print("       python frontend/zk_visualizer.py")
    print("\nOptional: set up the Nym mixnet client:")
    print("       python setup_nym.py")


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as e:
        print(f"❌ Command failed with exit code {e.returncode}")
        sys.exit(e.returncode)


