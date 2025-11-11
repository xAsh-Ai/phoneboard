"""
NekoBox VPN 자동 활성화/비활성화 컨트롤러
UI Automator 기반으로 VPN 연결을 자동으로 제어하고 모니터링
"""

import subprocess
import time
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import List, Dict, Optional, Tuple, Any
from enum import Enum

from adapters.app_logger import AppLogger


class VPNStatus(Enum):
    """VPN 연결 상태"""
    DISCONNECTED = "disconnected"
    CONNECTING = "connecting"
    CONNECTED = "connected"
    ERROR = "error"
    UNKNOWN = "unknown"


class NekoBoxVPNController:
    """NekoBox VPN 연결 자동화 컨트롤러"""

    def __init__(self, logger: AppLogger):
        self.logger = logger
        self.package_name = "moe.nb4a"
        self.main_activity = "io.nekohasekai.sagernet.ui.MainActivity"

    def get_profile_list(self, device_id: str) -> List[Dict[str, Any]]:
        """
        NekoBox에서 모든 프로필 목록 가져오기

        Returns:
            List[Dict]: [{"name": "프로필명", "index": 0}, ...]
        """
        try:
            self.logger.debug(f"[PROFILE] {device_id} 프로필 목록 가져오기")

            # NekoBox 실행 확인
            if not self._launch_nekobox(device_id):
                self.logger.error(f"[ERROR] {device_id} NekoBox 실행 실패")
                return []

            time.sleep(2)  # UI 로딩 대기

            # UI 계층 구조 덤프
            ui_xml = self._dump_ui_hierarchy(device_id)
            if not ui_xml:
                self.logger.warning(f"[WARNING] {device_id} UI 덤프 실패")
                return []

            profiles = []

            # 프로필 아이템 찾기 (여러 패턴 시도)
            # 패턴 1: TextView with text (프로필 이름)
            text_elements = ui_xml.findall(".//node[@class='android.widget.TextView']")

            profile_index = 0
            for element in text_elements:
                text = element.get('text', '').strip()

                # 프로필 이름 필터링 (빈 문자열, 시스템 UI 제외)
                if text and len(text) > 0:
                    # 시스템 UI 텍스트 제외
                    skip_texts = ['NekoBox', 'Profiles', '配置', '프로필', 'Add', '添加', 'Settings', '设置']
                    if text not in skip_texts:
                        # 중복 제거
                        if not any(p['name'] == text for p in profiles):
                            profiles.append({
                                'name': text,
                                'index': profile_index
                            })
                            profile_index += 1

            self.logger.debug(f"[PROFILE] {device_id} 발견된 프로필: {len(profiles)}개")
            for p in profiles:
                self.logger.debug(f"  - [{p['index']}] {p['name']}")

            return profiles

        except Exception as e:
            self.logger.error(f"[ERROR] {device_id} 프로필 목록 가져오기 실패: {e}")
            return []

    def find_profile_by_name(self, device_id: str, profile_name: str) -> Optional[int]:
        """
        프로필 이름으로 인덱스 찾기

        Args:
            device_id: 디바이스 ID
            profile_name: 찾을 프로필 이름

        Returns:
            프로필 인덱스 (찾지 못하면 None)
        """
        try:
            self.logger.debug(f"[PROFILE] {device_id} 프로필 '{profile_name}' 검색 중...")

            profiles = self.get_profile_list(device_id)

            # 정확히 일치하는 이름 찾기
            for profile in profiles:
                if profile['name'] == profile_name:
                    self.logger.info(f"[OK] {device_id} 프로필 발견: '{profile_name}' (인덱스: {profile['index']})")
                    return profile['index']

            # 부분 일치 시도 (PhoneBoard_ 프리픽스 있는 경우)
            for profile in profiles:
                if profile_name in profile['name'] or profile['name'] in profile_name:
                    self.logger.info(f"[OK] {device_id} 프로필 부분 일치: '{profile['name']}' (인덱스: {profile['index']})")
                    return profile['index']

            self.logger.warning(f"[WARNING] {device_id} 프로필 '{profile_name}'을 찾지 못함")
            return None

        except Exception as e:
            self.logger.error(f"[ERROR] {device_id} 프로필 검색 실패: {e}")
            return None

    def activate_vpn(
        self,
        device_id: str,
        profile_index: int = 0,
        timeout: int = 30
    ) -> bool:
        """VPN 자동 활성화"""
        try:
            self.logger.info(f"[VPN] {device_id} NekoBox VPN 활성화 시작")

            # 1단계: NekoBox 실행
            if not self._launch_nekobox(device_id):
                self.logger.error(f"[ERROR] {device_id} NekoBox 실행 실패")
                return False

            time.sleep(3)  # UI 로딩 대기

            # 2단계: 프로필 선택 (선택적)
            if profile_index > 0:
                if not self._select_profile(device_id, profile_index):
                    self.logger.warning(f"[WARNING] {device_id} 프로필 선택 실패, 기본 프로필 사용")

            time.sleep(1)

            # 3단계: 연결 버튼 클릭
            if not self._tap_connect_button(device_id):
                self.logger.error(f"[ERROR] {device_id} 연결 버튼 클릭 실패")
                return False

            time.sleep(2)

            # 4단계: VPN 권한 요청 다이얼로그 처리
            if not self._handle_vpn_permission_dialog(device_id):
                self.logger.warning(f"[WARNING] {device_id} VPN 권한 다이얼로그 처리 실패")
                # 다이얼로그가 없을 수도 있으므로 계속 진행

            # 5단계: 연결 대기 및 확인
            start_time = time.time()
            while time.time() - start_time < timeout:
                status = self.get_vpn_status(device_id)

                if status == VPNStatus.CONNECTED:
                    self.logger.info(f"[OK] {device_id} VPN 연결 성공")
                    return True
                elif status == VPNStatus.ERROR:
                    self.logger.error(f"[ERROR] {device_id} VPN 연결 오류")
                    return False

                time.sleep(2)

            self.logger.error(f"[ERROR] {device_id} VPN 연결 타임아웃 ({timeout}초)")
            return False

        except Exception as e:
            self.logger.error(f"[ERROR] {device_id} VPN 활성화 예외: {e}")
            return False

    def deactivate_vpn(self, device_id: str) -> bool:
        """VPN 비활성화"""
        try:
            self.logger.info(f"[VPN] {device_id} NekoBox VPN 비활성화 시작")

            # 1단계: NekoBox 실행
            if not self._launch_nekobox(device_id):
                self.logger.error(f"[ERROR] {device_id} NekoBox 실행 실패")
                return False

            time.sleep(3)

            # 2단계: 연결 해제 버튼 클릭
            if not self._tap_disconnect_button(device_id):
                self.logger.error(f"[ERROR] {device_id} 연결 해제 버튼 클릭 실패")
                return False

            time.sleep(2)

            # 3단계: 연결 해제 확인
            status = self.get_vpn_status(device_id)
            if status == VPNStatus.DISCONNECTED:
                self.logger.info(f"[OK] {device_id} VPN 연결 해제 성공")
                return True
            else:
                self.logger.warning(f"[WARNING] {device_id} VPN 연결 해제 미확인")
                return False

        except Exception as e:
            self.logger.error(f"[ERROR] {device_id} VPN 비활성화 예외: {e}")
            return False

    def get_vpn_status(self, device_id: str) -> VPNStatus:
        """VPN 연결 상태 확인"""
        try:
            # 방법 1: 시스템 VPN 인터페이스 확인
            vpn_interface_check = self._check_vpn_interface(device_id)
            if vpn_interface_check:
                return VPNStatus.CONNECTED

            # 방법 2: NekoBox UI 상태 확인
            ui_status = self._check_ui_connection_status(device_id)
            if ui_status is not None:
                return ui_status

            # 방법 3: dumpsys로 VPN 서비스 확인
            vpn_service_check = self._check_vpn_service(device_id)
            if vpn_service_check:
                return VPNStatus.CONNECTED

            return VPNStatus.DISCONNECTED

        except Exception as e:
            self.logger.debug(f"VPN 상태 확인 예외: {e}")
            return VPNStatus.UNKNOWN

    def _check_vpn_interface(self, device_id: str) -> bool:
        """VPN 인터페이스 존재 확인 (tun0)"""
        try:
            cmd = 'shell ifconfig'
            result = self._adb_command(device_id, cmd)

            if result.returncode == 0:
                # tun0 또는 ppp0 인터페이스 확인
                return 'tun0' in result.stdout or 'ppp0' in result.stdout

            return False

        except Exception:
            return False

    def _check_vpn_service(self, device_id: str) -> bool:
        """VPN 서비스 실행 상태 확인"""
        try:
            cmd = 'shell dumpsys connectivity'
            result = self._adb_command(device_id, cmd)

            if result.returncode == 0:
                # VPN 관련 정보 확인
                return 'VPN' in result.stdout and 'CONNECTED' in result.stdout

            return False

        except Exception:
            return False

    def _check_ui_connection_status(self, device_id: str) -> Optional[VPNStatus]:
        """UI에서 연결 상태 확인"""
        try:
            ui_xml = self._dump_ui_hierarchy(device_id)
            if not ui_xml:
                return None

            # "Connected" 또는 "연결됨" 텍스트 찾기
            connected_patterns = [
                'Connected',
                'connected',
                '연결됨',
                'CONNECTED',
            ]

            for pattern in connected_patterns:
                element = self._find_element_by_text(ui_xml, pattern)
                if element is not None:
                    return VPNStatus.CONNECTED

            # "Connecting" 또는 "연결 중" 텍스트 찾기
            connecting_patterns = [
                'Connecting',
                'connecting',
                '연결 중',
                '연결중',
            ]

            for pattern in connecting_patterns:
                element = self._find_element_by_text(ui_xml, pattern)
                if element is not None:
                    return VPNStatus.CONNECTING

            # "Error" 또는 "오류" 텍스트 찾기
            error_patterns = [
                'Error',
                'error',
                '오류',
                'Failed',
                'failed',
                '실패',
            ]

            for pattern in error_patterns:
                element = self._find_element_by_text(ui_xml, pattern)
                if element is not None:
                    return VPNStatus.ERROR

            return VPNStatus.DISCONNECTED

        except Exception:
            return None

    def _launch_nekobox(self, device_id: str) -> bool:
        """NekoBox 앱 실행"""
        try:
            cmd = f"shell am start -n {self.package_name}/{self.main_activity}"
            result = self._adb_command(device_id, cmd)

            if result.returncode == 0:
                self.logger.debug(f"[OK] {device_id} NekoBox 실행")
                return True
            else:
                self.logger.error(f"[ERROR] {device_id} NekoBox 실행 실패: {result.stderr}")
                return False

        except Exception as e:
            self.logger.error(f"[ERROR] {device_id} NekoBox 실행 예외: {e}")
            return False

    def _select_profile(self, device_id: str, profile_index: int) -> bool:
        """프로필 선택 (리스트에서 특정 인덱스)"""
        try:
            ui_xml = self._dump_ui_hierarchy(device_id)
            if not ui_xml:
                return False

            # 프로필 리스트 아이템 찾기
            list_items = ui_xml.findall(".//node[@class='android.widget.LinearLayout']")

            if profile_index < len(list_items):
                target_item = list_items[profile_index]
                bounds = self._parse_bounds(target_item.get('bounds', ''))
                if bounds:
                    center_x, center_y = self._get_center(bounds)
                    if self._tap_coordinates(device_id, center_x, center_y):
                        self.logger.debug(f"[OK] {device_id} 프로필 {profile_index} 선택 성공")
                        return True

            self.logger.warning(f"[WARNING] {device_id} 프로필 {profile_index} 선택 실패")
            return False

        except Exception as e:
            self.logger.debug(f"프로필 선택 예외: {e}")
            return False

    def _tap_connect_button(self, device_id: str) -> bool:
        """연결 버튼 클릭"""
        try:
            ui_xml = self._dump_ui_hierarchy(device_id)
            if not ui_xml:
                return False

            # 연결 버튼 패턴
            connect_button_patterns = [
                {'text': 'Connect'},
                {'text': 'connect'},
                {'text': '연결'},
                {'text': 'START'},
                {'text': 'Start'},
                {'content-desc': 'Connect'},
                {'content-desc': 'connect'},
                {'resource-id': f'{self.package_name}:id/connect_button'},
                {'resource-id': f'{self.package_name}:id/fab_connect'},
            ]

            for pattern in connect_button_patterns:
                element = self._find_element(ui_xml, pattern)
                if element is not None:
                    bounds = self._parse_bounds(element.get('bounds', ''))
                    if bounds:
                        center_x, center_y = self._get_center(bounds)
                        if self._tap_coordinates(device_id, center_x, center_y):
                            self.logger.debug(f"[OK] {device_id} 연결 버튼 클릭 성공")
                            return True

            # 패턴으로 찾지 못한 경우, FloatingActionButton 찾기
            fab_buttons = ui_xml.findall(".//node[@class='com.google.android.material.floatingactionbutton.FloatingActionButton']")
            if fab_buttons:
                fab = fab_buttons[0]
                bounds = self._parse_bounds(fab.get('bounds', ''))
                if bounds:
                    center_x, center_y = self._get_center(bounds)
                    if self._tap_coordinates(device_id, center_x, center_y):
                        self.logger.debug(f"[OK] {device_id} FAB 연결 버튼 클릭 성공")
                        return True

            # 기본 좌표 시도 (우측 하단 FAB 위치)
            self.logger.warning(f"[WARNING] {device_id} 연결 버튼을 찾지 못함, 기본 좌표 시도")
            return self._tap_coordinates(device_id, 900, 1800)

        except Exception as e:
            self.logger.error(f"[ERROR] {device_id} 연결 버튼 클릭 예외: {e}")
            return False

    def _tap_disconnect_button(self, device_id: str) -> bool:
        """연결 해제 버튼 클릭"""
        try:
            ui_xml = self._dump_ui_hierarchy(device_id)
            if not ui_xml:
                return False

            # 연결 해제 버튼 패턴
            disconnect_button_patterns = [
                {'text': 'Disconnect'},
                {'text': 'disconnect'},
                {'text': '연결 해제'},
                {'text': 'STOP'},
                {'text': 'Stop'},
                {'content-desc': 'Disconnect'},
                {'content-desc': 'disconnect'},
                {'resource-id': f'{self.package_name}:id/disconnect_button'},
                {'resource-id': f'{self.package_name}:id/fab_disconnect'},
            ]

            for pattern in disconnect_button_patterns:
                element = self._find_element(ui_xml, pattern)
                if element is not None:
                    bounds = self._parse_bounds(element.get('bounds', ''))
                    if bounds:
                        center_x, center_y = self._get_center(bounds)
                        if self._tap_coordinates(device_id, center_x, center_y):
                            self.logger.debug(f"[OK] {device_id} 연결 해제 버튼 클릭 성공")
                            return True

            # FAB 버튼 시도 (연결된 상태에서는 같은 FAB가 disconnect 역할)
            fab_buttons = ui_xml.findall(".//node[@class='com.google.android.material.floatingactionbutton.FloatingActionButton']")
            if fab_buttons:
                fab = fab_buttons[0]
                bounds = self._parse_bounds(fab.get('bounds', ''))
                if bounds:
                    center_x, center_y = self._get_center(bounds)
                    if self._tap_coordinates(device_id, center_x, center_y):
                        self.logger.debug(f"[OK] {device_id} FAB 연결 해제 버튼 클릭 성공")
                        return True

            self.logger.warning(f"[WARNING] {device_id} 연결 해제 버튼을 찾지 못함")
            return False

        except Exception as e:
            self.logger.error(f"[ERROR] {device_id} 연결 해제 버튼 클릭 예외: {e}")
            return False

    def _handle_vpn_permission_dialog(self, device_id: str, timeout: int = 10) -> bool:
        """VPN 권한 요청 다이얼로그 자동 승인"""
        try:
            self.logger.debug(f"[DIALOG] {device_id} VPN 권한 다이얼로그 대기 중...")

            start_time = time.time()
            while time.time() - start_time < timeout:
                ui_xml = self._dump_ui_hierarchy(device_id)
                if not ui_xml:
                    time.sleep(1)
                    continue

                # "OK" 또는 "확인" 버튼 찾기
                ok_button_patterns = [
                    {'text': 'OK'},
                    {'text': 'Ok'},
                    {'text': 'ok'},
                    {'text': '확인'},
                    {'text': '동의'},
                    {'text': 'Allow'},
                    {'text': 'ALLOW'},
                    {'resource-id': 'android:id/button1'},  # AlertDialog OK 버튼
                    {'resource-id': 'com.android.systemui:id/ok'},
                ]

                for pattern in ok_button_patterns:
                    element = self._find_element(ui_xml, pattern)
                    if element is not None:
                        # VPN 관련 다이얼로그인지 확인
                        dialog_text = self._get_dialog_text(ui_xml)
                        if 'VPN' in dialog_text or 'vpn' in dialog_text or '연결' in dialog_text:
                            bounds = self._parse_bounds(element.get('bounds', ''))
                            if bounds:
                                center_x, center_y = self._get_center(bounds)
                                if self._tap_coordinates(device_id, center_x, center_y):
                                    self.logger.info(f"[OK] {device_id} VPN 권한 다이얼로그 승인 성공")
                                    return True

                time.sleep(1)

            self.logger.debug(f"[TIMEOUT] {device_id} VPN 권한 다이얼로그 타임아웃 (다이얼로그 없을 수 있음)")
            return False

        except Exception as e:
            self.logger.debug(f"VPN 권한 다이얼로그 처리 예외: {e}")
            return False

    def _get_dialog_text(self, ui_xml: ET.Element) -> str:
        """다이얼로그의 모든 텍스트 추출"""
        try:
            all_text = []

            # 모든 TextView 요소의 텍스트 수집
            for element in ui_xml.iter():
                text = element.get('text', '')
                if text:
                    all_text.append(text)

            return ' '.join(all_text)

        except Exception:
            return ''

    def activate_all_devices(
        self,
        device_ids: List[str],
        profile_index: int = 0
    ) -> Dict[str, bool]:
        """모든 디바이스 VPN 일괄 활성화"""
        try:
            self.logger.info(f"[BATCH] {len(device_ids)}대 디바이스 VPN 일괄 활성화")
            self.logger.info("=" * 60)

            results = {}

            for i, device_id in enumerate(device_ids, 1):
                self.logger.info(f"[{i}/{len(device_ids)}] {device_id} VPN 활성화 중...")

                try:
                    success = self.activate_vpn(device_id, profile_index)
                    results[device_id] = success

                    if success:
                        self.logger.info(f"[OK] [{i}/{len(device_ids)}] {device_id} 성공")
                    else:
                        self.logger.error(f"[FAIL] [{i}/{len(device_ids)}] {device_id} 실패")

                except Exception as e:
                    self.logger.error(f"[ERROR] [{i}/{len(device_ids)}] {device_id} 예외: {e}")
                    results[device_id] = False

                time.sleep(2)  # 디바이스 간 활성화 간격

            # 결과 요약
            success_count = sum(results.values())
            self.logger.info(f"\n[STATS] VPN 활성화 완료: {success_count}/{len(device_ids)}대 성공")

            return results

        except Exception as e:
            self.logger.error(f"[ERROR] 일괄 활성화 실패: {e}")
            return {}

    def deactivate_all_devices(self, device_ids: List[str]) -> Dict[str, bool]:
        """모든 디바이스 VPN 일괄 비활성화"""
        try:
            self.logger.info(f"[BATCH] {len(device_ids)}대 디바이스 VPN 일괄 비활성화")
            self.logger.info("=" * 60)

            results = {}

            for i, device_id in enumerate(device_ids, 1):
                self.logger.info(f"[{i}/{len(device_ids)}] {device_id} VPN 비활성화 중...")

                try:
                    success = self.deactivate_vpn(device_id)
                    results[device_id] = success

                    if success:
                        self.logger.info(f"[OK] [{i}/{len(device_ids)}] {device_id} 성공")
                    else:
                        self.logger.error(f"[FAIL] [{i}/{len(device_ids)}] {device_id} 실패")

                except Exception as e:
                    self.logger.error(f"[ERROR] [{i}/{len(device_ids)}] {device_id} 예외: {e}")
                    results[device_id] = False

                time.sleep(1)  # 디바이스 간 비활성화 간격

            # 결과 요약
            success_count = sum(results.values())
            self.logger.info(f"\n[STATS] VPN 비활성화 완료: {success_count}/{len(device_ids)}대 성공")

            return results

        except Exception as e:
            self.logger.error(f"[ERROR] 일괄 비활성화 실패: {e}")
            return {}

    def get_all_devices_status(self, device_ids: List[str]) -> Dict[str, VPNStatus]:
        """모든 디바이스 VPN 상태 확인"""
        try:
            self.logger.info(f"[CHECK] {len(device_ids)}대 디바이스 VPN 상태 확인")
            self.logger.info("=" * 60)

            statuses = {}

            for i, device_id in enumerate(device_ids, 1):
                try:
                    status = self.get_vpn_status(device_id)
                    statuses[device_id] = status

                    status_emoji = {
                        VPNStatus.CONNECTED: "[OK]",
                        VPNStatus.CONNECTING: "[WAIT]",
                        VPNStatus.DISCONNECTED: "[OFF]",
                        VPNStatus.ERROR: "[ERROR]",
                        VPNStatus.UNKNOWN: "[?]",
                    }.get(status, "[?]")

                    self.logger.info(f"[{i}/{len(device_ids)}] {device_id}: {status_emoji} {status.value}")

                except Exception as e:
                    self.logger.error(f"[ERROR] [{i}/{len(device_ids)}] {device_id} 상태 확인 예외: {e}")
                    statuses[device_id] = VPNStatus.UNKNOWN

            return statuses

        except Exception as e:
            self.logger.error(f"[ERROR] 상태 확인 실패: {e}")
            return {}

    # ========== UI Automator 유틸리티 메서드 ==========

    def _dump_ui_hierarchy(self, device_id: str) -> Optional[ET.Element]:
        """UI 계층 구조 덤프"""
        try:
            dump_cmd = 'shell uiautomator dump /sdcard/window_dump.xml'
            result = self._adb_command(device_id, dump_cmd)

            if result.returncode != 0:
                return None

            pull_cmd = 'pull /sdcard/window_dump.xml'
            temp_xml = Path(f'./temp_{device_id[:8]}_vpn_ui.xml')

            result = subprocess.run(
                ['adb', '-s', device_id] + pull_cmd.split(),
                capture_output=True,
                text=True,
                timeout=10
            )

            if result.returncode == 0 and temp_xml.exists():
                tree = ET.parse(temp_xml)
                root = tree.getroot()
                temp_xml.unlink()
                return root

            return None

        except Exception as e:
            self.logger.debug(f"UI 덤프 실패: {e}")
            return None

    def _find_element(self, root: ET.Element, pattern: Dict[str, str]) -> Optional[ET.Element]:
        """UI 요소 찾기"""
        try:
            for key, value in pattern.items():
                if key == 'text':
                    elements = root.findall(f".//node[@text='{value}']")
                elif key == 'content-desc':
                    elements = root.findall(f".//node[@content-desc='{value}']")
                elif key == 'resource-id':
                    elements = root.findall(f".//node[@resource-id='{value}']")
                else:
                    continue

                if elements:
                    return elements[0]

            return None

        except Exception:
            return None

    def _find_element_by_text(self, root: ET.Element, text: str) -> Optional[ET.Element]:
        """텍스트로 UI 요소 찾기"""
        try:
            elements = root.findall(f".//node[@text='{text}']")
            return elements[0] if elements else None
        except Exception:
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

    def _tap_coordinates(self, device_id: str, x: int, y: int) -> bool:
        """특정 좌표 터치"""
        try:
            cmd = f'shell input tap {x} {y}'
            result = self._adb_command(device_id, cmd)
            return result.returncode == 0
        except:
            return False

    def _adb_command(self, device_id: str, command: str) -> subprocess.CompletedProcess:
        """ADB 명령어 실행"""
        try:
            adb_path = self._get_adb_path()
            full_command = [adb_path, '-s', device_id] + command.split()

            return subprocess.run(
                full_command,
                capture_output=True,
                text=True,
                timeout=30
            )

        except Exception as e:
            self.logger.debug(f"ADB 명령어 실행 실패: {e}")
            return subprocess.CompletedProcess([], 1, "", str(e))

    def _get_adb_path(self) -> str:
        """ADB 경로 반환"""
        possible_paths = [
            r"C:\Program Files\Laixi\tools\platform-tools\adb.exe",
            r"C:\Android\platform-tools\adb.exe",
            "adb"
        ]

        for path in possible_paths:
            if Path(path).exists() or path == "adb":
                return path

        raise FileNotFoundError("ADB not found")


def main():
    """메인 실행 함수"""
    from adapters.app_logger import AppLogger
    from phoneboard_manager import PhoneBoardManager

    logger = AppLogger()
    phoneboard = PhoneBoardManager(logger)
    vpn_controller = NekoBoxVPNController(logger)

    print("[VPN] NekoBox VPN 자동 제어 시스템")
    print("=" * 60)

    # 연결된 디바이스 확인
    device_ids = phoneboard.scan_devices()

    if not device_ids:
        print("[ERROR] 연결된 디바이스가 없습니다!")
        return

    print(f"[DEVICE] {len(device_ids)}대 디바이스 발견")

    # 작업 선택
    print("\n[SELECT] 작업을 선택하세요:")
    print("  [1] 모든 디바이스 VPN 활성화")
    print("  [2] 모든 디바이스 VPN 비활성화")
    print("  [3] 모든 디바이스 VPN 상태 확인")
    print("  [4] 특정 디바이스 VPN 활성화")
    print("  [5] 특정 디바이스 VPN 비활성화")

    choice = input("\n선택하세요 (1-5): ").strip()

    if choice == "1":
        # 모든 디바이스 VPN 활성화
        results = vpn_controller.activate_all_devices(device_ids)

        success_count = sum(results.values())
        if success_count == len(device_ids):
            print("\n[OK] 모든 디바이스 VPN 활성화 완료!")
        else:
            print(f"\n[WARNING] 일부 실패: {success_count}/{len(device_ids)}대 성공")

    elif choice == "2":
        # 모든 디바이스 VPN 비활성화
        results = vpn_controller.deactivate_all_devices(device_ids)

        success_count = sum(results.values())
        print(f"\n[STATS] {success_count}/{len(device_ids)}대 VPN 비활성화 완료")

    elif choice == "3":
        # VPN 상태 확인
        statuses = vpn_controller.get_all_devices_status(device_ids)

        connected_count = sum(1 for s in statuses.values() if s == VPNStatus.CONNECTED)
        print(f"\n[STATS] VPN 연결 상태: {connected_count}/{len(device_ids)}대 연결됨")

    elif choice == "4":
        # 특정 디바이스 VPN 활성화
        print("\n[DEVICE] 디바이스 목록:")
        for i, device_id in enumerate(device_ids, 1):
            print(f"  [{i}] {device_id}")

        try:
            idx = int(input(f"\n디바이스 선택 (1-{len(device_ids)}): ").strip()) - 1
            if 0 <= idx < len(device_ids):
                selected_device = device_ids[idx]
                print(f"\n[VPN] {selected_device} VPN 활성화 중...")

                if vpn_controller.activate_vpn(selected_device):
                    print("[OK] VPN 활성화 성공!")
                else:
                    print("[ERROR] VPN 활성화 실패")
            else:
                print("[ERROR] 잘못된 선택입니다")
        except ValueError:
            print("[ERROR] 숫자를 입력하세요")

    elif choice == "5":
        # 특정 디바이스 VPN 비활성화
        print("\n[DEVICE] 디바이스 목록:")
        for i, device_id in enumerate(device_ids, 1):
            print(f"  [{i}] {device_id}")

        try:
            idx = int(input(f"\n디바이스 선택 (1-{len(device_ids)}): ").strip()) - 1
            if 0 <= idx < len(device_ids):
                selected_device = device_ids[idx]
                print(f"\n[VPN] {selected_device} VPN 비활성화 중...")

                if vpn_controller.deactivate_vpn(selected_device):
                    print("[OK] VPN 비활성화 성공!")
                else:
                    print("[ERROR] VPN 비활성화 실패")
            else:
                print("[ERROR] 잘못된 선택입니다")
        except ValueError:
            print("[ERROR] 숫자를 입력하세요")

    else:
        print("[ERROR] 잘못된 선택입니다")


if __name__ == "__main__":
    main()
