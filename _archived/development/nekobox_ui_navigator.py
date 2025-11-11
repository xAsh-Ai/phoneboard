"""
NekoBox UI 자동화 시스템
XML 덤프 기반 재귀적 요소 탐색 및 자동 좌표 계산
"""

import subprocess
import time
import xml.etree.ElementTree as ET
from pathlib import Path
import sys
import io
import logging
from typing import Optional, List, Tuple, Dict

# UTF-8 인코딩 설정
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

# 로깅 설정
logging.basicConfig(level=logging.INFO, format='[%(levelname)s] %(message)s')
logger = logging.getLogger(__name__)


class UIElement:
    """UI 요소를 표현하는 클래스"""

    def __init__(self, xml_node, parent: Optional['UIElement'] = None):
        """
        Args:
            xml_node: ET.Element XML 노드
            parent: 부모 UIElement (트리 구조)
        """
        self.node = xml_node
        self.parent = parent
        self.children: List[UIElement] = []

        # 속성 추출
        self.text = xml_node.get('text', '')
        self.resource_id = xml_node.get('resource-id', '')
        self.class_name = xml_node.get('class', '')
        self.content_desc = xml_node.get('content-desc', '')
        self.clickable = xml_node.get('clickable') == 'true'
        self.enabled = xml_node.get('enabled') == 'true'
        self.bounds = xml_node.get('bounds', '')
        self.index = xml_node.get('index', '')

        # 하위 노드 재귀적으로 생성
        for child_node in xml_node:
            child_element = UIElement(child_node, parent=self)
            self.children.append(child_element)

    def get_center(self) -> Optional[Tuple[int, int]]:
        """bounds에서 중심 좌표 계산"""
        if not self.bounds:
            return None

        try:
            # bounds="[x1,y1][x2,y2]" 형식 파싱
            parts = self.bounds.replace('][', ',').replace('[', '').replace(']', '')
            coords = list(map(int, parts.split(',')))

            if len(coords) == 4:
                x1, y1, x2, y2 = coords
                center_x = (x1 + x2) // 2
                center_y = (y1 + y2) // 2
                return (center_x, center_y)
        except Exception as e:
            logger.warning(f"Failed to parse bounds '{self.bounds}': {e}")

        return None

    def is_interactable(self) -> bool:
        """자신 또는 부모가 클릭 가능한지"""
        if self.clickable and self.enabled:
            return True

        if self.parent:
            return self.parent.is_interactable()

        return False

    def get_clickable_ancestor(self) -> Optional['UIElement']:
        """가장 가까운 클릭 가능한 조상 찾기"""
        if self.clickable and self.enabled:
            return self

        if self.parent:
            return self.parent.get_clickable_ancestor()

        return None

    def find_element(self, text: str = None, resource_id: str = None,
                    class_name: str = None, content_desc: str = None) -> Optional['UIElement']:
        """재귀적으로 요소 찾기"""
        # 자신이 조건에 맞는지 확인
        matches = True

        if text is not None and text != self.text:
            matches = False
        if resource_id is not None and resource_id not in self.resource_id:
            matches = False
        if class_name is not None and class_name not in self.class_name:
            matches = False
        if content_desc is not None and content_desc != self.content_desc:
            matches = False

        if matches and (text or resource_id or class_name or content_desc):
            return self

        # 자식 노드에서 찾기
        for child in self.children:
            result = child.find_element(text, resource_id, class_name, content_desc)
            if result:
                return result

        return None

    def find_all_elements(self, text: str = None, resource_id: str = None,
                         class_name: str = None, clickable: bool = None) -> List['UIElement']:
        """조건에 맞는 모든 요소 찾기"""
        results = []

        # 자신이 조건에 맞는지 확인
        matches = True

        if text is not None and text != self.text:
            matches = False
        if resource_id is not None and resource_id not in self.resource_id:
            matches = False
        if class_name is not None and class_name not in self.class_name:
            matches = False
        if clickable is not None and clickable != self.clickable:
            matches = False

        if matches and (text or resource_id or class_name or clickable is not None):
            results.append(self)

        # 자식 노드에서 찾기
        for child in self.children:
            results.extend(child.find_all_elements(text, resource_id, class_name, clickable))

        return results

    def __str__(self):
        """디버깅용 문자열 표현"""
        info = []
        if self.text:
            info.append(f"text='{self.text}'")
        if self.resource_id:
            info.append(f"id='{self.resource_id}'")
        if self.class_name:
            info.append(f"class='{self.class_name.split('.')[-1]}'")
        if self.clickable:
            info.append("clickable")

        center = self.get_center()
        if center:
            info.append(f"@{center}")

        return f"[{' '.join(info)}]"


class NekoBoxUINavigator:
    """UI 덤프 기반 자동화"""

    def __init__(self, device_id: str):
        self.device_id = device_id
        self.current_tree: Optional[UIElement] = None
        self.screenshot_dir = Path("screenshots")
        self.screenshot_dir.mkdir(exist_ok=True)

    def adb_shell(self, cmd: str) -> str:
        """ADB 명령 실행"""
        full_cmd = ["adb", "-s", self.device_id, "shell", cmd]
        result = subprocess.run(full_cmd, capture_output=True, text=True)
        return result.stdout

    def tap(self, x: int, y: int, wait: float = 1.0):
        """화면 탭"""
        self.adb_shell(f"input tap {x} {y}")
        logger.info(f"Tap @ ({x}, {y})")
        time.sleep(wait)

    def dump_ui(self, save_as: str = None) -> UIElement:
        """현재 화면의 UI 트리 덤프"""
        logger.info("Dumping UI hierarchy...")

        # UI 덤프
        self.adb_shell("uiautomator dump /sdcard/window_dump.xml")
        time.sleep(0.5)

        # Pull XML file
        xml_file = "window_dump.xml" if not save_as else save_as
        subprocess.run(
            ["adb", "-s", self.device_id, "pull", "/sdcard/window_dump.xml", xml_file],
            capture_output=True
        )

        # XML 파싱
        try:
            tree = ET.parse(xml_file)
            root = tree.getroot()
            self.current_tree = UIElement(root)
            logger.info(f"UI tree parsed: {len(self.current_tree.children)} top-level elements")

            # 파일 삭제 (save_as가 없을 때)
            if not save_as:
                Path(xml_file).unlink(missing_ok=True)

            return self.current_tree

        except Exception as e:
            logger.error(f"Failed to parse UI dump: {e}")
            raise

    def find_element(self, text: str = None, resource_id: str = None,
                    class_name: str = None, content_desc: str = None,
                    timeout: float = 5.0) -> Optional[UIElement]:
        """
        요소 찾기 (timeout 동안 재시도)

        Args:
            text: 찾을 텍스트
            resource_id: resource-id (부분 매칭)
            class_name: 클래스명 (부분 매칭)
            content_desc: content-desc
            timeout: 최대 대기 시간

        Returns:
            찾은 UIElement 또는 None
        """
        start_time = time.time()
        attempt = 0

        while time.time() - start_time < timeout:
            attempt += 1
            logger.info(f"Finding element (attempt {attempt}): text='{text}', id='{resource_id}'")

            self.dump_ui()

            if self.current_tree:
                element = self.current_tree.find_element(text, resource_id, class_name, content_desc)
                if element:
                    logger.info(f"Found element: {element}")
                    return element

            time.sleep(0.5)

        logger.warning(f"Element not found after {timeout}s: text='{text}', id='{resource_id}'")
        return None

    def find_all_elements(self, **kwargs) -> List[UIElement]:
        """조건에 맞는 모든 요소 찾기"""
        if not self.current_tree:
            self.dump_ui()

        if self.current_tree:
            return self.current_tree.find_all_elements(**kwargs)

        return []

    def click_element(self, element: UIElement, wait: float = 1.0) -> bool:
        """요소 클릭"""
        if not element:
            logger.warning("Cannot click None element")
            return False

        center = element.get_center()
        if not center:
            logger.warning(f"Cannot get center coordinates for {element}")
            return False

        x, y = center
        self.tap(x, y, wait)
        return True

    def input_text(self, text: str):
        """텍스트 입력 (현재 포커스된 필드에)"""
        # 특수문자 이스케이프
        escaped = text.replace(' ', '%s').replace('&', '\\&').replace('"', '\\"').replace("'", "\\'")
        self.adb_shell(f"input text '{escaped}'")
        logger.info(f"Input text: {text}")
        time.sleep(0.5)

    def input_text_to_element(self, element: UIElement, text: str, clear: bool = True) -> bool:
        """
        요소에 텍스트 입력

        Args:
            element: EditText 요소
            text: 입력할 텍스트
            clear: 기존 텍스트 지우기 여부
        """
        if not element:
            logger.warning("Cannot input to None element")
            return False

        # 요소 클릭
        if not self.click_element(element, wait=0.5):
            return False

        # 기존 텍스트 지우기
        if clear:
            self.clear_input_field()

        # 텍스트 입력
        self.input_text(text)
        return True

    def clear_input_field(self):
        """입력 필드 초기화 - 가장 안정적인 방법"""
        logger.info("Clearing input field...")

        # 방법 1: 전체 선택 후 삭제
        self.adb_shell("input keyevent KEYCODE_MOVE_HOME")
        time.sleep(0.1)
        self.adb_shell("input keyevent --longpress KEYCODE_SHIFT_LEFT")
        time.sleep(0.1)
        self.adb_shell("input keyevent KEYCODE_MOVE_END")
        time.sleep(0.1)
        self.adb_shell("input keyevent KEYCODE_DEL")
        time.sleep(0.2)

        # 방법 2: 추가로 여러 번 백스페이스 (보험)
        for _ in range(20):
            self.adb_shell("input keyevent KEYCODE_DEL")

        time.sleep(0.3)

    def input_text_via_clipboard(self, text: str):
        """클립보드를 통한 텍스트 입력 (가장 안정적)"""
        logger.info(f"Input via clipboard: {text}")

        # 클립보드에 텍스트 설정
        # 주의: 이 방법은 추가 앱이나 설정이 필요할 수 있음
        # 대안: broadcast 사용
        cmd = f"am broadcast -a clipper.set -e text '{text}'"
        self.adb_shell(cmd)
        time.sleep(0.5)

        # 전체 선택
        self.adb_shell("input keyevent KEYCODE_A")
        time.sleep(0.1)

        # 붙여넣기
        self.adb_shell("input keyevent KEYCODE_V")
        time.sleep(0.5)

    def screenshot(self, filename: str):
        """스크린샷 저장"""
        filepath = self.screenshot_dir / filename

        self.adb_shell("screencap -p /sdcard/screen.png")
        subprocess.run(
            ["adb", "-s", self.device_id, "pull", "/sdcard/screen.png", str(filepath)],
            capture_output=True
        )

        logger.info(f"Screenshot saved: {filename}")

    def wait_for_element(self, text: str = None, resource_id: str = None,
                        timeout: float = 10.0) -> Optional[UIElement]:
        """요소가 나타날 때까지 대기"""
        return self.find_element(text, resource_id, timeout=timeout)

    def debug_print_clickable(self):
        """디버깅용 - 모든 클릭 가능한 요소 출력"""
        if not self.current_tree:
            self.dump_ui()

        clickable_elements = self.find_all_elements(clickable=True)

        logger.info(f"\n=== Clickable Elements ({len(clickable_elements)}) ===")
        for elem in clickable_elements:
            if elem.text or elem.resource_id:
                print(elem)


def create_socks_profile(device_id: str, server: str, port: str,
                         username: str = "", password: str = ""):
    """
    NekoBox SOCKS 프로필 생성 - UI 덤프 기반 자동화
    """
    nav = NekoBoxUINavigator(device_id)

    try:
        logger.info("=" * 60)
        logger.info("NekoBox SOCKS Profile Creation (UI-based)")
        logger.info(f"Server: {server}:{port}")
        logger.info(f"Auth: {username if username else 'None'}")
        logger.info("=" * 60)

        # 1. NekoBox 실행
        logger.info("\n[Step 1] Starting NekoBox...")
        nav.adb_shell("am start -n moe.nb4a/io.nekohasekai.sagernet.ui.MainActivity")
        time.sleep(3)
        nav.screenshot("01_main.png")

        # 2. 메뉴 버튼 찾기 (가장 오른쪽 더보기 버튼)
        logger.info("\n[Step 2] Opening menu...")
        nav.dump_ui()

        # 메뉴 버튼 찾기 - resource-id 또는 content-desc로
        menu_btn = nav.find_element(content_desc="更多选项")
        if not menu_btn:
            menu_btn = nav.find_element(resource_id="action_misc")
        if not menu_btn:
            # 좌표 폴백
            logger.warning("Menu button not found, using fallback coordinates")
            nav.tap(1030, 117, wait=2)
        else:
            nav.click_element(menu_btn, wait=2)

        nav.screenshot("02_menu_opened.png")

        # 3. "添加服务器配置" 클릭
        logger.info("\n[Step 3] Clicking 'Add Server Config'...")
        add_config = nav.find_element(text="添加服务器配置")
        if not add_config:
            logger.error("Cannot find 'Add Server Config' menu item")
            return False

        nav.click_element(add_config, wait=3)
        nav.screenshot("03_after_add_config.png")

        # 4. "手动输入" (Manual Input) 클릭
        logger.info("\n[Step 4] Selecting 'Manual Input'...")
        manual_input = nav.find_element(text="手动输入")
        if not manual_input:
            logger.error("Cannot find 'Manual Input' option")
            return False

        nav.click_element(manual_input, wait=3)
        nav.screenshot("04_manual_input.png")

        # 5. SOCKS 선택
        logger.info("\n[Step 5] Selecting SOCKS protocol...")
        socks_option = nav.find_element(text="SOCKS")
        if not socks_option:
            logger.error("Cannot find SOCKS option")
            return False

        nav.click_element(socks_option, wait=3)
        nav.screenshot("05_socks_selected.png")

        # 6. Server 입력
        logger.info("\n[Step 6] Entering server address...")
        server_item = nav.find_element(text="服务器")
        if server_item:
            nav.click_element(server_item, wait=2)
        else:
            # 텍스트가 다를 수 있으므로 좌표 사용
            nav.tap(253, 821, wait=2)

        # 다이얼로그에서 입력 필드 찾기
        nav.dump_ui()
        input_field = nav.find_element(class_name="android.widget.EditText")
        if input_field:
            # 입력 필드 클릭
            nav.click_element(input_field, wait=0.5)
            # 기존 텍스트 지우고 새 텍스트 입력
            nav.clear_input_field()
            nav.input_text(server)
        else:
            # 폴백: 다이얼로그 중심 클릭 후 입력
            nav.tap(540, 900, wait=0.5)
            nav.clear_input_field()
            nav.input_text(server)

        # 확인 버튼
        confirm_btn = nav.find_element(text="确定")
        if confirm_btn:
            nav.click_element(confirm_btn, wait=2)
        else:
            nav.tap(856, 1075, wait=2)

        nav.screenshot("06_server_entered.png")

        # 7. Port 입력
        logger.info("\n[Step 7] Entering port...")
        port_item = nav.find_element(text="服务器端口")
        if port_item:
            nav.click_element(port_item, wait=2)
        else:
            nav.tap(253, 955, wait=2)

        nav.dump_ui()
        input_field = nav.find_element(class_name="android.widget.EditText")
        if input_field:
            nav.click_element(input_field, wait=0.5)
            nav.clear_input_field()
            nav.input_text(port)
        else:
            nav.tap(540, 1000, wait=0.5)
            nav.clear_input_field()
            nav.input_text(port)

        # OK 버튼
        ok_btn = nav.find_element(text="确定")
        if not ok_btn:
            ok_btn = nav.find_element(text="OK")
        if ok_btn:
            nav.click_element(ok_btn, wait=2)
        else:
            nav.tap(796, 1182, wait=2)

        nav.screenshot("07_port_entered.png")

        # 8. Username (선택)
        if username:
            logger.info("\n[Step 8] Entering username...")
            username_item = nav.find_element(text="用户名")
            if username_item:
                nav.click_element(username_item, wait=2)
            else:
                nav.tap(253, 1089, wait=2)

            nav.dump_ui()
            input_field = nav.find_element(class_name="android.widget.EditText")
            if input_field:
                nav.click_element(input_field, wait=0.5)
                nav.clear_input_field()
                nav.input_text(username)
            else:
                nav.tap(540, 1000, wait=0.5)
                nav.clear_input_field()
                nav.input_text(username)

            ok_btn = nav.find_element(text="确定")
            if not ok_btn:
                ok_btn = nav.find_element(text="OK")
            if ok_btn:
                nav.click_element(ok_btn, wait=2)
            else:
                nav.tap(796, 1182, wait=2)

            nav.screenshot("08_username_entered.png")

        # 9. Password (선택)
        if password:
            logger.info("\n[Step 9] Entering password...")
            password_item = nav.find_element(text="密码")
            if password_item:
                nav.click_element(password_item, wait=2)
            else:
                nav.tap(253, 1223, wait=2)

            nav.dump_ui()
            input_field = nav.find_element(class_name="android.widget.EditText")
            if input_field:
                nav.click_element(input_field, wait=0.5)
                nav.clear_input_field()
                nav.input_text(password)
            else:
                nav.tap(540, 1000, wait=0.5)
                nav.clear_input_field()
                nav.input_text(password)

            ok_btn = nav.find_element(text="确定")
            if not ok_btn:
                ok_btn = nav.find_element(text="OK")
            if ok_btn:
                nav.click_element(ok_btn, wait=2)
            else:
                nav.tap(796, 1182, wait=2)

            nav.screenshot("09_password_entered.png")

        # 10. Apply/저장 버튼
        logger.info("\n[Step 10] Saving profile...")
        apply_btn = nav.find_element(resource_id="action_apply")
        if not apply_btn:
            apply_btn = nav.find_element(content_desc="Apply")
        if apply_btn:
            nav.click_element(apply_btn, wait=3)
        else:
            # 폴백 좌표
            nav.tap(911, 136, wait=3)

        nav.screenshot("10_profile_saved.png")

        logger.info("\n" + "=" * 60)
        logger.info("✅ Profile creation completed successfully!")
        logger.info("=" * 60)

        return True

    except Exception as e:
        logger.error(f"Error during profile creation: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """테스트"""
    device_id = "988919484344525849"

    # 프로필 생성
    success = create_socks_profile(
        device_id=device_id,
        server="211.254.24.43",
        port="4020",
        username="nicegolf",
        password="1234"
    )

    if success:
        print("\n✅ SUCCESS: Profile created!")
    else:
        print("\n❌ FAILED: Could not create profile")


if __name__ == "__main__":
    main()