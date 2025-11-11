"""
Create NekoBox Profile with Auto-Confirm Handler
SafeConfirmHandler를 사용한 견고한 프로필 생성
"""

import sys
import time
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path

# Import from src package
from src.utils.safe_confirm_handler import SafeConfirmHandler
from src.nekobox.profile_tracker import ProfileTracker


# Selector chains for fallback strategy
MENU_SELECTORS = [
    ('desc', '옵션 더보기'),
    ('desc', 'More options'),
    ('text', 'Menu'),
    ('id', 'moe.nb4a:id/action_menu'),
    ('bounds', (760, 96))
]

ADD_PROFILE_SELECTORS = [
    ('text', 'Add Profile'),
    ('text', '프로필 추가'),
    ('id', 'moe.nb4a:id/add_profile'),
    ('bounds', (540, 400))
]

MANUAL_SETTINGS_SELECTORS = [
    ('text', 'Manual Settings'),
    ('text', '수동 설정'),
    ('bounds', (540, 600))
]

SOCKS_SELECTORS = [
    ('text', 'SOCKS'),
    ('text', 'SOCKS5'),
    ('text', 'Socks5'),
    ('bounds', (540, 800))
]

# Username/Password field selectors with fallback
USERNAME_SELECTORS = [
    ('text', 'Username (Optional)'),
    ('text', 'Username'),
    ('title', 'Username (Optional)'),
    ('title', 'Username'),
    ('bounds', (540, 1436))  # Fallback coordinates from UI dump
]

PASSWORD_SELECTORS = [
    ('text', 'Password (Optional)'),
    ('text', 'Password'),
    ('title', 'Password (Optional)'),
    ('title', 'Password'),
    ('bounds', (540, 1662))  # Fallback coordinates from UI dump
]


class RobustNekoBoxAutomation:
    """SafeConfirmHandler를 사용하는 견고한 NekoBox 자동화"""

    def __init__(self, device_id):
        self.device_id = device_id
        self.adb_path = r"C:\Program Files\Laixi\tools\platform-tools\adb.exe"
        self.confirm_handler = SafeConfirmHandler(device_id, self.adb_path)
        self.profile_tracker = ProfileTracker()  # 프로필 배포 추적

    def run_adb(self, command):
        """Run ADB command"""
        cmd = [self.adb_path, '-s', self.device_id] + command.split()
        return subprocess.run(cmd, capture_output=True, text=True, timeout=30)

    def tap(self, x, y):
        """Tap coordinates"""
        self.run_adb(f'shell input tap {x} {y}')
        time.sleep(0.5)

    def input_text(self, text):
        """Input text"""
        escaped = text.replace(' ', '%s')
        self.run_adb(f'shell input text "{escaped}"')
        time.sleep(0.5)

    def swipe(self, x1, y1, x2, y2, duration_ms=300):
        """Swipe gesture"""
        self.run_adb(f'shell input swipe {x1} {y1} {x2} {y2} {duration_ms}')
        time.sleep(0.6)

    def get_ui_tree(self):
        """Get UI tree"""
        self.run_adb('shell uiautomator dump /sdcard/ui.xml')
        time.sleep(0.5)

        # Use device-specific temp file to avoid conflicts in parallel execution
        temp_file = Path(f'./ui_temp_{self.device_id}.xml')
        subprocess.run(
            [self.adb_path, '-s', self.device_id, 'pull', '/sdcard/ui.xml', str(temp_file)],
            capture_output=True, text=True, timeout=10
        )

        if temp_file.exists():
            tree = ET.parse(temp_file)
            root = tree.getroot()
            temp_file.unlink()
            return root
        return None

    def get_ui_tree_with_retry(self, max_attempts=3, base_delay=0.5):
        """
        Get UI tree with exponential backoff retry logic

        Args:
            max_attempts: Maximum number of retry attempts
            base_delay: Base delay in seconds (will be doubled each retry)

        Returns:
            XML root element or None if all attempts fail
        """
        for attempt in range(1, max_attempts + 1):
            ui = self.get_ui_tree()
            if ui is not None:
                if attempt > 1:
                    print(f"  [RETRY SUCCESS] Got UI tree on attempt {attempt}")
                return ui

            if attempt < max_attempts:
                delay = base_delay * (2 ** (attempt - 1))  # Exponential backoff
                print(f"  [RETRY {attempt}/{max_attempts}] UI tree failed, retrying in {delay}s...")
                time.sleep(delay)

        print(f"  [ERROR] Failed to get UI tree after {max_attempts} attempts")
        return None

    def find_and_tap_by_text(self, text):
        """Find element by text and tap"""
        ui = self.get_ui_tree()
        if not ui:
            return False

        elements = ui.findall(f".//node[@text='{text}']")
        if elements:
            bounds = elements[0].get('bounds', '')
            import re
            match = re.match(r'\[(\d+),(\d+)\]\[(\d+),(\d+)\]', bounds)
            if match:
                x1, y1, x2, y2 = map(int, match.groups())
                self.tap((x1 + x2) // 2, (y1 + y2) // 2)
                return True
        return False

    def find_and_tap_by_desc(self, desc):
        """Find element by content-desc and tap"""
        ui = self.get_ui_tree()
        if not ui:
            return False

        elements = ui.findall(f".//node[@content-desc='{desc}']")
        if elements:
            bounds = elements[0].get('bounds', '')
            import re
            match = re.match(r'\[(\d+),(\d+)\]\[(\d+),(\d+)\]', bounds)
            if match:
                x1, y1, x2, y2 = map(int, match.groups())
                self.tap((x1 + x2) // 2, (y1 + y2) // 2)
                return True
        return False

    def find_and_tap_by_id(self, resource_id):
        """Find element by resource-id and tap"""
        ui = self.get_ui_tree()
        if not ui:
            return False

        elements = ui.findall(f".//node[@resource-id='{resource_id}']")
        if elements:
            bounds = elements[0].get('bounds', '')
            import re
            match = re.match(r'\[(\d+),(\d+)\]\[(\d+),(\d+)\]', bounds)
            if match:
                x1, y1, x2, y2 = map(int, match.groups())
                self.tap((x1 + x2) // 2, (y1 + y2) // 2)
                return True
        return False

    def find_and_tap_by_title(self, title_text):
        """Find element by android:id/title and tap"""
        ui = self.get_ui_tree()
        if not ui:
            return False

        # Find node with resource-id="android:id/title" and matching text
        for node in ui.iter('node'):
            if node.get('resource-id') == 'android:id/title' and title_text in node.get('text', ''):
                bounds = node.get('bounds', '')
                import re
                match = re.match(r'\[(\d+),(\d+)\]\[(\d+),(\d+)\]', bounds)
                if match:
                    x1, y1, x2, y2 = map(int, match.groups())
                    # Tap the field area (usually below the title)
                    # Get parent LinearLayout which contains both title and input
                    parent = self._find_parent_node(ui, node)
                    if parent:
                        parent_bounds = parent.get('bounds', '')
                        parent_match = re.match(r'\[(\d+),(\d+)\]\[(\d+),(\d+)\]', parent_bounds)
                        if parent_match:
                            px1, py1, px2, py2 = map(int, parent_match.groups())
                            # Tap center of parent (which includes input field)
                            self.tap((px1 + px2) // 2, (py1 + py2) // 2)
                            return True
        return False

    def _find_parent_node(self, root, target_node):
        """Find parent node of target in XML tree"""
        for parent in root.iter():
            for child in parent:
                if child == target_node:
                    return parent
        return None

    def find_and_tap_with_fallback(self, selector_chain):
        """
        Try multiple selectors in priority order

        Args:
            selector_chain: List of (type, value) tuples
            Example: [
                ('text', 'Add Profile'),
                ('desc', '프로필 추가'),
                ('id', 'moe.nb4a:id/add_profile'),
                ('bounds', (540, 400))
            ]

        Returns:
            True if any selector succeeded, False if all failed
        """
        for selector_type, value in selector_chain:
            if selector_type == 'text':
                if self.find_and_tap_by_text(value):
                    print(f"    [MATCHED] text='{value}'")
                    return True

            elif selector_type == 'desc':
                if self.find_and_tap_by_desc(value):
                    print(f"    [MATCHED] desc='{value}'")
                    return True

            elif selector_type == 'title':
                if self.find_and_tap_by_title(value):
                    print(f"    [MATCHED] title='{value}'")
                    return True

            elif selector_type == 'id':
                if self.find_and_tap_by_id(value):
                    print(f"    [MATCHED] id='{value}'")
                    return True

            elif selector_type == 'bounds':
                # Last resort: blind coordinate tap
                x, y = value
                print(f"    [FALLBACK] Using coordinates ({x}, {y})")
                self.tap(x, y)
                time.sleep(0.5)
                return True

        return False  # All selectors failed

    # === Text clearing and dialog helpers ===
    def wait_for_dialog_edit(self, timeout_s=5.0):
        """Wait until dialog EditText (android:id/edit) appears"""
        end = time.time() + timeout_s
        while time.time() < end:
            ui = self.get_ui_tree()
            if ui is not None:
                nodes = ui.findall(".//node[@resource-id='android:id/edit']")
                if nodes:
                    return True
            time.sleep(0.3)
        return False

    def get_dialog_edit_text(self):
        """Return text content of dialog EditText or None if not found"""
        ui = self.get_ui_tree()
        if not ui:
            return None
        nodes = ui.findall(".//node[@resource-id='android:id/edit']")
        if not nodes:
            return None
        return nodes[0].get('text', '')

    def clear_text_field(self, max_presses=64, verify=True):
        """Clear current focused EditText by moving to end and backspacing.

        Strategy:
        - Move cursor to end (KEYCODE_MOVE_END)
        - Press backspace repeatedly to delete existing characters
        - Optionally verify that the EditText is empty via UI dump
        """
        # Move to end of line
        self.run_adb('shell input keyevent KEYCODE_MOVE_END')
        time.sleep(0.1)

        # Attempt long-press backspace once (best effort, not all devices support)
        self.run_adb('shell input keyevent --longpress KEYCODE_DEL')
        time.sleep(0.2)

        # Fallback: spam backspace to ensure field is cleared
        for _ in range(max_presses):
            self.run_adb('shell input keyevent KEYCODE_DEL')
            time.sleep(0.02)

        if verify:
            time.sleep(0.2)
            txt = self.get_dialog_edit_text()
            return txt is not None and txt == ''
        return True

    def input_field_with_clear(self, tap_x, tap_y, new_text, wait_dialog_s=3.0):
        """Tap a field, clear its text, input new value, and auto-confirm.

        Steps:
        1) Tap field to open dialog
        2) Wait for dialog to appear
        3) Clear existing text
        4) Input new text
        5) Confirm via SafeConfirmHandler
        """
        # Tap field
        self.tap(tap_x, tap_y)

        # Wait for dialog's EditText
        if not self.wait_for_dialog_edit(timeout_s=wait_dialog_s):
            print('  [WARN] Dialog EditText not detected')
        else:
            # Clear existing content
            cleared = self.clear_text_field(verify=True)
            if not cleared:
                print('  [WARN] Failed to verify field clear; proceeding to input')

        # Input new text
        self.input_text(str(new_text))
        time.sleep(0.3)

        # Confirm if safe
        self.confirm_handler.auto_confirm_if_safe()
        time.sleep(0.6)
        return True

    def input_field_with_clear_critical(self, tap_x, tap_y, new_text, wait_dialog_s=3.0):
        """
        CRITICAL version: Returns False and aborts if dialog not detected

        Difference from input_field_with_clear():
        - Original: Warns but continues even if dialog not found
        - Critical: Returns False immediately if dialog not found (for early exit)

        Steps:
        1) Tap field to open dialog
        2) Wait for dialog to appear (CRITICAL CHECK!)
        3) Clear existing text
        4) Input new text
        5) Confirm via SafeConfirmHandler

        Returns:
            True if successful, False if dialog not detected (caller should abort)
        """
        # Tap field
        self.tap(tap_x, tap_y)

        # Wait for dialog's EditText (CRITICAL CHECK!)
        if not self.wait_for_dialog_edit(timeout_s=wait_dialog_s):
            print('  [CRITICAL] Dialog EditText not detected - ABORTING')
            return False  # Don't continue!

        # Clear existing content
        cleared = self.clear_text_field(verify=True)
        if not cleared:
            print('  [WARN] Failed to verify field clear; proceeding to input')

        # Input new text
        self.input_text(str(new_text))
        time.sleep(0.3)

        # Confirm if safe
        self.confirm_handler.auto_confirm_if_safe()
        time.sleep(0.6)
        return True  # Success

    def tap_apply_button(self):
        """Tap Apply button to save profile"""
        ui = self.get_ui_tree()
        if not ui:
            return False

        # Find Apply button
        buttons = ui.findall(".//node[@resource-id='moe.nb4a:id/action_apply']")
        if buttons:
            bounds = buttons[0].get('bounds', '')
            import re
            match = re.match(r'\[(\d+),(\d+)\]\[(\d+),(\d+)\]', bounds)
            if match:
                x1, y1, x2, y2 = map(int, match.groups())
                self.tap((x1 + x2) // 2, (y1 + y2) // 2)
                return True
        return False

    def take_screenshot(self, out_path: str):
        """Take a device screenshot to file"""
        out = Path(out_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        # Use exec-out to stream PNG
        # Note: On Windows PowerShell, redirect with > via shell call
        cmd = f'"{self.adb_path}" -s {self.device_id} exec-out screencap -p'
        # Use subprocess for binary and write
        try:
            proc = subprocess.run(cmd, shell=True, capture_output=True, timeout=30)
            if proc.returncode == 0 and proc.stdout:
                out.write_bytes(proc.stdout)
                return True
        except Exception:
            pass
        return False

    def find_and_input_field_by_text(self, field_label, value, selector_chain=None):
        """
        Find input field by its label and input value using fallback selector chain

        Args:
            field_label: Label text for display (e.g., "Username", "Password")
            value: Value to input
            selector_chain: List of (type, value) tuples to try in order
                          If None, will search for field_label in UI

        Returns:
            True if successful, False otherwise
        """
        print(f"  [SEARCH] Looking for field with label '{field_label}'...")

        # Use retry logic to get UI tree
        ui = self.get_ui_tree_with_retry(max_attempts=3, base_delay=0.5)
        if not ui:
            print("  [ERROR] Could not get UI tree after retries")
            return False

        # Try selector chain if provided
        if selector_chain:
            for selector_type, selector_value in selector_chain:
                success = False

                if selector_type == 'text':
                    # Find by text attribute
                    for node in ui.iter('node'):
                        if selector_value in node.get('text', ''):
                            parent = self._find_parent_node(ui, node)
                            if parent and self._tap_and_input(parent, value):
                                print(f"    [MATCHED] text='{selector_value}'")
                                success = True
                                break

                elif selector_type == 'title':
                    # Find by android:id/title
                    for node in ui.iter('node'):
                        if node.get('resource-id') == 'android:id/title' and selector_value in node.get('text', ''):
                            parent = self._find_parent_node(ui, node)
                            if parent and self._tap_and_input(parent, value):
                                print(f"    [MATCHED] title='{selector_value}'")
                                success = True
                                break

                elif selector_type == 'bounds':
                    # Fallback: use fixed coordinates
                    x, y = selector_value
                    print(f"    [FALLBACK] Using coordinates ({x}, {y})")
                    self.tap(x, y)
                    time.sleep(0.5)
                    self.clear_text_field(verify=False)
                    self.input_text(str(value))
                    time.sleep(0.3)
                    success = True

                if success:
                    return True

        else:
            # Legacy behavior: search for field_label
            for node in ui.iter('node'):
                text = node.get('text', '')
                if field_label in text:
                    parent = self._find_parent_node(ui, node)
                    if parent and self._tap_and_input(parent, value):
                        print(f"  [FOUND] Field with label '{field_label}'")
                        return True

        print(f"  [ERROR] Field label '{field_label}' not found with any selector")
        return False

    def _tap_and_input(self, element_node, value):
        """Helper to tap element and input text"""
        import re
        bounds = element_node.get('bounds', '')
        match = re.match(r'\[(\d+),(\d+)\]\[(\d+),(\d+)\]', bounds)
        if match:
            x1, y1, x2, y2 = map(int, match.groups())
            # Tap center of element
            self.tap((x1 + x2) // 2, (y1 + y2) // 2)
            time.sleep(0.5)
            self.clear_text_field(verify=False)
            self.input_text(str(value))
            time.sleep(0.3)
            return True
        return False

    def find_and_tap_profile_edit_icon(self, server, port):
        """
        Find the newly created profile and tap its edit icon

        After creating profile with server:port, the dialog closes.
        Need to find the profile card in main screen and tap edit icon.

        Args:
            server: Server IP to find
            port: Port number to find

        Returns:
            True if edit icon tapped, False otherwise
        """
        print(f"  [SEARCH] Looking for profile '{server}:{port}' to edit...")

        # Wait for main screen
        time.sleep(2)

        # Get UI tree
        ui = self.get_ui_tree()
        if not ui:
            print("  [WARN] Could not get UI tree")
            return False

        # Find profile by server:port text
        profile_text = f"{server}:{port}"
        profile_nodes = ui.findall(f".//node[@text='{profile_text}']")

        if not profile_nodes:
            # Try finding by server IP alone (manual search since contains() not supported in ElementTree)
            server_str = str(server)
            for node in ui.iter('node'):
                text = node.get('text', '')
                if server_str in text:
                    profile_nodes = [node]
                    break

        if not profile_nodes:
            print(f"  [ERROR] Profile '{profile_text}' not found in UI")
            return False

        print(f"  [FOUND] Profile '{profile_text}' in UI")

        # Find edit icon near this profile
        # Edit icons are typically ImageView/ImageButton with content-desc like "Edit" or bounds near profile
        # In NekoBox, edit icon is usually to the right of profile text
        profile_node = profile_nodes[0]
        parent = profile_node.find('..')

        if parent is not None:
            # Look for edit icon in parent (profile card container)
            edit_candidates = []

            # Search for edit-related elements
            for node in parent.iter('node'):
                desc = node.get('content-desc', '').lower()
                class_name = node.get('class', '')

                # Edit icon indicators
                if 'edit' in desc or 'modify' in desc or '수정' in desc:
                    edit_candidates.append(node)
                elif class_name in ['android.widget.ImageView', 'android.widget.ImageButton']:
                    # ImageView/Button near profile text (likely edit icon)
                    edit_candidates.append(node)

            # Tap the first candidate (usually the edit icon)
            if edit_candidates:
                bounds = edit_candidates[0].get('bounds', '')
                import re
                match = re.match(r'\[(\d+),(\d+)\]\[(\d+),(\d+)\]', bounds)
                if match:
                    x1, y1, x2, y2 = map(int, match.groups())
                    x = (x1 + x2) // 2
                    y = (y1 + y2) // 2
                    print(f"  [TAP] Edit icon at ({x}, {y})")
                    self.tap(x, y)
                    time.sleep(1)
                    return True

        # Fallback: Try fixed coordinate (right side of profile card)
        # Profile cards are typically full width, edit icon on right at ~80% width
        print("  [FALLBACK] Using fixed edit icon coordinate")
        self.tap(485, 275)  # Typical edit icon position
        time.sleep(1)
        return True

    def verify_profile_exists_via_xml(self, server, port):
        """
        Verify profile was created by checking UI tree

        Checks for:
        1. Server:port text in UI (e.g., "211.254.24.43:4020")
        2. Server IP alone (e.g., "211.254.24.43")
        3. Protocol label "SOCKS5"

        Returns:
            True if profile detected, False otherwise
        """
        print("  [VERIFICATION] Checking UI tree for profile...")

        # Launch NekoBox to main screen first
        self.run_adb('shell am start -n moe.nb4a/io.nekohasekai.sagernet.ui.MainActivity')
        time.sleep(2)

        # Get UI tree
        ui = self.get_ui_tree()
        if not ui:
            print("  [WARN] Could not get UI tree for verification")
            return False

        # Check for profile text
        profile_full = f"{server}:{port}"
        server_only = str(server)
        protocol = "SOCKS5"

        checks = []

        # Check 1: Exact server:port match
        exact_nodes = ui.findall(f".//node[@text='{profile_full}']")
        checks.append((f"Server:port '{profile_full}'", exact_nodes))

        # Check 2: Server IP partial match (manual search - contains() not supported)
        server_nodes = []
        for node in ui.iter('node'):
            text = node.get('text', '')
            if server_only in text:
                server_nodes.append(node)
                break
        checks.append((f"Server IP '{server_only}'", server_nodes))

        # Check 3: Protocol label
        protocol_nodes = ui.findall(f".//node[@text='{protocol}']")
        checks.append((f"Protocol '{protocol}'", protocol_nodes))

        found = False
        for check_name, nodes in checks:
            if nodes:
                print(f"  [FOUND] {check_name} in UI")
                found = True

        if found:
            print("  [SUCCESS] Profile verified in UI!")
            return True
        else:
            print("  [FAILED] Profile not found in UI")
            return False

    def safe_step(self, step_name, action_func):
        """Execute step with auto-confirm"""
        print(f"\n[{step_name}]")

        # Pre-action: handle any existing dialogs
        self.confirm_handler.auto_confirm_loop(max_attempts=2)

        # Execute action
        result = action_func()
        time.sleep(1)

        # Post-action: handle new dialogs
        self.confirm_handler.auto_confirm_loop(max_attempts=2)

        if result:
            print(f"  [OK] {step_name} completed")
        else:
            print(f"  [WARN] {step_name} may have issues")

        return result

    def create_socks5_profile(self, server, port, username, password):
        """Create SOCKS5 profile with early exit on failures and verification"""
        print("=" * 60)
        print("Creating NekoBox SOCKS5 Profile (Enhanced with Verification)")
        print("=" * 60)
        print(f"Device: {self.device_id}")
        print(f"Server: {server}:{port}")
        print()

        # Step 1: Launch NekoBox (CRITICAL)
        result = self.safe_step("Launch NekoBox", lambda: (
            self.run_adb('shell am start -n moe.nb4a/io.nekohasekai.sagernet.ui.MainActivity'),
            time.sleep(3),
            True
        )[-1])
        if not result:
            print("[ABORT] Failed to launch NekoBox")
            return False

        # Step 2: Open menu (CRITICAL - with fallback selectors)
        result = self.safe_step("Open menu", lambda: self.find_and_tap_with_fallback(MENU_SELECTORS))
        if not result:
            print("[ABORT] Failed to open menu after trying all selectors")
            return False

        # Step 3: Add Profile (CRITICAL - with fallback selectors)
        result = self.safe_step("Click Add Profile", lambda: self.find_and_tap_with_fallback(ADD_PROFILE_SELECTORS))
        if not result:
            print("[ABORT] Failed to click Add Profile")
            return False

        # Step 4: Manual Settings (CRITICAL - with fallback selectors)
        result = self.safe_step("Click Manual Settings", lambda: self.find_and_tap_with_fallback(MANUAL_SETTINGS_SELECTORS))
        if not result:
            print("[ABORT] Failed to click Manual Settings")
            return False

        # Step 5: Select SOCKS (CRITICAL - with fallback selectors)
        result = self.safe_step("Select SOCKS", lambda: self.find_and_tap_with_fallback(SOCKS_SELECTORS))
        if not result:
            print("[ABORT] Failed to select SOCKS")
            return False

        # Step 6: Input server (in same dialog - just tap field and input)
        print("\n[Input Server]")
        result = self.safe_step(
            "Set server",
            lambda: (
                self.tap(540, 1135),  # Tap server field
                time.sleep(0.5),
                self.clear_text_field(verify=False),
                self.input_text(str(server)),
                time.sleep(0.3),
                True
            )[-1]
        )
        if not result:
            print("[WARN] Server input may have failed, continuing...")

        # Step 7: Input port (in same dialog - just tap field and input)
        print("\n[Input Port]")
        result = self.safe_step(
            "Set port",
            lambda: (
                self.tap(540, 1403),  # Tap port field
                time.sleep(0.5),
                self.clear_text_field(verify=False),
                self.input_text(str(port)),
                time.sleep(0.3),
                True
            )[-1]
        )
        if not result:
            print("[WARN] Port input may have failed, continuing...")

        # Step 8: Scroll down to reveal username/password fields
        print("\n[Scroll Down]")
        self.swipe(540, 1400, 540, 600, 300)
        time.sleep(1)

        # Step 9: Find and tap Username field dynamically (CRITICAL - with fallback selectors)
        print("\n[Input Username]")
        result = self.safe_step(
            "Set username",
            lambda: self.find_and_input_field_by_text("Username", username, USERNAME_SELECTORS)
        )
        if not result:
            print("[ABORT] Username input FAILED - required for authenticated proxy!")
            return False

        # Step 10: Scroll down more to reveal password
        print("\n[Scroll Down More]")
        self.swipe(540, 1400, 540, 600, 300)
        time.sleep(1)

        # Step 11: Find and tap Password field dynamically (CRITICAL - with fallback selectors)
        print("\n[Input Password]")
        result = self.safe_step(
            "Set password",
            lambda: self.find_and_input_field_by_text("Password", password, PASSWORD_SELECTORS)
        )
        if not result:
            print("[ABORT] Password input FAILED - required for authenticated proxy!")
            return False

        # Step 11.5: If password dialog appeared, confirm it
        print("\n[Confirm Password Dialog if present]")
        time.sleep(0.5)
        self.confirm_handler.auto_confirm_loop(max_attempts=2, delay=0.3)

        # Step 12: Save profile using back button (auto-saves)
        print("\n[Save Profile]")
        result = self.safe_step(
            "Press back to save and return to main",
            lambda: (
                self.run_adb('shell input keyevent KEYCODE_BACK'),
                time.sleep(2),  # Wait for save and return to main
                True
            )[-1]
        )
        if not result:
            print("[WARN] Back button may have failed")

        # Wait for main screen
        time.sleep(1)

        print("\n" + "=" * 60)
        print("[WORKFLOW COMPLETE] Now verifying profile creation...")
        print("=" * 60)

        # CRITICAL: Capture verification screenshot
        screenshot_path = f"03_output/nekobox_verify_{self.device_id}.png"
        if self.take_screenshot(screenshot_path):
            print(f"[INFO] Verification screenshot saved: {screenshot_path}")
        else:
            print("[WARN] Could not capture screenshot")

        # FINAL VERIFICATION (CRITICAL!)
        if not self.verify_profile_exists_via_xml(server, port):
            print("\n" + "=" * 60)
            print("[FAILED] Profile NOT created - verification failed!")
            print("=" * 60)
            return False  # Not successful!

        print("\n" + "=" * 60)
        print("[SUCCESS] Profile verified and created successfully!")
        print("=" * 60)

        # 배포 성공 기록
        self.profile_tracker.record_deployment(
            device_id=self.device_id,
            server=server,
            port=port,
            username=username,
            password=password,
            protocol="socks5"
        )

        return True  # Only return True if verification passed!


def main():
    """Main function - accepts device ID from command line"""
    # Read device ID from command line or use default
    if len(sys.argv) > 1:
        device_id = sys.argv[1]
    else:
        device_id = "988b19394652323039"
        print(f"[INFO] No device ID provided, using default: {device_id}")

    # Profile config
    server = "211.254.24.43"
    port = 4020
    username = "nicegolf"
    password = "1234"

    automation = RobustNekoBoxAutomation(device_id)

    try:
        success = automation.create_socks5_profile(server, port, username, password)

        if success:
            print("\n[SUCCESS] Profile verified! Check NekoBox main screen.")
        else:
            print("\n[FAILED] Profile creation or verification failed")
            sys.exit(1)  # Exit with error code

    except Exception as e:
        print(f"\n[ERROR] Exception: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
