#!/usr/bin/env python3
"""
NekoBox SOCKS Profile Creation - FIXED VERSION
Fixed: Correct field selection for username and password
"""

import subprocess
import time
import os
from pathlib import Path
import xml.etree.ElementTree as ET
import re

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
    for _ in range(50):
        adb_cmd("shell input keyevent KEYCODE_DEL")
        time.sleep(0.01)

def dump_ui():
    """Dump and parse UI hierarchy."""
    # Dump UI
    adb_cmd("shell uiautomator dump /sdcard/window_dump.xml")
    time.sleep(0.5)

    # Pull XML file
    adb_cmd("pull /sdcard/window_dump.xml debug_ui.xml")

    # Parse XML
    tree = ET.parse('debug_ui.xml')
    return tree.getroot()

def find_by_text(root, text):
    """Find element by text content."""
    for elem in root.iter():
        if elem.get('text') == text:
            bounds = elem.get('bounds')
            if bounds:
                # Parse bounds [x1,y1][x2,y2]
                m = re.match(r'\[(\d+),(\d+)\]\[(\d+),(\d+)\]', bounds)
                if m:
                    x1, y1, x2, y2 = map(int, m.groups())
                    cx, cy = (x1 + x2) // 2, (y1 + y2) // 2
                    print(f"[FOUND] '{text}' at ({cx}, {cy})")
                    return cx, cy
    return None

def find_by_partial_text(root, partial):
    """Find element by partial text match."""
    for elem in root.iter():
        text = elem.get('text', '')
        if partial in text:
            bounds = elem.get('bounds')
            if bounds:
                m = re.match(r'\[(\d+),(\d+)\]\[(\d+),(\d+)\]', bounds)
                if m:
                    x1, y1, x2, y2 = map(int, m.groups())
                    cx, cy = (x1 + x2) // 2, (y1 + y2) // 2
                    try:
                        print(f"[FOUND] Text containing '{partial}' at ({cx}, {cy})")
                    except:
                        print(f"[FOUND] Text at ({cx}, {cy})")
                    return cx, cy
    return None

def screenshot(filename):
    """Take and save screenshot."""
    adb_cmd(f"shell screencap -p /sdcard/{filename}")
    adb_cmd(f"pull /sdcard/{filename} screenshots/{filename}")
    print(f"[SCREENSHOT] {filename}")

def main():
    print("=" * 60)
    print("NekoBox SOCKS Profile Creation - FIXED")
    print(f"Server: {SERVER_IP}:{SERVER_PORT}")
    print(f"Auth: {USERNAME}")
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

    # Step 3: Click "Add Server Config"
    print("\n[Step 3] Clicking 'Add Server Config'...")
    root = dump_ui()

    # Try to find the menu item
    coords = find_by_partial_text(root, "服务器")  # "Server" in Chinese
    if not coords:
        # Fallback coordinates from working example
        coords = (667, 211)
        print(f"[FALLBACK] Using known coordinates: {coords}")

    tap(coords[0], coords[1], wait=3)
    screenshot("03_config_options.png")

    # Step 4: Select "Manual Input"
    print("\n[Step 4] Selecting 'Manual Input'...")
    root = dump_ui()

    coords = find_by_partial_text(root, "手动")  # "Manual" in Chinese
    if not coords:
        coords = (681, 882)
        print(f"[FALLBACK] Using known coordinates: {coords}")

    tap(coords[0], coords[1], wait=3)
    screenshot("04_manual_input.png")

    # Step 5: Select SOCKS protocol
    print("\n[Step 5] Selecting SOCKS protocol...")
    root = dump_ui()

    coords = find_by_text(root, "SOCKS")
    if not coords:
        coords = (737, 363)
        print(f"[FALLBACK] Using known coordinates: {coords}")

    tap(coords[0], coords[1], wait=3)
    screenshot("05_socks_selected.png")

    # Step 6: Enter server address
    print("\n[Step 6] Setting server address...")
    tap(253, 821, wait=2)  # Server field

    # Wait for dialog
    time.sleep(1)

    # Clear and input - use working pattern from test_profile_creation_step_by_step.py
    tap(540, 1000, wait=1)  # Tap center of dialog
    input_text(SERVER_IP)

    # Confirm
    tap(856, 947, wait=2)  # OK button
    screenshot("06_server_set.png")

    # Step 7: Enter port
    print("\n[Step 7] Setting port...")
    tap(253, 955, wait=2)  # Port field

    # Wait for dialog
    time.sleep(1)

    # Clear and input
    tap(540, 1000, wait=1)  # Tap center of dialog
    clear_field()
    input_text(SERVER_PORT)

    # Confirm
    tap(856, 947, wait=2)  # OK button
    screenshot("07_port_set.png")

    # Step 8: Enter username
    print("\n[Step 8] Setting username...")
    tap(253, 1089, wait=2)  # Username field (corrected Y coordinate)

    # Wait for dialog
    time.sleep(1)

    # Input username (no clear needed as it's empty)
    tap(540, 1000, wait=1)  # Tap center of dialog
    input_text(USERNAME)

    # Confirm
    tap(856, 947, wait=2)  # OK button
    screenshot("08_username_set.png")

    # Step 9: Enter password
    print("\n[Step 9] Setting password...")
    tap(253, 1223, wait=2)  # Password field (corrected Y coordinate)

    # Wait for dialog
    time.sleep(1)

    # Input password (no clear needed as it's empty)
    tap(540, 1000, wait=1)  # Tap center of dialog
    input_text(PASSWORD)

    # Confirm
    tap(856, 947, wait=2)  # OK button
    screenshot("09_password_set.png")

    # Step 10: Save profile
    print("\n[Step 10] Saving profile...")
    tap(856, 182, wait=3)  # Apply button (checkmark)
    screenshot("10_profile_saved.png")

    print("\n" + "=" * 60)
    print("✅ Profile creation completed!")
    print("=" * 60)

if __name__ == "__main__":
    main()