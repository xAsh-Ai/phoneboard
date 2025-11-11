#!/usr/bin/env python3
"""
NekoBox SOCKS5 Profile Creation - FINAL WORKING VERSION
Fixed all issues:
1. SOCKS5 selection from dropdown
2. Proper server address input
3. Correct field ordering
"""

import subprocess
import time
from pathlib import Path

# Device configuration
DEVICE_ID = "988919484344525849"

# SOCKS proxy configuration
SERVER_IP = "211.254.24.43"
SERVER_PORT = "4020"
USERNAME = "nicegolf"
PASSWORD = "1234"

# ADB command wrapper
def adb_cmd(command, device_id=DEVICE_ID):
    """Execute ADB command with device ID."""
    adb_paths = [
        r"C:\Program Files\Laixi\tools\platform-tools\adb.exe",
        "adb"
    ]

    for adb in adb_paths:
        try:
            cmd = [adb, "-s", device_id] + command.split()
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
            return result.stdout
        except (subprocess.TimeoutExpired, FileNotFoundError):
            continue
    raise RuntimeError("ADB not found or command failed")

def tap(x, y, wait=3.0):
    """Tap at coordinates and wait."""
    print(f"[TAP] ({x}, {y})")
    adb_cmd(f"shell input tap {x} {y}")
    time.sleep(wait)

def input_text(text, wait=1.5):
    """Input text using ADB."""
    print(f"[INPUT] {text}")
    # Escape special characters
    escaped = text.replace(' ', '%s').replace('&', '\\&').replace('<', '\\<').replace('>', '\\>').replace('|', '\\|').replace(';', '\\;').replace('*', '\\*').replace('(', '\\(').replace(')', '\\)')
    adb_cmd(f"shell input text {escaped}")
    time.sleep(wait)

def clear_field():
    """Clear input field using multiple backspaces."""
    print("[CLEAR] Field")
    # Move to end and delete
    adb_cmd("shell input keyevent KEYCODE_MOVE_END")
    time.sleep(0.2)
    for _ in range(20):
        adb_cmd("shell input keyevent KEYCODE_DEL")
        time.sleep(0.01)

def screenshot(filename):
    """Take and save screenshot."""
    adb_cmd(f"shell screencap -p /sdcard/{filename}")
    adb_cmd(f"pull /sdcard/{filename} screenshots/{filename}")
    print(f"[SCREENSHOT] {filename}")

def main():
    print("=" * 60)
    print("NekoBox SOCKS5 Profile Creation - FINAL")
    print(f"Server: {SERVER_IP}:{SERVER_PORT}")
    print(f"Auth: {USERNAME}/{PASSWORD}")
    print("=" * 60)

    # Create screenshots directory
    Path("screenshots").mkdir(exist_ok=True)

    # Step 1: Start NekoBox
    print("\n[Step 1] Starting NekoBox...")
    adb_cmd("shell am start -n moe.nb4a/io.nekohasekai.sagernet.ui.MainActivity")
    time.sleep(5)
    screenshot("01_main.png")

    # Step 2: Open menu (rightmost button)
    print("\n[Step 2] Opening menu...")
    tap(1030, 117, wait=2)
    screenshot("02_menu.png")

    # Step 3: Click "Add Server Config" (添加服务器配置)
    print("\n[Step 3] Clicking 'Add Server Config'...")
    tap(667, 211, wait=3)
    screenshot("03_config_options.png")

    # Step 4: Select "Manual Input" (手动输入)
    print("\n[Step 4] Selecting 'Manual Input'...")
    tap(681, 882, wait=3)
    screenshot("04_manual_input.png")

    # Step 5: Select SOCKS protocol - This opens dropdown!
    print("\n[Step 5] Opening SOCKS dropdown...")
    tap(737, 363, wait=2)
    screenshot("05_socks_dropdown.png")

    # Step 5b: Select SOCKS5 from dropdown
    print("\n[Step 5b] Selecting SOCKS5...")
    tap(320, 875, wait=3)  # SOCKS5 position in dropdown
    screenshot("05b_socks5_selected.png")

    # Step 6: Enter server address
    print("\n[Step 6] Setting server address...")
    tap(253, 821, wait=2)  # Server field
    time.sleep(1)

    # Clear default value and input new
    clear_field()
    input_text(SERVER_IP)

    # Confirm
    tap(856, 947, wait=2)  # OK button
    screenshot("06_server_set.png")

    # Step 7: Enter port
    print("\n[Step 7] Setting port...")
    tap(253, 955, wait=2)  # Port field
    time.sleep(1)

    # Clear and input
    clear_field()
    input_text(SERVER_PORT)

    # Confirm
    tap(856, 947, wait=2)  # OK button
    screenshot("07_port_set.png")

    # Step 8: Enter username
    print("\n[Step 8] Setting username...")
    tap(253, 1089, wait=2)  # Username field
    time.sleep(1)

    # Input username (no clear needed as it's empty)
    input_text(USERNAME)

    # Confirm
    tap(856, 947, wait=2)  # OK button
    screenshot("08_username_set.png")

    # Step 9: Enter password
    print("\n[Step 9] Setting password...")
    tap(253, 1223, wait=2)  # Password field
    time.sleep(1)

    # Input password (no clear needed as it's empty)
    input_text(PASSWORD)

    # Confirm
    tap(856, 947, wait=2)  # OK button
    screenshot("09_password_set.png")

    # Step 10: Save profile
    print("\n[Step 10] Saving profile...")
    tap(856, 182, wait=3)  # Apply button (checkmark)
    screenshot("10_profile_saved.png")

    print("\n" + "=" * 60)
    print("Profile creation completed!")
    print("Check screenshots folder for verification")
    print("=" * 60)

if __name__ == "__main__":
    main()