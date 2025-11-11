"""
Complete NekoBox SOCKS5 Profile Creation
Step-by-step with proper field handling
"""

import subprocess
import time
import xml.etree.ElementTree as ET
from pathlib import Path
import re


class NekoBoxProfileCreator:
    """Complete NekoBox profile creator"""

    def __init__(self, device_id):
        self.device_id = device_id
        self.adb_path = r"C:\Program Files\Laixi\tools\platform-tools\adb.exe"

    def run_adb(self, command):
        """Run ADB command"""
        cmd = [self.adb_path, '-s', self.device_id] + command.split()
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        return result

    def tap(self, x, y):
        """Tap coordinates"""
        self.run_adb(f'shell input tap {x} {y}')
        time.sleep(0.8)
        print(f"    Tapped: ({x}, {y})")

    def input_text(self, text):
        """Input text"""
        escaped = text.replace(' ', '%s')
        self.run_adb(f'shell input text "{escaped}"')
        time.sleep(0.5)
        print(f"    Input: {text}")

    def clear_field(self):
        """Clear current field"""
        # Select all and delete
        self.run_adb('shell input keyevent KEYCODE_A')
        time.sleep(0.1)
        # Hold shift and press A for select all
        for _ in range(20):
            self.run_adb('shell input keyevent KEYCODE_DEL')
            time.sleep(0.05)
        time.sleep(0.3)

    def dump_ui(self):
        """Dump UI and return root"""
        self.run_adb('shell uiautomator dump /sdcard/window_dump.xml')
        time.sleep(0.5)

        temp_file = Path('./temp_ui.xml')
        result = subprocess.run(
            [self.adb_path, '-s', self.device_id, 'pull', '/sdcard/window_dump.xml', str(temp_file)],
            capture_output=True,
            text=True,
            timeout=10
        )

        if temp_file.exists():
            tree = ET.parse(temp_file)
            root = tree.getroot()
            temp_file.unlink()
            return root
        return None

    def find_and_tap_text(self, ui_root, text):
        """Find by text and tap"""
        elements = ui_root.findall(f".//node[@text='{text}']")
        if elements:
            bounds_str = elements[0].get('bounds', '')
            coords = self.parse_bounds(bounds_str)
            if coords:
                self.tap(*coords)
                return True
        return False

    def find_and_tap_content_desc(self, ui_root, desc):
        """Find by content-desc and tap"""
        elements = ui_root.findall(f".//node[@content-desc='{desc}']")
        if elements:
            bounds_str = elements[0].get('bounds', '')
            coords = self.parse_bounds(bounds_str)
            if coords:
                self.tap(*coords)
                return True
        return False

    def parse_bounds(self, bounds_str):
        """Parse bounds to center point"""
        match = re.match(r'\[(\d+),(\d+)\]\[(\d+),(\d+)\]', bounds_str)
        if match:
            x1, y1, x2, y2 = map(int, match.groups())
            return ((x1 + x2) // 2, (y1 + y2) // 2)
        return None

    def create_profile(self, server, port, username, password):
        """Create SOCKS5 profile"""
        print("\n" + "=" * 70)
        print("NekoBox SOCKS5 Profile Creation - Complete")
        print("=" * 70)
        print(f"Device: {self.device_id}")
        print(f"Server: {server}:{port}")
        print(f"Username: {username}")
        print()

        # Step 1: Launch NekoBox
        print("[1/9] Launching NekoBox...")
        self.run_adb('shell am start -n moe.nb4a/io.nekohasekai.sagernet.ui.MainActivity')
        time.sleep(3)

        # Step 2: Click menu
        print("[2/9] Opening menu...")
        ui = self.dump_ui()
        if ui and self.find_and_tap_content_desc(ui, "옵션 더보기"):
            time.sleep(1.5)
        else:
            print("  [ERROR] Menu not found")
            return False

        # Step 3: Click Add Profile
        print("[3/9] Clicking 'Add Profile'...")
        ui = self.dump_ui()
        if ui and self.find_and_tap_text(ui, "Add Profile"):
            time.sleep(1.5)
        else:
            print("  [ERROR] Add Profile not found")
            return False

        # Step 4: Click Manual Settings
        print("[4/9] Clicking 'Manual Settings'...")
        ui = self.dump_ui()
        if ui and self.find_and_tap_text(ui, "Manual Settings"):
            time.sleep(2)
        else:
            print("  [ERROR] Manual Settings not found")
            return False

        # Step 5: Select SOCKS
        print("[5/9] Selecting SOCKS...")
        ui = self.dump_ui()
        if ui and self.find_and_tap_text(ui, "SOCKS"):
            time.sleep(2)
        else:
            print("  [ERROR] SOCKS not found")
            return False

        # Step 6: Fill Server
        print("[6/9] Filling server address...")
        ui = self.dump_ui()
        if ui and self.find_and_tap_text(ui, "Server"):
            time.sleep(0.5)
            self.clear_field()
            self.input_text(server)
            time.sleep(1)
        else:
            print("  [ERROR] Server field not found")
            return False

        # Step 7: Fill Port
        print("[7/9] Filling port...")
        ui = self.dump_ui()
        if ui and self.find_and_tap_text(ui, "Remote Port"):
            time.sleep(0.5)
            self.clear_field()
            self.input_text(str(port))
            time.sleep(1)
        else:
            print("  [ERROR] Port field not found")
            return False

        # Step 8: Fill Username
        print("[8/9] Filling username...")
        ui = self.dump_ui()
        if ui and self.find_and_tap_text(ui, "Username (Optional)"):
            time.sleep(0.5)
            self.input_text(username)
            time.sleep(1)

        # Scroll down to reveal password
        print("  Scrolling to password field...")
        self.run_adb('shell input swipe 540 1200 540 600')
        time.sleep(1)

        # Fill Password
        ui = self.dump_ui()
        if ui:
            all_nodes = ui.findall(".//node[@text]")
            for node in all_nodes:
                text = node.get('text', '')
                if 'Password' in text:
                    bounds_str = node.get('bounds', '')
                    coords = self.parse_bounds(bounds_str)
                    if coords:
                        print("  Filling password...")
                        self.tap(*coords)
                        time.sleep(0.5)
                        self.input_text(password)
                        time.sleep(1)
                        break

        # Step 9: Save profile
        print("[9/9] Saving profile...")
        # Click checkmark button (top right)
        self.tap(730, 138)
        time.sleep(3)

        print("\n" + "=" * 70)
        print("[SUCCESS] Profile creation completed!")
        print("=" * 70)
        return True


def main():
    """Main function"""
    device_id = "988b19394652323039"

    # Profile details
    server = "211.254.24.43"
    port = 4020
    username = "nicegolf"
    password = "1234"

    creator = NekoBoxProfileCreator(device_id)

    try:
        success = creator.create_profile(server, port, username, password)

        if success:
            print("\nVerifying profile in main screen...")
            time.sleep(2)

            # Take screenshot
            creator.run_adb('shell screencap /sdcard/profile_created.png')
            time.sleep(0.5)

            subprocess.run(
                [creator.adb_path, '-s', device_id, 'pull', '/sdcard/profile_created.png', 'screenshots/profile_created.png'],
                capture_output=True,
                timeout=10
            )

            print("Screenshot saved: screenshots/profile_created.png")

        return success
    except Exception as e:
        print(f"\n[ERROR] Exception: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    import sys
    success = main()
    sys.exit(0 if success else 1)
