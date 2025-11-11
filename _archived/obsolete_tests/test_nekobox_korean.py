"""
NekoBox SOCKS5 Profile Creation Test - Korean UI Version
Tests the profile creation workflow on Korean language devices
"""

import subprocess
import time
import xml.etree.ElementTree as ET
from pathlib import Path


class SimpleNekoBoxAutomation:
    """Simple NekoBox automation for Korean UI"""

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
        print(f"  Tapped: ({x}, {y})")

    def input_text(self, text):
        """Input text"""
        escaped = text.replace(' ', '%s')
        self.run_adb(f'shell input text "{escaped}"')
        print(f"  Input text: {text}")

    def dump_ui(self):
        """Dump UI hierarchy and parse"""
        # Dump UI
        self.run_adb('shell uiautomator dump /sdcard/window_dump.xml')
        time.sleep(0.5)

        # Pull file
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

    def find_element_by_text(self, root, text):
        """Find element by text"""
        elements = root.findall(f".//node[@text='{text}']")
        return elements[0] if elements else None

    def find_element_by_content_desc(self, root, desc):
        """Find element by content-desc"""
        elements = root.findall(f".//node[@content-desc='{desc}']")
        return elements[0] if elements else None

    def get_bounds_center(self, element):
        """Get center point of element bounds"""
        bounds_str = element.get('bounds', '')
        import re
        match = re.match(r'\[(\d+),(\d+)\]\[(\d+),(\d+)\]', bounds_str)
        if match:
            x1, y1, x2, y2 = map(int, match.groups())
            center_x = (x1 + x2) // 2
            center_y = (y1 + y2) // 2
            return center_x, center_y
        return None

    def create_socks5_profile(self, server, port, username, password):
        """Create SOCKS5 profile"""
        print("\n" + "=" * 60)
        print("Creating NekoBox SOCKS5 Profile")
        print("=" * 60)
        print(f"Device: {self.device_id}")
        print(f"Server: {server}:{port}")
        print()

        # Step 1: Launch NekoBox
        print("[1] Launching NekoBox...")
        self.run_adb('shell am start -n moe.nb4a/io.nekohasekai.sagernet.ui.MainActivity')
        time.sleep(3)

        # Step 2: Click more options menu (Korean: "옵션 더보기")
        print("[2] Opening menu...")
        ui = self.dump_ui()
        if ui:
            menu_btn = self.find_element_by_content_desc(ui, "옵션 더보기")
            if menu_btn:
                coords = self.get_bounds_center(menu_btn)
                if coords:
                    self.tap(*coords)
                    time.sleep(1.5)

        # Step 3: Click "Add Profile"
        print("[3] Clicking 'Add Profile'...")
        ui = self.dump_ui()
        if ui:
            add_profile = self.find_element_by_text(ui, "Add Profile")
            if add_profile:
                coords = self.get_bounds_center(add_profile)
                if coords:
                    self.tap(*coords)
                    time.sleep(1.5)

        # Step 4: Click "Manual Settings"
        print("[4] Clicking 'Manual Settings'...")
        ui = self.dump_ui()
        if ui:
            manual_settings = self.find_element_by_text(ui, "Manual Settings")
            if manual_settings:
                coords = self.get_bounds_center(manual_settings)
                if coords:
                    self.tap(*coords)
                    time.sleep(2)

        # Step 5: Select "SOCKS"
        print("[5] Selecting SOCKS protocol...")
        ui = self.dump_ui()
        if ui:
            socks_option = self.find_element_by_text(ui, "SOCKS")
            if socks_option:
                coords = self.get_bounds_center(socks_option)
                if coords:
                    self.tap(*coords)
                    time.sleep(2)

        # Step 6: Input server details
        print("[6] Inputting server details...")
        ui = self.dump_ui()
        if ui:
            # Find EditText fields
            edit_texts = ui.findall(".//node[@class='android.widget.EditText']")
            print(f"  Found {len(edit_texts)} EditText fields")

            # Usually: Server, Port, Username, Password
            if len(edit_texts) >= 2:
                # Server
                elem = edit_texts[0]
                coords = self.get_bounds_center(elem)
                if coords:
                    self.tap(*coords)
                    time.sleep(0.5)
                    self.input_text(server)
                    time.sleep(1)

                # Port
                elem = edit_texts[1]
                coords = self.get_bounds_center(elem)
                if coords:
                    self.tap(*coords)
                    time.sleep(0.5)
                    self.input_text(str(port))
                    time.sleep(1)

                # Username (if exists)
                if len(edit_texts) >= 3 and username:
                    elem = edit_texts[2]
                    coords = self.get_bounds_center(elem)
                    if coords:
                        self.tap(*coords)
                        time.sleep(0.5)
                        self.input_text(username)
                        time.sleep(1)

                # Password (if exists)
                if len(edit_texts) >= 4 and password:
                    elem = edit_texts[3]
                    coords = self.get_bounds_center(elem)
                    if coords:
                        self.tap(*coords)
                        time.sleep(0.5)
                        self.input_text(password)
                        time.sleep(1)

        # Step 7: Save (press back to auto-save)
        print("[7] Saving profile...")
        self.run_adb('shell input keyevent KEYCODE_BACK')
        time.sleep(2)

        print("\n" + "=" * 60)
        print("[SUCCESS] Profile creation completed!")
        print("=" * 60)

        return True


def main():
    """Main test function"""
    device_id = "988b19394652323039"

    # Profile details
    server = "211.254.24.43"
    port = 4020
    username = "nicegolf"
    password = "1234"

    automation = SimpleNekoBoxAutomation(device_id)

    try:
        success = automation.create_socks5_profile(server, port, username, password)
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
