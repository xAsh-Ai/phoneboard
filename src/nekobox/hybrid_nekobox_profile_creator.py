"""
Hybrid NekoBox 프로필 생성기
UI Automator (범용성) + 고정 좌표 (안정성) 결합 방식

UI 레이아웃이 다른 디바이스들을 모두 지원하기 위한 Fallback 전략
"""

import time
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Optional, Tuple
from dataclasses import dataclass

from adapters.app_logger import AppLogger
from utils.ui_dump_collector import save_ui_dump


@dataclass
class SimpleProxyProfile:
    """간단한 프록시 프로필"""
    name: str
    server: str
    port: int
    username: Optional[str] = None
    password: Optional[str] = None


class HybridNekoBoxProfileCreator:
    """
    UI Automator + 고정 좌표 Hybrid 방식 프로필 생성기

    전략:
    1. UI Automator로 요소 찾기 시도 (범용성)
    2. 실패하면 고정 좌표 fallback (안정성)
    3. 여러 좌표 패턴 시도 (다양한 UI 레이아웃 대응)
    """

    def __init__(self, device_id: str):
        self.device_id = device_id
        self.logger = AppLogger()
        self.package_name = "moe.nb4a"
        self.main_activity = "io.nekohasekai.sagernet.ui.MainActivity"

        # UI 덤프 수집을 위한 현재 화면 상태
        self.current_screen = "main_screen"
        self.current_operation = None

    def create_profile(self, profile: SimpleProxyProfile) -> Tuple[bool, Optional[str]]:
        """
        프로필 생성 (Hybrid 방식)

        Returns:
            Tuple[bool, Optional[str]]: (성공여부, 생성된 프로필 이름)
        """
        try:
            self.logger.info(f"[HYBRID] {self.device_id} 프로필 생성 시작: {profile.name}")

            # Step 1: NekoBox 실행
            self.current_screen = "main_screen"
            self.current_operation = "launch_nekobox"
            if not self._launch_nekobox():
                return (False, None)
            time.sleep(4)

            # Step 1.5: 화면 상태 감지
            self.current_operation = "detect_screen_state"
            screen_state = self._detect_screen_state()
            self.logger.info(f"  [DETECT] 현재 화면 상태: {screen_state}")

            if screen_state == "qr_scan_screen":
                # QR 스캔 화면 → action_misc 클릭 → Manual Settings
                self.logger.info(f"  [PATH] QR 스캔 화면 경로 사용")

                if not self._open_manual_settings_from_qr_screen():
                    self._save_failure_dump("open_manual_settings_from_qr_failed")
                    return (False, None)
                time.sleep(2)

                # Manual Settings 화면으로 진입 완료
                # SOCKS 설정으로 건너뛰기

            elif screen_state == "main_screen":
                # 메인 화면 → action_add 클릭
                self.logger.info(f"  [PATH] 메인 화면 경로 사용")

                # Step 2: Add Profile 아이콘 클릭
                self.current_operation = "click_add_profile"
                if not self._click_add_profile_icon():
                    self._save_failure_dump("click_add_profile_failed")
                    return (False, None)
                time.sleep(2)

                # Step 3: Manual Settings 선택 (팝업 메뉴에서)
                self.current_operation = "click_manual_settings"
                if not self._click_manual_settings_menu():
                    self._save_failure_dump("click_manual_settings_failed")
                    return (False, None)
                time.sleep(2)

            else:
                self.logger.error(f"  [ERROR] 알 수 없는 화면 상태: {screen_state}")
                self._save_failure_dump(f"unknown_screen_{screen_state}")
                return (False, None)

            # Step 4: SOCKS 타입 확인/선택 (Manual Settings 화면)
            self.current_screen = "manual_settings_screen"
            self.current_operation = "select_socks_type"
            if not self._select_socks_type_hybrid():
                self._save_failure_dump("select_socks_type_failed")
                return (False, None)
            time.sleep(2)

            # Step 5: 서버 정보 입력
            self.current_screen = "socks_input_screen"
            self.current_operation = "input_server_details"
            if not self._input_server_details(profile):
                self._save_failure_dump("input_server_details_failed")
                return (False, None)

            # Step 6: 저장 (Apply 버튼 클릭)
            self.logger.info(f"  [SAVE] 프로필 저장 중...")
            if not self._click_apply_button():
                self.logger.warning(f"    WARNING Apply 버튼 클릭 실패, BACK 키로 시도...")
                self._adb_shell("input keyevent KEYCODE_BACK")
            time.sleep(2)

            self.logger.info(f"[OK] {self.device_id} 프로필 생성 완료!")
            return (True, profile.name)

        except Exception as e:
            self.logger.error(f"[ERROR] {self.device_id} 프로필 생성 실패: {e}")
            self._save_failure_dump(f"exception: {e}")
            return (False, None)

    # ========== Hybrid 메서드 (UI Automator + 고정 좌표) ==========

    def _open_menu_hybrid(self) -> bool:
        """메뉴 열기 (Hybrid)"""
        self.logger.info(f"  [HYBRID] 메뉴 버튼 찾기...")

        # 방법 1: UI Automator로 찾기
        ui_xml = self._dump_ui_hierarchy()
        if ui_xml:
            # "更多选项" (더보기) 버튼 찾기
            menu_patterns = [
                {'content-desc': '更多选项'},
                {'content-desc': 'More options'},
                {'text': '更多选项'},
                {'text': 'More options'},
            ]

            for pattern in menu_patterns:
                element = self._find_element(ui_xml, pattern)
                if element:
                    bounds = self._parse_bounds(element.get('bounds', ''))
                    if bounds:
                        center_x, center_y = self._get_center(bounds)
                        self.logger.info(f"    ✅ UI Automator로 메뉴 발견: ({center_x}, {center_y})")
                        return self._tap(center_x, center_y)

        # 방법 2: 고정 좌표 fallback (여러 패턴 시도)
        self.logger.info(f"    ⚠️ UI Automator 실패, 고정 좌표 시도...")

        # 좌표 패턴들 (다양한 UI 레이아웃)
        menu_coordinates = [
            (1010, 182),  # 패턴 1: 표준 NekoBox UI
            (940, 150),   # 패턴 2: Tiku+ultra UI
            (1000, 200),  # 패턴 3: 다른 해상도
        ]

        for x, y in menu_coordinates:
            self.logger.info(f"    좌표 시도: ({x}, {y})")
            if self._tap(x, y):
                time.sleep(1)
                # 메뉴가 열렸는지 확인
                if self._verify_menu_opened():
                    self.logger.info(f"    ✅ 메뉴 열림 확인!")
                    return True

        self.logger.error(f"    ❌ 모든 방법 실패")
        return False

    def _click_add_server_hybrid(self) -> bool:
        """서버 추가 클릭 (Hybrid)"""
        self.logger.info(f"  [HYBRID] 서버 추가 버튼 찾기...")

        # 방법 1: UI Automator
        ui_xml = self._dump_ui_hierarchy()
        if ui_xml:
            add_server_patterns = [
                {'text': '添加服务器配置'},
                {'text': 'Add server configuration'},
                {'text': '添加配置'},
                {'text': 'Add configuration'},
            ]

            for pattern in add_server_patterns:
                element = self._find_element(ui_xml, pattern)
                if element:
                    bounds = self._parse_bounds(element.get('bounds', ''))
                    if bounds:
                        center_x, center_y = self._get_center(bounds)
                        self.logger.info(f"    ✅ UI Automator로 발견: ({center_x}, {center_y})")
                        return self._tap(center_x, center_y)

        # 방법 2: 고정 좌표 fallback
        self.logger.info(f"    ⚠️ UI Automator 실패, 고정 좌표 시도...")

        add_server_coordinates = [
            (667, 210),   # 패턴 1
            (540, 250),   # 패턴 2
            (600, 200),   # 패턴 3
        ]

        for x, y in add_server_coordinates:
            self.logger.info(f"    좌표 시도: ({x}, {y})")
            if self._tap(x, y):
                time.sleep(1)
                return True

        return False

    def _click_manual_input_hybrid(self) -> bool:
        """수동 입력 클릭 (Hybrid)"""
        self.logger.info(f"  [HYBRID] 수동 입력 버튼 찾기...")

        # 방법 1: UI Automator
        ui_xml = self._dump_ui_hierarchy()
        if ui_xml:
            manual_input_patterns = [
                {'text': '手动输入'},
                {'text': 'Manual input'},
                {'text': '手动设置'},
                {'text': 'Manual'},
                {'text': 'SOCKS'},  # 직접 SOCKS 옵션
            ]

            for pattern in manual_input_patterns:
                element = self._find_element(ui_xml, pattern)
                if element:
                    bounds = self._parse_bounds(element.get('bounds', ''))
                    if bounds:
                        center_x, center_y = self._get_center(bounds)
                        self.logger.info(f"    ✅ UI Automator로 발견: ({center_x}, {center_y})")
                        return self._tap(center_x, center_y)

        # 방법 2: 고정 좌표 fallback
        self.logger.info(f"    ⚠️ UI Automator 실패, 고정 좌표 시도...")

        manual_input_coordinates = [
            (681, 882),   # 패턴 1
            (540, 900),   # 패턴 2
            (540, 800),   # 패턴 3
        ]

        for x, y in manual_input_coordinates:
            self.logger.info(f"    좌표 시도: ({x}, {y})")
            if self._tap(x, y):
                time.sleep(1)
                return True

        return False

    def _select_socks_type_hybrid(self) -> bool:
        """SOCKS 타입 선택 (Hybrid)"""
        self.logger.info(f"  [HYBRID] SOCKS 타입 선택...")

        # 방법 1: UI Automator - TextView를 찾아서 부모 LinearLayout 클릭
        ui_xml = self._dump_ui_hierarchy()
        if ui_xml:
            socks_patterns = [
                {'text': 'SOCKS'},
                {'text': 'Socks'},
                {'text': 'socks'},
            ]

            for pattern in socks_patterns:
                # TextView 찾기
                textview = self._find_element(ui_xml, pattern)
                if textview:
                    # 부모 LinearLayout 찾기 (clickable="true")
                    parent = textview
                    for _ in range(3):  # 최대 3단계 부모까지 탐색
                        parent = self._find_parent(ui_xml, parent)
                        if parent is None:
                            break

                        # clickable="true"인 LinearLayout 찾기
                        if parent.get('clickable') == 'true' and parent.get('class') == 'android.widget.LinearLayout':
                            bounds = self._parse_bounds(parent.get('bounds', ''))
                            if bounds:
                                center_x, center_y = self._get_center(bounds)
                                self.logger.info(f"    OK SOCKS 항목 발견 (부모 LinearLayout): ({center_x}, {center_y})")
                                return self._tap(center_x, center_y)

                    # 부모를 못 찾았으면 TextView 자체 클릭 시도
                    bounds = self._parse_bounds(textview.get('bounds', ''))
                    if bounds:
                        center_x, center_y = self._get_center(bounds)
                        self.logger.info(f"    WARNING TextView 직접 클릭: ({center_x}, {center_y})")
                        return self._tap(center_x, center_y)

        # 방법 2: 고정 좌표 fallback
        self.logger.info(f"    WARNING UI Automator 실패, 고정 좌표 시도...")

        socks_coordinates = [
            (822, 273),   # SOCKS item center from UI dump
            (822, 273),   # LinearLayout bounds [565,210][1080,336]
            (800, 270),
        ]

        for x, y in socks_coordinates:
            self.logger.info(f"    좌표 시도: ({x}, {y})")
            if self._tap(x, y):
                time.sleep(1)
                return True

        return False

    def _input_server_details(self, profile: SimpleProxyProfile) -> bool:
        """
        서버 정보 입력 (Profile config 화면 방식)
        각 항목을 클릭하면 입력 다이얼로그가 나타남
        """
        try:
            self.logger.info(f"  [INPUT] 서버 정보 입력 중...")

            # 1. Server 입력
            if not self._input_field_via_dialog("Server", profile.server):
                return False

            # 2. Remote Port 입력
            if not self._input_field_via_dialog("Remote Port", str(profile.port)):
                return False

            # 3. Username (선택적)
            if profile.username:
                if not self._input_field_via_dialog("Username", profile.username):
                    self.logger.warning(f"    WARNING Username 입력 실패")

            # 4. Password (선택적)
            if profile.password:
                if not self._input_field_via_dialog("Password", profile.password):
                    self.logger.warning(f"    WARNING Password 입력 실패")

            return True

        except Exception as e:
            self.logger.error(f"    ERROR 서버 정보 입력 실패: {e}")
            return False

    def _input_field_via_dialog(self, field_name: str, value: str) -> bool:
        """
        Profile config 화면에서 필드 항목 클릭 → 다이얼로그 입력
        """
        try:
            self.logger.info(f"    [{field_name}] 입력...")

            ui_xml = self._dump_ui_hierarchy()
            if not ui_xml:
                return self._input_field_fallback(field_name, value)

            # 필드 텍스트 찾기
            field_patterns = [{'text': field_name}, {'text': field_name.lower()}]

            field_element = None
            for pattern in field_patterns:
                field_element = self._find_element(ui_xml, pattern)
                if field_element:
                    break

            if not field_element:
                return self._input_field_fallback(field_name, value)

            # 클릭 가능한 부모 찾기
            clickable_parent = field_element
            parent = field_element
            for _ in range(3):
                parent = self._find_parent(ui_xml, parent)
                if parent and parent.get('clickable') == 'true':
                    clickable_parent = parent
                    break

            # 항목 클릭
            bounds = self._parse_bounds(clickable_parent.get('bounds', ''))
            if not bounds:
                return self._input_field_fallback(field_name, value)

            center_x, center_y = self._get_center(bounds)
            self.logger.info(f"      클릭: ({center_x}, {center_y})")
            self._tap(center_x, center_y)
            time.sleep(1.5)

            # 다이얼로그에 입력
            return self._input_to_dialog(value)

        except Exception as e:
            self.logger.error(f"      ERROR: {e}")
            return False

    def _input_to_dialog(self, value: str) -> bool:
        """다이얼로그 EditText에 입력"""
        try:
            ui_xml = self._dump_ui_hierarchy()
            if ui_xml:
                # EditText 찾기
                edit_fields = ui_xml.findall(".//node[@class='android.widget.EditText']")
                if edit_fields:
                    edit_field = edit_fields[0]
                    bounds = self._parse_bounds(edit_field.get('bounds', ''))
                    if bounds:
                        center_x, center_y = self._get_center(bounds)
                        self._tap(center_x, center_y)
                        time.sleep(0.3)

                        # 기존 값 삭제
                        self._adb_shell("input keyevent KEYCODE_MOVE_END")
                        time.sleep(0.2)
                        for _ in range(20):
                            self._adb_shell("input keyevent KEYCODE_DEL")
                            time.sleep(0.05)

                        # 새 값 입력
                        time.sleep(0.3)
                        self._input_text(value)
                        time.sleep(0.5)

                        self.logger.info(f"      OK 입력 완료: {value}")
                        return self._click_dialog_confirm()

            # EditText 없으면 중앙 탭
            self._tap(540, 1000)
            time.sleep(0.3)
            self._input_text(value)
            time.sleep(0.5)
            return self._click_dialog_confirm()

        except Exception as e:
            self.logger.error(f"      ERROR: {e}")
            return False

    def _click_dialog_confirm(self) -> bool:
        """다이얼로그 확인 버튼 클릭"""
        try:
            ui_xml = self._dump_ui_hierarchy()
            if ui_xml:
                # 확인 버튼 패턴
                confirm_patterns = [
                    {'text': '확인'}, {'text': 'OK'}, {'text': 'Ok'},
                    {'content-desc': '확인'}, {'content-desc': 'OK'}
                ]

                for pattern in confirm_patterns:
                    button = self._find_element(ui_xml, pattern)
                    if button:
                        bounds = self._parse_bounds(button.get('bounds', ''))
                        if bounds:
                            center_x, center_y = self._get_center(bounds)
                            self._tap(center_x, center_y)
                            time.sleep(0.5)
                            return True

            # 확인 버튼 없으면 Enter
            self._adb_shell("input keyevent KEYCODE_ENTER")
            time.sleep(0.5)
            return True

        except:
            self._adb_shell("input keyevent KEYCODE_ENTER")
            time.sleep(0.5)
            return True

    def _click_apply_button(self) -> bool:
        """Profile config 화면의 Apply 버튼 (체크 아이콘) 클릭"""
        try:
            self.logger.info(f"    Apply 버튼 클릭...")

            ui_xml = self._dump_ui_hierarchy()
            if ui_xml:
                # Apply 버튼 찾기 (resource-id)
                apply_button = ui_xml.find(".//node[@resource-id='moe.nb4a:id/action_apply']")
                if apply_button:
                    bounds = self._parse_bounds(apply_button.get('bounds', ''))
                    if bounds:
                        center_x, center_y = self._get_center(bounds)
                        self.logger.info(f"      OK Apply 버튼 발견: ({center_x}, {center_y})")
                        self._tap(center_x, center_y)
                        return True

            # Fallback: 고정 좌표 (우측 상단 체크 아이콘)
            self.logger.info(f"      Fallback: 고정 좌표로 Apply 버튼 클릭")
            self._tap(911, 136)  # UI dump 기반 좌표
            return True

        except Exception as e:
            self.logger.error(f"      ERROR Apply 버튼 클릭 실패: {e}")
            return False

    def _input_field_fallback(self, field_name: str, value: str) -> bool:
        """필드 입력 fallback (고정 좌표)"""
        self.logger.info(f"      Fallback: 고정 좌표로 '{field_name}' 항목 클릭")

        # 스크린샷 기반 실제 좌표 (1080x2094 해상도)
        field_coords = {
            "Server": (253, 821),           # UI dump 기반 실제 좌표
            "Remote Port": (253, 955),      # Server 아래 약 134px 간격
            "Username": (253, 1090),        # 추가 135px 간격
            "Password": (253, 1225),        # 추가 135px 간격
        }

        if field_name in field_coords:
            x, y = field_coords[field_name]
            self.logger.info(f"        항목 클릭: ({x}, {y})")
            self._tap(x, y)
            time.sleep(1.5)  # 다이얼로그 대기

            # 다이얼로그에 입력
            return self._input_to_dialog(value)

        return False

    # ========== 검증 메서드 ==========

    def _verify_menu_opened(self) -> bool:
        """메뉴가 열렸는지 확인"""
        try:
            ui_xml = self._dump_ui_hierarchy()
            if not ui_xml:
                return False

            # 메뉴 관련 텍스트 확인
            menu_indicators = [
                '添加服务器配置',
                'Add server',
                '设置',
                'Settings',
            ]

            xml_str = ET.tostring(ui_xml, encoding='unicode')
            for indicator in menu_indicators:
                if indicator in xml_str:
                    return True

            return False

        except:
            return False

    # ========== UI Automator 유틸리티 ==========

    def _dump_ui_hierarchy(self, save_to_dataset: bool = True) -> Optional[ET.Element]:
        """
        UI 계층 구조 덤프

        Args:
            save_to_dataset: UI 덤프를 데이터셋에 저장할지 여부
        """
        try:
            # UI 덤프
            subprocess.run(
                ['adb', '-s', self.device_id, 'shell', 'uiautomator', 'dump', '/sdcard/window_dump.xml'],
                capture_output=True,
                timeout=10
            )

            # XML 파일 가져오기
            temp_xml = Path(f'./temp_{self.device_id[:8]}_hybrid.xml')
            result = subprocess.run(
                ['adb', '-s', self.device_id, 'pull', '/sdcard/window_dump.xml', str(temp_xml)],
                capture_output=True,
                timeout=10
            )

            if result.returncode == 0 and temp_xml.exists():
                tree = ET.parse(temp_xml)
                root = tree.getroot()

                # UI 덤프 데이터셋에 저장
                if save_to_dataset:
                    save_ui_dump(
                        device_id=self.device_id,
                        app="nekobox",
                        screen=self.current_screen,
                        xml_path=temp_xml,
                        success=True,  # 일단 성공으로 표시 (나중에 실패 시 별도 저장)
                        operation=self.current_operation,
                        method="hybrid"
                    )

                # 임시 파일은 이제 collector가 관리하므로 삭제
                temp_xml.unlink()

                return root

            return None

        except Exception as e:
            self.logger.debug(f"UI 덤프 실패: {e}")
            return None

    def _find_element(self, root: ET.Element, pattern: dict) -> Optional[ET.Element]:
        """UI 요소 찾기"""
        try:
            for key, value in pattern.items():
                xpath = f".//node[@{key}='{value}']"
                elements = root.findall(xpath)
                if elements:
                    return elements[0]
            return None
        except:
            return None

    def _find_parent(self, root: ET.Element, element: ET.Element) -> Optional[ET.Element]:
        """
        XML 트리에서 특정 요소의 부모 찾기

        Args:
            root: XML 트리 루트
            element: 부모를 찾을 요소

        Returns:
            부모 요소 또는 None
        """
        try:
            # 모든 노드를 순회하면서 자식 중에 element가 있는지 확인
            for parent in root.iter():
                for child in parent:
                    if child == element:
                        return parent
            return None
        except:
            return None

    def _parse_bounds(self, bounds_str: str) -> Optional[Tuple[int, int, int, int]]:
        """bounds 문자열 파싱"""
        try:
            import re
            match = re.match(r'\[(\d+),(\d+)\]\[(\d+),(\d+)\]', bounds_str)
            if match:
                return tuple(map(int, match.groups()))
            return None
        except:
            return None

    def _get_center(self, bounds: Tuple[int, int, int, int]) -> Tuple[int, int]:
        """bounds의 중심점 계산"""
        x1, y1, x2, y2 = bounds
        center_x = (x1 + x2) // 2
        center_y = (y1 + y2) // 2
        return center_x, center_y

    # ========== ADB 유틸리티 ==========

    def _launch_nekobox(self) -> bool:
        """NekoBox 실행"""
        try:
            self.logger.info(f"  [1/9] NekoBox 실행...")
            self._adb_shell(f"am start -n {self.package_name}/{self.main_activity}")
            return True
        except Exception as e:
            self.logger.error(f"    ❌ NekoBox 실행 실패: {e}")
            return False

    def _adb_shell(self, command: str):
        """ADB shell 명령 실행"""
        subprocess.run(
            ['adb', '-s', self.device_id, 'shell', command],
            capture_output=True,
            text=True,
            timeout=10
        )

    # ========== 화면 상태 감지 ==========

    def _detect_screen_state(self) -> str:
        """
        현재 NekoBox 화면 상태 감지

        Returns:
            "qr_scan_screen" | "main_screen" | "unknown"
        """
        ui_xml = self._dump_ui_hierarchy()
        if not ui_xml:
            return "unknown"

        # action_add 아이콘 존재 여부로 판단
        action_add = ui_xml.find(".//node[@resource-id='moe.nb4a:id/action_add']")

        if action_add is not None:
            # action_add 있음 → 메인 화면
            return "main_screen"
        else:
            # action_add 없음 → QR 스캔 화면 또는 초기 화면
            return "qr_scan_screen"

    def _click_add_profile_icon(self) -> bool:
        """
        Add Profile 아이콘 클릭 (메인 화면 전용)

        resource-id 기반 정확한 선택
        """
        self.logger.info(f"  [ICON] Add Profile 아이콘 찾기...")

        ui_xml = self._dump_ui_hierarchy()
        if ui_xml:
            # 방법 1: resource-id로 찾기 (가장 확실)
            add_profile = ui_xml.find(".//node[@resource-id='moe.nb4a:id/action_add']")

            if add_profile is not None:
                bounds = self._parse_bounds(add_profile.get('bounds', ''))
                if bounds:
                    center_x, center_y = self._get_center(bounds)
                    self.logger.info(f"    OK Add Profile 발견: ({center_x}, {center_y})")
                    return self._tap(center_x, center_y)

        # 방법 2: 고정 좌표 fallback
        self.logger.info(f"    WARNING UI Automator 실패, 고정 좌표 시도...")

        add_profile_coordinates = [
            (889, 136),  # 해상도 1080x2094
            (850, 150),  # 약간 다른 해상도
        ]

        for x, y in add_profile_coordinates:
            self.logger.info(f"    좌표 시도: ({x}, {y})")
            if self._tap(x, y):
                return True

        return False

    def _open_manual_settings_from_qr_screen(self) -> bool:
        """
        QR 스캔 화면에서 Manual Settings 열기

        경로: action_misc (메뉴) 클릭 → Manual Settings 클릭
        """
        self.logger.info(f"  [QR_SCREEN] action_misc 메뉴 클릭...")

        ui_xml = self._dump_ui_hierarchy()
        if ui_xml:
            # action_misc 버튼 찾기
            action_misc = ui_xml.find(".//node[@resource-id='moe.nb4a:id/action_misc']")

            if action_misc is not None:
                bounds = self._parse_bounds(action_misc.get('bounds', ''))
                if bounds:
                    center_x, center_y = self._get_center(bounds)
                    self.logger.info(f"    OK action_misc 발견: ({center_x}, {center_y})")

                    if self._tap(center_x, center_y):
                        time.sleep(1.5)
                        # Manual Settings 클릭
                        return self._click_manual_settings_menu()

        # 고정 좌표 fallback
        self.logger.info(f"    WARNING UI Automator 실패, 고정 좌표 시도...")

        action_misc_coordinates = [
            (856, 182),   # QR 스캔 화면 - 패턴 1
            (1010, 182),  # 더보기 메뉴 위치 (혹시?)
        ]

        for x, y in action_misc_coordinates:
            self.logger.info(f"    좌표 시도: ({x}, {y})")
            if self._tap(x, y):
                time.sleep(1.5)
                if self._click_manual_settings_menu():
                    return True

        return False

    def _click_manual_settings_menu(self) -> bool:
        """
        팝업 메뉴에서 'Manual Settings' 클릭
        TextView를 찾아서 클릭 가능한 부모 LinearLayout을 클릭
        """
        self.logger.info(f"  [MENU] Manual Settings 찾기...")

        ui_xml = self._dump_ui_hierarchy()
        if ui_xml:
            manual_settings_patterns = [
                {'text': 'Manual Settings'},
                {'text': '手动设置'},
                {'text': 'Manual'},
            ]

            for pattern in manual_settings_patterns:
                # TextView 찾기
                textview = self._find_element(ui_xml, pattern)
                if textview:
                    # 클릭 가능한 부모 LinearLayout 찾기
                    parent = textview
                    for _ in range(5):  # 최대 5단계 부모까지 탐색
                        parent = self._find_parent(ui_xml, parent)
                        if parent is None:
                            break

                        # clickable="true"인 LinearLayout 찾기
                        if parent.get('clickable') == 'true' and parent.get('class') == 'android.widget.LinearLayout':
                            bounds = self._parse_bounds(parent.get('bounds', ''))
                            if bounds:
                                center_x, center_y = self._get_center(bounds)
                                self.logger.info(f"    OK Manual Settings 항목 발견 (클릭 가능한 부모): ({center_x}, {center_y})")
                                self._tap(center_x, center_y)
                                time.sleep(1)
                                return True

                    # 부모를 못 찾았으면 TextView 자체 클릭 시도
                    bounds = self._parse_bounds(textview.get('bounds', ''))
                    if bounds:
                        center_x, center_y = self._get_center(bounds)
                        self.logger.info(f"    WARNING Manual Settings TextView 직접 클릭: ({center_x}, {center_y})")
                        self._tap(center_x, center_y)
                        time.sleep(1)
                        return True

        # 고정 좌표 fallback (UI 덤프 분석 결과)
        self.logger.info(f"    WARNING UI Automator 실패, 고정 좌표 시도...")

        manual_settings_coordinates = [
            (811, 536),   # 팝업 메뉴 4번째 항목 (정확한 중심)
            (769, 536),   # 약간 왼쪽
            (750, 540),   # 약간 다른 위치
        ]

        for x, y in manual_settings_coordinates:
            self.logger.info(f"    좌표 시도: ({x}, {y})")
            if self._tap(x, y):
                time.sleep(1)
                return True

        self.logger.warning(f"    WARNING Manual Settings 클릭 실패")
        return False

    def _tap(self, x: int, y: int) -> bool:
        """화면 터치"""
        try:
            self._adb_shell(f"input tap {x} {y}")
            return True
        except:
            return False

    def _input_text(self, text: str):
        """텍스트 입력 (공백은 %s로 치환)"""
        escaped_text = text.replace(' ', '%s')
        self._adb_shell(f"input text \"{escaped_text}\"")

    def _save_failure_dump(self, error: str):
        """실패 시 UI 덤프 저장"""
        try:
            # UI 덤프 캡처
            subprocess.run(
                ['adb', '-s', self.device_id, 'shell', 'uiautomator', 'dump', '/sdcard/window_dump.xml'],
                capture_output=True,
                timeout=10
            )

            temp_xml = Path(f'./temp_{self.device_id[:8]}_failure.xml')
            result = subprocess.run(
                ['adb', '-s', self.device_id, 'pull', '/sdcard/window_dump.xml', str(temp_xml)],
                capture_output=True,
                timeout=10
            )

            if result.returncode == 0 and temp_xml.exists():
                # 실패 덤프 저장
                save_ui_dump(
                    device_id=self.device_id,
                    app="nekobox",
                    screen=self.current_screen,
                    xml_path=temp_xml,
                    success=False,
                    operation=self.current_operation,
                    error=error,
                    method="hybrid"
                )

                temp_xml.unlink()

        except Exception as e:
            self.logger.debug(f"실패 덤프 저장 실패: {e}")


def test_hybrid_creator():
    """Hybrid 생성기 테스트"""
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).parent.parent.parent))

    from phoneboard_manager import PhoneBoardManager

    logger = AppLogger()
    phoneboard = PhoneBoardManager(logger)

    device_ids = phoneboard.scan_devices()
    if not device_ids:
        print("[ERROR] 연결된 디바이스가 없습니다!")
        return

    print(f"[FOUND] {len(device_ids)}대 디바이스 발견")
    device_id = device_ids[0]

    creator = HybridNekoBoxProfileCreator(device_id)

    profile = SimpleProxyProfile(
        name="Test_Hybrid",
        server="211.254.24.43",
        port=4043,
        username="nicegolf",
        password="1234"
    )

    print("\n" + "=" * 60)
    print("[TEST] Hybrid 프로필 생성기 테스트")
    print("=" * 60)

    success = creator.create_profile(profile)

    print("\n" + "=" * 60)
    print(f"[RESULT] {'✅ 성공' if success else '❌ 실패'}")
    print("=" * 60)


if __name__ == "__main__":
    test_hybrid_creator()
