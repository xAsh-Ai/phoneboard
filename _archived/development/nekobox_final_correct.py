#!/usr/bin/env python3
"""
NekoBox SOCKS5 Profile Creation - FINAL CORRECT VERSION
Based on working test_profile_creation_step_by_step.py pattern
Key fixes:
1. SOCKS5 correct coordinates: (352, 909)
2. No clear_field() - just tap dialog center (540, 1000) then input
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

def adb_cmd(command):
    """Execute ADB command."""
    cmd = [ADB_PATH, "-s", DEVICE_ID, "shell"] + command.split()
    subprocess.run(cmd, capture_output=True)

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
    # Use single shell command with quotes - EXACT pattern from working test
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
    print("NekoBox SOCKS5 Profile - FINAL")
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

    # Step 2: Menu
    print("\n[2] Menu...")
    tap(1030, 117, wait=2)
    screenshot("02_menu.png")

    # Step 3: Add Server Config
    print("\n[3] Add Server Config...")
    tap(667, 211, wait=3)
    screenshot("03_options.png")

    # Step 4: Manual Input
    print("\n[4] Manual Input...")
    tap(681, 882, wait=3)
    screenshot("04_manual.png")

    # Step 5: SOCKS5 selection
    print("\n[5] SOCKS5...")
    # Don't click SOCKS field - it's already SOCKS5 by default
    # Just verify with screenshot
    screenshot("05_socks5.png")

    # Step 6: Server - WORKING PATTERN
    print("\n[6] Server...")
    tap(253, 821, wait=1.5)
    tap(540, 1000, wait=0.3)  # Dialog center - auto-selects field!
    input_text(SERVER_IP)
    time.sleep(0.5)
    tap(796, 1182, wait=1)  # OK - CORRECT coordinates
    screenshot("06_server.png")

    # Step 7: Port - WORKING PATTERN
    print("\n[7] Port...")
    tap(253, 955, wait=1.5)
    tap(540, 1000, wait=0.3)
    input_text(SERVER_PORT)
    time.sleep(0.5)
    tap(796, 1182, wait=1)  # OK - CORRECT coordinates
    screenshot("07_port.png")

    # Step 8: Username - WORKING PATTERN
    print("\n[8] Username...")
    tap(253, 1089, wait=1.5)
    tap(540, 1000, wait=0.3)
    input_text(USERNAME)
    time.sleep(0.5)
    tap(796, 1182, wait=1)  # OK - CORRECT coordinates
    screenshot("08_user.png")

    # Step 9: Password - WORKING PATTERN
    print("\n[9] Password...")
    tap(253, 1223, wait=1.5)
    tap(540, 1000, wait=0.3)
    input_text(PASSWORD)
    time.sleep(0.5)
    tap(796, 1182, wait=1)  # OK - CORRECT coordinates
    screenshot("09_pass.png")

    # Step 10: Save
    print("\n[10] Save...")
    tap(856, 182, wait=3)  # Apply
    screenshot("10_saved.png")

    print("\n" + "=" * 60)
    print("DONE!")
    print("=" * 60)

if __name__ == "__main__":
    main()