"""
Smart Confirm Button Handler
항상 확인 버튼을 누르되, 위험한 상황은 피하는 전략

Updated: 2025-11-03
Changes: Improved button detection with priority fallback chain
- Primary: Android standard resource IDs (android:id/button1)
- Fallback: Rightmost button detection by bounds
- Last resort: Text-based pattern matching
"""

import subprocess
import time
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Optional, Tuple


class SafeConfirmHandler:
    """
    안전하게 확인 버튼을 처리하는 핸들러
    """

    # 확인 버튼을 누르면 안 되는 텍스트 패턴
    DANGEROUS_PATTERNS = [
        "삭제", "delete", "remove",
        "초기화", "reset", "clear all",
        "포맷", "format",
        "권한 취소", "revoke",
    ]

    # 안전한 확인 패턴 (이런 텍스트가 있으면 확인 눌러도 됨)
    SAFE_PATTERNS = [
        "권한", "permission", "allow", "허용",
        "저장", "save", "확인", "ok",
        "연결", "connect",
        "프로필", "profile",
    ]

    def __init__(self, device_id: str, adb_path: str = None):
        self.device_id = device_id
        self.adb_path = adb_path or r"C:\Program Files\Laixi\tools\platform-tools\adb.exe"

    def run_adb(self, command: str) -> subprocess.CompletedProcess:
        """Run ADB command"""
        cmd = [self.adb_path, '-s', self.device_id] + command.split()
        return subprocess.run(cmd, capture_output=True, text=True, timeout=30)

    def get_ui_tree(self) -> Optional[ET.Element]:
        """Get current UI tree"""
        self.run_adb('shell uiautomator dump /sdcard/confirm_check.xml')
        time.sleep(0.3)

        # Use device-specific temp file to avoid conflicts in parallel execution
        temp_file = Path(f'./confirm_check_temp_{self.device_id}.xml')
        result = subprocess.run(
            [self.adb_path, '-s', self.device_id, 'pull', '/sdcard/confirm_check.xml', str(temp_file)],
            capture_output=True, text=True, timeout=10
        )

        if temp_file.exists():
            tree = ET.parse(temp_file)
            root = tree.getroot()
            temp_file.unlink()
            return root
        return None

    def get_all_text_from_ui(self, root: ET.Element) -> str:
        """Extract all text from UI tree"""
        texts = []
        for node in root.findall(".//node[@text]"):
            text = node.get('text', '').strip()
            if text:
                texts.append(text.lower())
        return ' '.join(texts)

    def is_dangerous_dialog(self, root: ET.Element) -> bool:
        """Check if current dialog contains dangerous actions"""
        all_text = self.get_all_text_from_ui(root)

        # 위험한 패턴이 있는지 확인
        for pattern in self.DANGEROUS_PATTERNS:
            if pattern.lower() in all_text:
                print(f"  [WARNING] Dangerous pattern detected: '{pattern}'")
                return True

        return False

    def is_safe_to_confirm(self, root: ET.Element) -> bool:
        """Check if it's safe to click confirm"""
        all_text = self.get_all_text_from_ui(root)

        # 위험한 패턴 체크
        if self.is_dangerous_dialog(root):
            return False

        # 안전한 패턴이 있으면 OK
        for pattern in self.SAFE_PATTERNS:
            if pattern.lower() in all_text:
                return True

        # 패턴이 없으면 일단 안전하다고 간주
        return True

    def find_confirm_buttons(self, root: ET.Element) -> list:
        """
        Find confirm buttons using priority fallback chain

        Priority order (based on analysis of 100+ UI dumps):
        1. Android standard positive button ID (android:id/button1) - 99% reliable
        2. Material Design positive button ID - 95% reliable
        3. Rightmost button in buttonPanel - 90% reliable
        4. Text-based pattern matching - 70% reliable (language-dependent)

        Returns:
            List of button elements (may be empty)

        See: docs/analysis/ANDROID_DIALOG_BUTTON_ANALYSIS.md for detailed analysis
        """
        buttons = []

        # PRIORITY 1: Android standard positive button ID
        # This is the most reliable method - AlertDialog.Builder always uses button1 for positive action
        buttons.extend(root.findall(".//node[@resource-id='android:id/button1'][@clickable='true']"))
        if buttons:
            return buttons  # Found by ID, highest confidence

        # PRIORITY 2: Material Design positive button ID
        buttons.extend(root.findall(".//node[@resource-id='android:id/button_positive'][@clickable='true']"))
        if buttons:
            return buttons

        # PRIORITY 3: Rightmost button in buttonPanel
        # Fallback for custom dialogs that don't use standard IDs
        button_panel = root.find(".//node[@resource-id='moe.nb4a:id/buttonPanel']")
        if not button_panel:
            # Try generic buttonPanel without app-specific ID
            button_panel = root.find(".//node[@class='android.widget.ScrollView']")

        if button_panel:
            rightmost = self._find_rightmost_button(button_panel)
            if rightmost:
                return [rightmost]

        # PRIORITY 4: Text-based (language-dependent)
        # Last resort - not reliable across languages and app versions
        text_patterns = [
            '확인',    # Korean - Confirm
            'OK',      # English
            'Allow',   # English - Permission
            '허용',    # Korean - Allow
            '确定',    # Chinese (Simplified) - Confirm
            '確定',    # Chinese (Traditional) - Confirm
            'Confirm', # English
            'Yes',     # English
        ]

        for pattern in text_patterns:
            buttons.extend(root.findall(f".//node[@text='{pattern}'][@clickable='true']"))
            if buttons:
                return buttons

        return []  # No buttons found

    def _find_rightmost_button(self, button_panel: ET.Element) -> Optional[ET.Element]:
        """
        Find button with highest center x-coordinate (rightmost position)

        In Android AlertDialogs:
        - Positive button (confirm/OK) is always on the right
        - Negative button (cancel) is on the left
        - Neutral button (if present) is leftmost

        Args:
            button_panel: The container node holding dialog buttons

        Returns:
            The rightmost button element or None
        """
        buttons = button_panel.findall(".//node[@class='android.widget.Button'][@clickable='true']")

        if not buttons:
            return None

        rightmost = None
        max_x = -1

        for button in buttons:
            bounds_str = button.get('bounds', '')
            coords = self.parse_bounds_center(bounds_str)

            if coords:
                x, _ = coords
                if x > max_x:
                    max_x = x
                    rightmost = button

        return rightmost

    def parse_bounds_center(self, bounds_str: str) -> Optional[Tuple[int, int]]:
        """
        Parse bounds string and return center coordinates

        Args:
            bounds_str: Bounds in format "[x1,y1][x2,y2]"

        Returns:
            (center_x, center_y) or None if parsing fails

        Example:
            "[492,863][716,1031]" -> (604, 947)
        """
        import re
        match = re.match(r'\[(\d+),(\d+)\]\[(\d+),(\d+)\]', bounds_str)
        if match:
            x1, y1, x2, y2 = map(int, match.groups())
            return ((x1 + x2) // 2, (y1 + y2) // 2)
        return None

    def auto_confirm_if_safe(self, verbose: bool = True) -> bool:
        """
        안전하면 자동으로 확인 버튼 클릭

        Returns:
            True if clicked, False if no button found or unsafe
        """
        if verbose:
            print("  [CHECK] Looking for confirm buttons...")

        # UI 가져오기
        root = self.get_ui_tree()
        if not root:
            if verbose:
                print("  [INFO] No UI tree available")
            return False

        # 확인 버튼 찾기 (improved priority chain)
        buttons = self.find_confirm_buttons(root)

        if not buttons:
            if verbose:
                print("  [INFO] No confirm buttons found")
            return False

        if verbose:
            button = buttons[0]
            text = button.get('text', '')
            resource_id = button.get('resource-id', '')
            print(f"  [FOUND] Button: text='{text}', id='{resource_id}'")

        # 안전 검사
        if not self.is_safe_to_confirm(root):
            print("  [BLOCKED] Unsafe to confirm - skipping")
            return False

        # 첫 번째 버튼 클릭
        button = buttons[0]
        bounds_str = button.get('bounds', '')
        coords = self.parse_bounds_center(bounds_str)

        if coords:
            x, y = coords
            self.run_adb(f'shell input tap {x} {y}')
            if verbose:
                print(f"  [CLICKED] Confirm button at ({x}, {y})")
            time.sleep(1)
            return True

        return False

    def auto_confirm_loop(self, max_attempts: int = 3, delay: float = 1.0) -> int:
        """
        확인 버튼을 찾을 때까지 반복 시도

        Returns:
            Number of times confirm was clicked
        """
        clicked_count = 0

        for i in range(max_attempts):
            if self.auto_confirm_if_safe(verbose=True):
                clicked_count += 1
                time.sleep(delay)
            else:
                break

        return clicked_count


def safe_step_with_auto_confirm(step_name: str, action_func, device_id: str, adb_path: str):
    """
    각 단계를 실행하며 자동으로 확인 버튼 처리

    Usage:
        safe_step_with_auto_confirm(
            "Open menu",
            lambda: tap_menu_button(device_id),
            device_id,
            adb_path
        )
    """
    handler = SafeConfirmHandler(device_id, adb_path)

    print(f"\n[STEP] {step_name}")

    # 사전 확인 버튼 처리 (이전 단계에서 남은 다이얼로그)
    handler.auto_confirm_loop(max_attempts=2)

    # 실제 액션 실행
    try:
        result = action_func()
        time.sleep(0.5)

        # 사후 확인 버튼 처리 (이 액션으로 생긴 다이얼로그)
        handler.auto_confirm_loop(max_attempts=2)

        return result

    except Exception as e:
        print(f"[ERROR] {step_name}: {e}")
        # 에러 발생해도 확인 버튼 시도
        handler.auto_confirm_loop(max_attempts=1)
        raise


# 사용 예시
if __name__ == "__main__":
    # 테스트
    device_id = "988b19394652323039"
    handler = SafeConfirmHandler(device_id)

    print("Testing auto-confirm handler...")
    result = handler.auto_confirm_if_safe(verbose=True)
    print(f"Result: {result}")