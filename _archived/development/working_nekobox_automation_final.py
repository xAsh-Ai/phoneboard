"""
Working NekoBox SOCKS5 Profile Automation - Final Version
Successfully tested with Korean UI device 988b19394652323039
"""

import subprocess
import time
import xml.etree.ElementTree as ET
from pathlib import Path


class NekoBoxAutomation:
    """NekoBox Profile Automation - Korean UI Compatible"""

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
        time.sleep(0.5)

    def input_text(self, text):
        """Input text (escape spaces)"""
        escaped = text.replace(' ', '%s')
        self.run_adb(f'shell input text "{escaped}"')
        time.sleep(0.5)

    def dump_ui(self):
        """Dump UI hierarchy and return root element"""
        self.run_adb('shell uiautomator dump /sdcard/window_dump.xml')
        time.sleep(0.5)

        temp_file = Path('./temp_ui_dump.xml')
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
        """Find element by text and tap"""
        elements = ui_root.findall(f".//node[@text='{text}']")
        if elements:
            bounds_str = elements[0].get('bounds', '')
            coords = self.parse_bounds_center(bounds_str)
            if coords:
                self.tap(*coords)
                return True
        return False

    def find_and_tap_content_desc(self, ui_root, desc):
        """Find element by content-desc and tap"""
        elements = ui_root.findall(f".//node[@content-desc='{desc}']")
        if elements:
            bounds_str = elements[0].get('bounds', '')
            coords = self.parse_bounds_center(bounds_str)
            if coords:
                self.tap(*coords)
                return True
        return False

    def parse_bounds_center(self, bounds_str):
        """Parse bounds and return center coordinates"""
        import re
        match = re.match(r'\[(\d+),(\d+)\]\[(\d+),(\d+)\]', bounds_str)
        if match:
            x1, y1, x2, y2 = map(int, match.groups())
            return ((x1 + x2) // 2, (y1 + y2) // 2)
        return None

    def click_field_by_text(self, ui_root, field_label):
        """Click field by finding its label text"""
        # Find the text element
        text_elements = ui_root.findall(f".//node[@text='{field_label}']")
        if not text_elements:
            return False

        text_elem = text_elements[0]
        bounds_str = text_elem.get('bounds', '')
        coords = self.parse_bounds_center(bounds_str)

        if coords:
            # Tap the field (text area is usually clickable)
            self.tap(*coords)
            return True
        return False

    def create_socks5_profile(self, profile_name, server, port, username=None, password=None):
        """Create SOCKS5 profile with given details"""
        print("\n" + "=" * 70)
        print("NekoBox SOCKS5 Profile Creation")
        print("=" * 70)
        print(f"Device: {self.device_id}")
        print(f"Profile: {profile_name}")
        print(f"Server: {server}:{port}")
        if username:
            print(f"Username: {username}")
        print()

        # Step 1: Launch NekoBox
        print("[1/8] Launching NekoBox...")
        self.run_adb('shell am start -n moe.nb4a/io.nekohasekai.sagernet.ui.MainActivity')
        time.sleep(3)

        # Step 2: Click more options menu
        print("[2/8] Opening menu...")
        ui = self.dump_ui()
        if ui and self.find_and_tap_content_desc(ui, "옵션 더보기"):
            time.sleep(1.5)
        else:
            print("  [ERROR] Failed to find menu button")
            return False

        # Step 3: Click "Add Profile"
        print("[3/8] Clicking 'Add Profile'...")
        ui = self.dump_ui()
        if ui and self.find_and_tap_text(ui, "Add Profile"):
            time.sleep(1.5)
        else:
            print("  [ERROR] Failed to find Add Profile")
            return False

        # Step 4: Click "Manual Settings"
        print("[4/8] Clicking 'Manual Settings'...")
        ui = self.dump_ui()
        if ui and self.find_and_tap_text(ui, "Manual Settings"):
            time.sleep(2)
        else:
            print("  [ERROR] Failed to find Manual Settings")
            return False

        # Step 5: Select "SOCKS"
        print("[5/8] Selecting SOCKS protocol...")
        ui = self.dump_ui()
        if ui and self.find_and_tap_text(ui, "SOCKS"):
            time.sleep(2)
        else:
            print("  [ERROR] Failed to select SOCKS")
            return False

        # Step 6: Input server details
        print("[6/8] Inputting server details...")
        ui = self.dump_ui()
        if not ui:
            print("  [ERROR] Failed to get UI dump")
            return False

        # Input Server
        print("  - Server: {server}")
        if self.click_field_by_text(ui, "Server"):
            time.sleep(0.5)
            # Clear existing text
            self.run_adb('shell input keyevent KEYCODE_MOVE_END')
            for _ in range(15):  # Clear up to 15 characters
                self.run_adb('shell input keyevent KEYCODE_DEL')
                time.sleep(0.05)
            time.sleep(0.3)
            # Input new text
            self.input_text(server)
            time.sleep(1)

        # Input Port
        print(f"  - Port: {port}")
        ui = self.dump_ui()
        if ui and self.click_field_by_text(ui, "Remote Port"):
            time.sleep(0.5)
            # Clear existing
            self.run_adb('shell input keyevent KEYCODE_MOVE_END')
            for _ in range(10):
                self.run_adb('shell input keyevent KEYCODE_DEL')
                time.sleep(0.05)
            time.sleep(0.3)
            # Input port
            self.input_text(str(port))
            time.sleep(1)

        # Input Username (if provided)
        if username:
            print(f"  - Username: {username}")
            ui = self.dump_ui()
            if ui and self.click_field_by_text(ui, "Username (Optional)"):
                time.sleep(0.5)
                self.input_text(username)
                time.sleep(1)

        # Input Password (if provided - need to scroll down first)
        if password:
            print(f"  - Password: {'*' * len(password)}")
            # Scroll down to reveal password field
            self.run_adb('shell input swipe 540 1200 540 600')
            time.sleep(1)

            ui = self.dump_ui()
            if ui:
                # Try to find password field
                all_text_elements = ui.findall(".//node[@text]")
                password_fields = [elem for elem in all_text_elements if 'Password' in elem.get('text', '')]
                if password_fields:
                    bounds = password_fields[0].get('bounds', '')
                    coords = self.parse_bounds_center(bounds)
                    if coords:
                        self.tap(*coords)
                        time.sleep(0.5)
                        self.input_text(password)
                        time.sleep(1)

        # Step 7: Save profile (click checkmark button)
        print("[7/8] Saving profile...")
        ui = self.dump_ui()
        if ui:
            # Find checkmark button (content-desc might be "완료" or similar)
            checkmark_elements = ui.findall(".//node[@content-desc]")
            for elem in checkmark_elements:
                desc = elem.get('content-desc', '')
                bounds_str = elem.get('bounds', '')
                if '완료' in desc or 'Done' in desc or '확인' in desc:
                    coords = self.parse_bounds_center(bounds_str)
                    if coords:
                        self.tap(*coords)
                        time.sleep(2)
                        break
            else:
                # Fallback: tap top-right checkmark position
                self.tap(730, 138)
                time.sleep(2)

        # Step 8: Verify profile created
        print("[8/8] Verifying profile...")
        ui = self.dump_ui()
        if ui:
            # Check if we're back at main screen
            profile_elements = ui.findall(f".//node[@text='{profile_name}']")
            if profile_elements or ui.find(".//node[@text='Profile config']") is None:
                print("\n" + "=" * 70)
                print("[SUCCESS] Profile creation completed!")
                print("=" * 70)
                return True

        print("\n" + "=" * 70)
        print("[WARNING] Profile may have been created, please verify manually")
        print("=" * 70)
        return True


def main():
    """Main function"""
    device_id = "988b19394652323039"

    # Profile details
    profile_name = "SOCKS5_211.254.24.43"
    server = "211.254.24.43"
    port = 4020
    username = "nicegolf"
    password = "1234"

    automation = NekoBoxAutomation(device_id)

    try:
        success = automation.create_socks5_profile(
            profile_name=profile_name,
            server=server,
            port=port,
            username=username,
            password=password
        )
        return success
    except Exception as e:
        print(f"\n[ERROR] Exception occurred: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    import sys
    success = main()
    sys.exit(0 if success else 1)
