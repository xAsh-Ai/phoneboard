"""
Test Suite for SafeConfirmHandler
Tests button detection strategies against real UI dumps

Run: python tests/test_safe_confirm_handler.py
"""

import sys
import xml.etree.ElementTree as ET
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.utils.safe_confirm_handler import SafeConfirmHandler


class TestButtonDetection:
    """Test button detection against real UI dumps"""

    def __init__(self):
        self.ui_dumps_dir = project_root / 'ui_dumps'
        self.handler = SafeConfirmHandler(device_id='test_device')
        self.passed = 0
        self.failed = 0

    def load_ui_dump(self, filename: str) -> ET.Element:
        """Load UI dump XML file"""
        filepath = self.ui_dumps_dir / filename
        if not filepath.exists():
            raise FileNotFoundError(f"UI dump not found: {filepath}")

        tree = ET.parse(filepath)
        return tree.getroot()

    def test_case(self, name: str, xml_file: str, expected_button_id: str,
                  expected_text: str = None):
        """
        Test a single UI dump

        Args:
            name: Test case name
            xml_file: UI dump filename
            expected_button_id: Expected resource-id of found button
            expected_text: Expected text of button (optional)
        """
        print(f"\n{'='*70}")
        print(f"TEST: {name}")
        print(f"File: {xml_file}")
        print(f"{'='*70}")

        try:
            # Load UI dump
            root = self.load_ui_dump(xml_file)

            # Find buttons
            buttons = self.handler.find_confirm_buttons(root)

            if not buttons:
                print("FAIL: No buttons found")
                self.failed += 1
                return False

            button = buttons[0]
            found_id = button.get('resource-id', '')
            found_text = button.get('text', '')
            found_bounds = button.get('bounds', '')

            print(f"Found button:")
            print(f"  Resource ID: {found_id}")
            print(f"  Text: {found_text}")
            print(f"  Bounds: {found_bounds}")

            # Verify resource-id
            if found_id != expected_button_id:
                print(f"FAIL: Expected ID '{expected_button_id}', got '{found_id}'")
                self.failed += 1
                return False

            # Verify text if provided
            if expected_text and found_text != expected_text:
                print(f"FAIL: Expected text '{expected_text}', got '{found_text}'")
                self.failed += 1
                return False

            print("PASS: Button correctly identified")
            self.passed += 1
            return True

        except Exception as e:
            print(f"ERROR: {e}")
            self.failed += 1
            return False

    def test_rightmost_detection(self, name: str, xml_file: str):
        """
        Test that rightmost button is correctly identified

        Args:
            name: Test case name
            xml_file: UI dump filename
        """
        print(f"\n{'='*70}")
        print(f"TEST (Rightmost): {name}")
        print(f"File: {xml_file}")
        print(f"{'='*70}")

        try:
            root = self.load_ui_dump(xml_file)

            # Find button panel
            button_panel = root.find(".//node[@resource-id='moe.nb4a:id/buttonPanel']")
            if not button_panel:
                print("INFO: No buttonPanel found, skipping")
                return True

            # Get all buttons manually
            all_buttons = button_panel.findall(".//node[@class='android.widget.Button']")
            if len(all_buttons) < 2:
                print("INFO: Less than 2 buttons, skipping rightmost test")
                return True

            # Calculate x-coordinates for all buttons
            button_positions = []
            for btn in all_buttons:
                bounds = btn.get('bounds', '')
                coords = self.handler.parse_bounds_center(bounds)
                if coords:
                    x, _ = coords
                    text = btn.get('text', '')
                    button_positions.append((x, text, btn))

            # Sort by x-coordinate
            button_positions.sort(key=lambda item: item[0])

            print(f"Found {len(button_positions)} buttons:")
            for x, text, btn in button_positions:
                resource_id = btn.get('resource-id', '')
                print(f"  x={x}, text='{text}', id='{resource_id}'")

            # Rightmost should be button1
            rightmost_x, rightmost_text, rightmost_btn = button_positions[-1]
            rightmost_id = rightmost_btn.get('resource-id', '')

            if rightmost_id == 'android:id/button1':
                print(f"PASS: Rightmost button is button1 (x={rightmost_x}, text='{rightmost_text}')")
                self.passed += 1
                return True
            else:
                print(f"FAIL: Rightmost is '{rightmost_id}', expected 'android:id/button1'")
                self.failed += 1
                return False

        except Exception as e:
            print(f"ERROR: {e}")
            self.failed += 1
            return False

    def run_all_tests(self):
        """Run complete test suite"""
        print("\n" + "="*70)
        print("SAFE CONFIRM HANDLER TEST SUITE")
        print("="*70)

        # Test 1: Server Dialog (Chinese)
        self.test_case(
            name="Server Dialog - Chinese UI",
            xml_file="server_dialog_mcp.xml",
            expected_button_id="android:id/button1",
            expected_text="确定"
        )

        # Test 2: Port Dialog (Chinese)
        self.test_case(
            name="Port Dialog - Chinese UI",
            xml_file="port_dialog_mcp.xml",
            expected_button_id="android:id/button1",
            expected_text="确定"
        )

        # Test 3: Password Dialog (Korean)
        self.test_case(
            name="Password Dialog - Korean UI",
            xml_file="password_dialog_test.xml",
            expected_button_id="android:id/button1",
            expected_text="확인"
        )

        # Test 4: Username Dialog (Korean)
        self.test_case(
            name="Username Dialog - Korean UI",
            xml_file="after_username.xml",
            expected_button_id="android:id/button1",
            expected_text="확인"
        )

        # Test 5: Remote Port Dialog
        self.test_case(
            name="Remote Port Dialog",
            xml_file="after_socks_selection_4545.xml",
            expected_button_id="android:id/button1",
            expected_text="확인"
        )

        # Test 6: After Server Click
        self.test_case(
            name="After Server Click Dialog",
            xml_file="after_server_click.xml",
            expected_button_id="android:id/button1",
            expected_text="확인"
        )

        # Test 7: After Password
        self.test_case(
            name="After Password Dialog",
            xml_file="after_password.xml",
            expected_button_id="android:id/button1",
            expected_text="확인"
        )

        # Rightmost detection tests
        print("\n" + "="*70)
        print("RIGHTMOST BUTTON DETECTION TESTS")
        print("="*70)

        self.test_rightmost_detection(
            name="Server Dialog - Rightmost Check",
            xml_file="server_dialog_mcp.xml"
        )

        self.test_rightmost_detection(
            name="Port Dialog - Rightmost Check",
            xml_file="port_dialog_mcp.xml"
        )

        self.test_rightmost_detection(
            name="Remote Port Dialog - Rightmost Check",
            xml_file="after_socks_selection_4545.xml"
        )

        # Print summary
        print("\n" + "="*70)
        print("TEST SUMMARY")
        print("="*70)
        print(f"Passed: {self.passed}")
        print(f"Failed: {self.failed}")
        print(f"Total: {self.passed + self.failed}")

        if self.failed == 0:
            print("\nALL TESTS PASSED")
            return True
        else:
            print(f"\n{self.failed} TEST(S) FAILED")
            return False


def test_priority_order():
    """Test that priority order is correct"""
    print("\n" + "="*70)
    print("PRIORITY ORDER TEST")
    print("="*70)

    handler = SafeConfirmHandler(device_id='test')

    # Create mock UI with multiple button types
    xml_string = """<?xml version='1.0' encoding='UTF-8' standalone='yes' ?>
    <hierarchy>
        <node>
            <!-- Text-based button (lower priority) -->
            <node text="확인" class="android.widget.Button" clickable="true" bounds="[100,100][200,200]" />

            <!-- Standard button1 (highest priority) -->
            <node text="OK" resource-id="android:id/button1" class="android.widget.Button"
                  clickable="true" bounds="[300,100][400,200]" />
        </node>
    </hierarchy>
    """

    root = ET.fromstring(xml_string)
    buttons = handler.find_confirm_buttons(root)

    if buttons:
        found_id = buttons[0].get('resource-id', '')
        found_text = buttons[0].get('text', '')

        print(f"Found: id='{found_id}', text='{found_text}'")

        if found_id == 'android:id/button1':
            print("PASS: Correctly prioritized button1 over text-based")
            return True
        else:
            print("FAIL: Should have prioritized button1")
            return False
    else:
        print("FAIL: No buttons found")
        return False


def test_bounds_parsing():
    """Test bounds parsing accuracy"""
    print("\n" + "="*70)
    print("BOUNDS PARSING TEST")
    print("="*70)

    handler = SafeConfirmHandler(device_id='test')

    test_cases = [
        ("[492,863][716,1031]", (604, 947)),
        ("[744,863][968,1031]", (856, 947)),
        ("[0,0][100,100]", (50, 50)),
        ("[1000,500][1200,700]", (1100, 600)),
    ]

    passed = 0
    failed = 0

    for bounds_str, expected in test_cases:
        result = handler.parse_bounds_center(bounds_str)
        if result == expected:
            print(f"PASS: {bounds_str} -> {result}")
            passed += 1
        else:
            print(f"FAIL: {bounds_str} -> {result}, expected {expected}")
            failed += 1

    print(f"\nPassed: {passed}/{len(test_cases)}")
    return failed == 0


if __name__ == "__main__":
    # Run all tests
    test_suite = TestButtonDetection()
    all_passed = test_suite.run_all_tests()

    # Run additional tests
    priority_passed = test_priority_order()
    bounds_passed = test_bounds_parsing()

    # Final result
    print("\n" + "="*70)
    print("FINAL RESULT")
    print("="*70)

    if all_passed and priority_passed and bounds_passed:
        print("ALL TEST SUITES PASSED")
        sys.exit(0)
    else:
        print("SOME TESTS FAILED")
        sys.exit(1)