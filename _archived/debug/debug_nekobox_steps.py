"""
Debug NekoBox profile creation step by step
Captures UI state at each step for analysis
"""

import subprocess
import time
import xml.etree.ElementTree as ET
from pathlib import Path


class NekoBoxDebugger:
    """Step-by-step debugger for NekoBox automation"""

    def __init__(self, device_id):
        self.device_id = device_id
        self.adb_path = r"C:\Program Files\Laixi\tools\platform-tools\adb.exe"
        self.step_num = 0

    def run_adb(self, command):
        """Run ADB command"""
        cmd = [self.adb_path, '-s', self.device_id] + command.split()
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        return result

    def tap(self, x, y):
        """Tap coordinates"""
        self.run_adb(f'shell input tap {x} {y}')
        print(f"  [OK] Tapped: ({x}, {y})")

    def capture_step(self, description):
        """Capture screenshot and UI dump for current step"""
        self.step_num += 1
        print(f"\n[STEP {self.step_num}] {description}")

        # Screenshot
        screenshot_name = f"step{self.step_num:02d}_{description.replace(' ', '_').lower()}.png"
        self.run_adb(f'shell screencap /sdcard/{screenshot_name}')
        time.sleep(0.3)

        result = subprocess.run(
            [self.adb_path, '-s', self.device_id, 'pull', f'/sdcard/{screenshot_name}', f'screenshots/{screenshot_name}'],
            capture_output=True,
            text=True,
            timeout=10
        )

        if "pulled" in result.stdout:
            print(f"  [OK] Screenshot: screenshots/{screenshot_name}")

        # UI dump
        ui_dump_name = f"step{self.step_num:02d}.xml"
        self.run_adb('shell uiautomator dump /sdcard/ui_dump_temp.xml')
        time.sleep(0.3)

        result = subprocess.run(
            [self.adb_path, '-s', self.device_id, 'pull', '/sdcard/ui_dump_temp.xml', ui_dump_name],
            capture_output=True,
            text=True,
            timeout=10
        )

        if Path(ui_dump_name).exists():
            tree = ET.parse(ui_dump_name)
            root = tree.getroot()

            # List clickable elements
            clickable = root.findall(".//node[@clickable='true']")
            print(f"  [OK] UI dump: {ui_dump_name} ({len(clickable)} clickable elements)")

            # Show some text elements
            texts = [elem.get('text', '') for elem in root.findall(".//node[@text]") if elem.get('text', '').strip()]
            if texts:
                print(f"  [INFO] Text elements found: {texts[:5]}")

            return root

        return None

    def find_and_tap_text(self, ui_root, text):
        """Find element by text and tap it"""
        elements = ui_root.findall(f".//node[@text='{text}']")
        if elements:
            elem = elements[0]
            bounds_str = elem.get('bounds', '')
            import re
            match = re.match(r'\[(\d+),(\d+)\]\[(\d+),(\d+)\]', bounds_str)
            if match:
                x1, y1, x2, y2 = map(int, match.groups())
                center_x = (x1 + x2) // 2
                center_y = (y1 + y2) // 2
                self.tap(center_x, center_y)
                return True
        return False

    def find_and_tap_content_desc(self, ui_root, desc):
        """Find element by content-desc and tap it"""
        elements = ui_root.findall(f".//node[@content-desc='{desc}']")
        if elements:
            elem = elements[0]
            bounds_str = elem.get('bounds', '')
            import re
            match = re.match(r'\[(\d+),(\d+)\]\[(\d+),(\d+)\]', bounds_str)
            if match:
                x1, y1, x2, y2 = map(int, match.groups())
                center_x = (x1 + x2) // 2
                center_y = (y1 + y2) // 2
                self.tap(center_x, center_y)
                return True
        return False

    def debug_profile_creation(self):
        """Debug profile creation step by step"""
        print("=" * 70)
        print("NekoBox Profile Creation - Step-by-Step Debug")
        print("=" * 70)
        print(f"Device: {self.device_id}")
        print()

        # Step 1: Launch NekoBox
        ui = self.capture_step("Initial NekoBox main screen")

        # Step 2: Click more options menu
        time.sleep(1)
        ui = self.capture_step("Before clicking menu")
        if ui and self.find_and_tap_content_desc(ui, "옵션 더보기"):
            time.sleep(1.5)
            ui = self.capture_step("After clicking menu - Menu opened")

        # Step 3: Click Add Profile
        if ui and self.find_and_tap_text(ui, "Add Profile"):
            time.sleep(1.5)
            ui = self.capture_step("After clicking Add Profile - Submenu")

        # Step 4: Click Manual Settings
        if ui and self.find_and_tap_text(ui, "Manual Settings"):
            time.sleep(2)
            ui = self.capture_step("After clicking Manual Settings - Protocol selection")

        # Step 5: Select SOCKS
        if ui and self.find_and_tap_text(ui, "SOCKS"):
            time.sleep(2)
            ui = self.capture_step("After selecting SOCKS - Configuration form")

        print("\n" + "=" * 70)
        print("Debug session completed!")
        print("Check screenshots/ directory for step-by-step images")
        print("=" * 70)


def main():
    """Main debug function"""
    device_id = "988b19394652323039"

    # Launch NekoBox first
    adb_path = r"C:\Program Files\Laixi\tools\platform-tools\adb.exe"
    subprocess.run([adb_path, '-s', device_id, 'shell', 'am', 'start', '-n', 'moe.nb4a/io.nekohasekai.sagernet.ui.MainActivity'])
    time.sleep(3)

    debugger = NekoBoxDebugger(device_id)
    debugger.debug_profile_creation()


if __name__ == "__main__":
    main()
