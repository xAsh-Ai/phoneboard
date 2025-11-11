#!/usr/bin/env python3
"""
NekoBox SOCKS5 Profile Creation - CORRECT FLOW
Following EXACT pattern from test_profile_creation_step_by_step.py
Key differences from previous attempts:
1. Use Add Profile button directly (889, 136) - NOT menu path!
2. Select SOCKS from protocol list (822, 273)
3. Use exact coordinates and timing from successful test
"""

import subprocess
import time
from pathlib import Path

# Device configuration
DEVICE_ID = "988919484344525849"
ADB_PATH = r"C:\Program Files\Laixi\tools\platform-tools\adb.exe"

# SOCKS proxy configuration
SERVER_IP = "211.254.24.43"
SERVER_PORT = "4020"
USERNAME = "nicegolf"
PASSWORD = "1234"

def tap(x, y, wait=2.0):
    """Tap at coordinates."""
    print(f"[TAP] ({x}, {y})")
    subprocess.run([ADB_PATH, "-s", DEVICE_ID, "shell", "input", "tap", str(x), str(y)])
    time.sleep(wait)

def input_text(text):
    """Input text - EXACT method from successful test."""
    print(f"[INPUT] {text}")
    # Escape spaces only
    escaped = text.replace(' ', '%s')
    # Use shell command with quotes like successful test
    subprocess.run([ADB_PATH, "-s", DEVICE_ID, "shell", f'input text "{escaped}"'])
    time.sleep(0.5)

def screenshot(name):
    """Take screenshot."""
    subprocess.run([ADB_PATH, "-s", DEVICE_ID, "shell", "screencap", "-p", f"/sdcard/{name}"])
    subprocess.run([ADB_PATH, "-s", DEVICE_ID, "pull", f"/sdcard/{name}", f"screenshots/{name}"],
                   capture_output=True)
    print(f"[SCREENSHOT] {name}")

def main():
    print("=" * 60)
    print("NekoBox SOCKS5 Profile - CORRECT FLOW")
    print(f"Server: {SERVER_IP}:{SERVER_PORT}")
    print(f"Auth: {USERNAME}/{PASSWORD}")
    print("=" * 60)

    Path("screenshots").mkdir(exist_ok=True)

    # Step 1: Start NekoBox
    print("\n[1] Starting NekoBox...")
    subprocess.run([ADB_PATH, "-s", DEVICE_ID, "shell", "am", "start", "-n",
                    "moe.nb4a/io.nekohasekai.sagernet.ui.MainActivity"])
    time.sleep(5)
    screenshot("01_start.png")

    # Step 2: Add Profile button - CORRECT METHOD!
    print("\n[2] Add Profile button...")
    tap(889, 136, wait=2)  # From successful test
    screenshot("02_after_add.png")

    # Step 3: Select SOCKS - CORRECT METHOD!
    print("\n[3] Select SOCKS from list...")
    tap(822, 273, wait=2)  # From successful test
    screenshot("03_socks_selected.png")

    # Step 4: Server address
    print("\n[4] Server...")
    tap(253, 821, wait=1.5)
    tap(540, 1000, wait=0.3)  # Dialog center
    input_text(SERVER_IP)
    time.sleep(0.5)
    tap(796, 1182, wait=1)  # OK button from successful test
    screenshot("04_server.png")

    # Step 5: Port
    print("\n[5] Port...")
    tap(253, 955, wait=1.5)
    tap(540, 1000, wait=0.3)
    input_text(SERVER_PORT)
    time.sleep(0.5)
    tap(796, 1182, wait=1)
    screenshot("05_port.png")

    # Step 6: Apply
    print("\n[6] Apply...")
    tap(911, 136, wait=3)  # Apply button from successful test
    screenshot("06_saved.png")

    print("\n" + "=" * 60)
    print("COMPLETE!")
    print("=" * 60)

if __name__ == "__main__":
    main()
