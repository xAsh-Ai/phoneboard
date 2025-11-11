#!/usr/bin/env python3
"""
NekoBox SOCKS5 Profile Creation - Hybrid Solution
Combines UI navigation with specific fixes for:
1. SOCKS5 selection from dropdown
2. Proper text input method from successful tests
"""

import subprocess
import time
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

class NekoBoxAutomation:
    def __init__(self, device_id=DEVICE_ID):
        self.device_id = device_id
        self.adb_path = self._find_adb()

    def _find_adb(self):
        """Find ADB executable path."""
        adb_paths = [
            r"C:\Program Files\Laixi\tools\platform-tools\adb.exe",
            "adb"
        ]
        for adb in adb_paths:
            try:
                result = subprocess.run([adb, "devices"], capture_output=True, timeout=2)
                if result.returncode == 0:
                    return adb
            except:
                continue
        raise RuntimeError("ADB not found")

    def adb_cmd(self, command):
        """Execute ADB command."""
        cmd = [self.adb_path, "-s", self.device_id] + command.split()
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
        return result.stdout

    def tap(self, x, y, wait=2.0):
        """Tap at coordinates."""
        print(f"[TAP] ({x}, {y})")
        self.adb_cmd(f"shell input tap {x} {y}")
        time.sleep(wait)

    def input_text(self, text):
        """Input text - direct method that works."""
        print(f"[INPUT] {text}")
        escaped = text.replace(' ', '%s').replace('&', '\\&')
        self.adb_cmd(f"shell input text {escaped}")
        time.sleep(1)

    def clear_and_input(self, text):
        """Clear field and input new text - proven working method."""
        # Multiple backspaces to clear
        print("[CLEAR] Using backspaces")
        for _ in range(30):
            self.adb_cmd("shell input keyevent KEYCODE_DEL")
            time.sleep(0.01)

        # Input new text
        self.input_text(text)

    def screenshot(self, name):
        """Take screenshot."""
        self.adb_cmd(f"shell screencap -p /sdcard/{name}")
        self.adb_cmd(f"pull /sdcard/{name} screenshots/{name}")
        print(f"[SCREENSHOT] {name}")

    def dump_ui(self):
        """Dump UI hierarchy."""
        self.adb_cmd("shell uiautomator dump /sdcard/window_dump.xml")
        time.sleep(0.5)
        self.adb_cmd("pull /sdcard/window_dump.xml dump.xml")

        tree = ET.parse('dump.xml')
        return tree.getroot()

    def find_element_coords(self, root, text=None, resource_id=None):
        """Find element and return center coordinates."""
        for elem in root.iter():
            match = False

            if text and elem.get('text') == text:
                match = True
            elif resource_id and elem.get('resource-id') == resource_id:
                match = True

            if match:
                bounds = elem.get('bounds')
                if bounds:
                    m = re.match(r'\[(\d+),(\d+)\]\[(\d+),(\d+)\]', bounds)
                    if m:
                        x1, y1, x2, y2 = map(int, m.groups())
                        cx, cy = (x1 + x2) // 2, (y1 + y2) // 2
                        print(f"[FOUND] Element at ({cx}, {cy})")
                        return cx, cy
        return None

    def create_profile(self):
        """Main automation flow."""
        print("=" * 60)
        print("NekoBox SOCKS5 Profile Creation")
        print(f"Target: {SERVER_IP}:{SERVER_PORT}")
        print("=" * 60)

        # Create screenshots directory
        Path("screenshots").mkdir(exist_ok=True)

        # Step 1: Start NekoBox
        print("\n[1] Starting NekoBox...")
        self.adb_cmd("shell am start -n moe.nb4a/io.nekohasekai.sagernet.ui.MainActivity")
        time.sleep(5)
        self.screenshot("01_start.png")

        # Step 2: Open menu
        print("\n[2] Opening menu...")
        self.tap(1030, 117, wait=2)
        self.screenshot("02_menu.png")

        # Step 3: Add server config
        print("\n[3] Add Server Config...")
        self.tap(667, 211, wait=3)
        self.screenshot("03_options.png")

        # Step 4: Manual input
        print("\n[4] Manual Input...")
        self.tap(681, 882, wait=3)
        self.screenshot("04_manual.png")

        # Step 5: Select SOCKS - Opens dropdown
        print("\n[5] Opening SOCKS dropdown...")
        self.tap(737, 363, wait=2)
        self.screenshot("05_dropdown.png")

        # Step 5b: Click SOCKS5 in dropdown
        print("\n[5b] Selecting SOCKS5...")
        # Based on dropdown layout: SOCKS4, SOCKS4A, SOCKS5
        self.tap(340, 875, wait=3)  # SOCKS5 position
        self.screenshot("05b_socks5.png")

        # Step 6: Server address - CRITICAL FIX
        print("\n[6] Server address...")
        self.tap(253, 821, wait=2)
        time.sleep(1)

        # Use the working pattern: tap center then input
        self.tap(540, 772, wait=1)  # EditText position from UI dump
        self.clear_and_input(SERVER_IP)

        # Confirm
        self.tap(856, 947, wait=2)
        self.screenshot("06_server.png")

        # Step 7: Port
        print("\n[7] Port...")
        self.tap(253, 955, wait=2)
        time.sleep(1)

        self.tap(540, 772, wait=1)
        self.clear_and_input(SERVER_PORT)

        self.tap(856, 947, wait=2)
        self.screenshot("07_port.png")

        # Step 8: Username
        print("\n[8] Username...")
        self.tap(253, 1089, wait=2)
        time.sleep(1)

        self.tap(540, 772, wait=1)
        self.input_text(USERNAME)  # No clear needed

        self.tap(856, 947, wait=2)
        self.screenshot("08_user.png")

        # Step 9: Password
        print("\n[9] Password...")
        self.tap(253, 1223, wait=2)
        time.sleep(1)

        self.tap(540, 772, wait=1)
        self.input_text(PASSWORD)  # No clear needed

        self.tap(856, 947, wait=2)
        self.screenshot("09_pass.png")

        # Step 10: Save
        print("\n[10] Saving...")
        self.tap(856, 182, wait=3)
        self.screenshot("10_saved.png")

        print("\n" + "=" * 60)
        print("COMPLETE - Check screenshots")
        print("=" * 60)

if __name__ == "__main__":
    automation = NekoBoxAutomation()
    automation.create_profile()