"""
NekoBox 프로필 자동 구성 관리 시스템
UI Automator 기반으로 프록시 프로필을 자동으로 설정하고 관리
"""

import subprocess
import time
import json
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass

from adapters.app_logger import AppLogger


@dataclass
class ProxyProfile:
    """프록시 프로필 데이터 클래스"""
    name: str
    proxy_type: str  # socks, http, https
    server: str
    port: int
    username: Optional[str] = None
    password: Optional[str] = None


class NekoBoxProfileManager:
    """NekoBox 프로필 자동 구성 및 관리"""

    def __init__(self, logger: AppLogger):
        self.logger = logger
        self.package_name = "moe.nb4a"
        self.main_activity = "io.nekohasekai.sagernet.ui.MainActivity"

    def configure_proxy_profile(
        self,
        device_id: str,
        profile: ProxyProfile,
        method: str = "ui_automator"
    ) -> bool:
        """프록시 프로필 자동 구성"""
        try:
            self.logger.info(f"[CONFIG] {device_id} NekoBox 프로필 구성 시작: {profile.name}")

            if method == "ui_automator":
                return self._configure_via_ui_automator(device_id, profile)
            elif method == "config_file":
                return self._configure_via_config_file(device_id, profile)
            else:
                self.logger.error(f"[ERROR] 지원하지 않는 구성 방법: {method}")
                return False

        except Exception as e:
            self.logger.error(f"[ERROR] {device_id} 프로필 구성 실패: {e}")
            return False

    def _configure_via_ui_automator(self, device_id: str, profile: ProxyProfile) -> bool:
        """UI Automator를 통한 프로필 구성"""
        try:
            self.logger.info(f"[UI] {device_id} UI Automator 방식 프로필 구성")

            # 1단계: NekoBox 실행
            if not self._launch_nekobox(device_id):
                self.logger.error(f"[ERROR] {device_id} NekoBox 실행 실패")
                return False

            time.sleep(3)  # UI 로딩 대기

            # 2단계: 새 프로필 추가 버튼 찾기 및 클릭
            if not self._tap_add_profile_button(device_id):
                self.logger.error(f"[ERROR] {device_id} 추가 버튼 클릭 실패")
                return False

            time.sleep(2)

            # 3단계: Manual Input 선택
            if not self._select_manual_input(device_id):
                self.logger.error(f"[ERROR] {device_id} Manual Input 선택 실패")
                return False

            time.sleep(2)

            # 4단계: 프록시 타입 선택 (SOCKS/HTTP)
            if not self._select_proxy_type(device_id, profile.proxy_type):
                self.logger.error(f"[ERROR] {device_id} 프록시 타입 선택 실패")
                return False

            time.sleep(2)

            # 5단계: 서버 정보 입력
            if not self._input_server_details(device_id, profile):
                self.logger.error(f"[ERROR] {device_id} 서버 정보 입력 실패")
                return False

            time.sleep(2)

            # 6단계: 저장
            if not self._save_profile(device_id):
                self.logger.error(f"[ERROR] {device_id} 프로필 저장 실패")
                return False

            self.logger.info(f"[OK] {device_id} 프로필 구성 완료: {profile.name}")
            return True

        except Exception as e:
            self.logger.error(f"[ERROR] {device_id} UI 자동화 실패: {e}")
            return False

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

    def _tap_add_profile_button(self, device_id: str) -> bool:
        """새 프로필 추가 버튼 클릭 (우측 상단 메뉴)"""
        try:
            # UI 계층 구조 덤프
            ui_xml = self._dump_ui_hierarchy(device_id)
            if not ui_xml:
                return False

            # 우측 상단 메뉴 버튼 찾기 (더보기 버튼)
            # 중국어: "更多选项" (더 많은 옵션)
            menu_button_patterns = [
                {'content-desc': '更多选项'},
                {'content-desc': 'More options'},
                {'resource-id': f'{self.package_name}:id/action_misc'},
            ]

            for pattern in menu_button_patterns:
                element = self._find_element(ui_xml, pattern)
                if element is not None:
                    bounds = self._parse_bounds(element.get('bounds', ''))
                    if bounds:
                        center_x, center_y = self._get_center(bounds)
                        if self._tap_coordinates(device_id, center_x, center_y):
                            self.logger.debug(f"[OK] {device_id} 메뉴 버튼 클릭 성공")
                            time.sleep(1)

                            # 서브메뉴에서 "添加服务器配置" (서버 구성 추가) 클릭
                            ui_xml = self._dump_ui_hierarchy(device_id)
                            if ui_xml:
                                add_config_patterns = [
                                    {'text': '添加服务器配置'},
                                    {'text': 'Add server configuration'},
                                ]

                                for config_pattern in add_config_patterns:
                                    config_element = self._find_element(ui_xml, config_pattern)
                                    if config_element is not None:
                                        bounds = self._parse_bounds(config_element.get('bounds', ''))
                                        if bounds:
                                            cx, cy = self._get_center(bounds)
                                            if self._tap_coordinates(device_id, cx, cy):
                                                self.logger.debug(f"[OK] {device_id} 서버 구성 추가 클릭 성공")
                                                time.sleep(1)
                                                return True

                            return True

            # 패턴으로 찾지 못한 경우 기본 좌표 시도 (우측 상단)
            self.logger.warning(f"[WARNING] {device_id} 메뉴 버튼을 찾지 못함, 기본 좌표 시도")
            # 우측 상단 메뉴 버튼 좌표
            if self._tap_coordinates(device_id, 1010, 182):
                time.sleep(1)
                # "添加服务器配置" 좌표
                if self._tap_coordinates(device_id, 667, 210):
                    time.sleep(1)
                    return True

            return False

        except Exception as e:
            self.logger.error(f"[ERROR] {device_id} 추가 버튼 클릭 예외: {e}")
            return False

    def _select_manual_input(self, device_id: str) -> bool:
        """Manual Input 옵션 선택 (手动输入)"""
        try:
            ui_xml = self._dump_ui_hierarchy(device_id)
            if not ui_xml:
                return False

            # "手动输入" (수동 입력) 텍스트 찾기
            manual_input_patterns = [
                {'text': '手动输入'},  # 중국어
                {'text': 'Manual input'},
                {'text': 'Manual Input'},
                {'text': 'manual input'},
                {'text': '수동 입력'},
            ]

            for pattern in manual_input_patterns:
                element = self._find_element(ui_xml, pattern)
                if element is not None:
                    bounds = self._parse_bounds(element.get('bounds', ''))
                    if bounds:
                        center_x, center_y = self._get_center(bounds)
                        if self._tap_coordinates(device_id, center_x, center_y):
                            self.logger.debug(f"[OK] {device_id} Manual Input 선택 성공")
                            return True

            # 패턴으로 찾지 못한 경우 기본 좌표 시도
            self.logger.warning(f"[WARNING] {device_id} Manual Input을 찾지 못함, 기본 좌표 시도")
            # "手动输入" 좌표 (bounds="[450,841][912,924]")
            if self._tap_coordinates(device_id, 681, 882):
                self.logger.debug(f"[OK] {device_id} Manual Input 좌표 클릭")
                return True

            self.logger.error(f"[ERROR] {device_id} Manual Input 옵션을 찾지 못함")
            return False

        except Exception as e:
            self.logger.error(f"[ERROR] {device_id} Manual Input 선택 예외: {e}")
            return False

    def _select_proxy_type(self, device_id: str, proxy_type: str) -> bool:
        """프록시 타입 선택 (SOCKS/HTTP)"""
        try:
            ui_xml = self._dump_ui_hierarchy(device_id)
            if not ui_xml:
                return False

            # 프록시 타입에 따른 텍스트 패턴
            if proxy_type.lower() == 'socks':
                type_patterns = [
                    {'text': 'SOCKS'},
                    {'text': 'Socks'},
                    {'text': 'socks'},
                ]
            elif proxy_type.lower() in ['http', 'https']:
                type_patterns = [
                    {'text': 'HTTP'},
                    {'text': 'Http'},
                    {'text': 'http'},
                ]
            else:
                self.logger.error(f"[ERROR] 지원하지 않는 프록시 타입: {proxy_type}")
                return False

            for pattern in type_patterns:
                element = self._find_element(ui_xml, pattern)
                if element is not None:
                    bounds = self._parse_bounds(element.get('bounds', ''))
                    if bounds:
                        center_x, center_y = self._get_center(bounds)
                        if self._tap_coordinates(device_id, center_x, center_y):
                            self.logger.debug(f"[OK] {device_id} {proxy_type} 타입 선택 성공")
                            return True

            self.logger.error(f"[ERROR] {device_id} {proxy_type} 타입을 찾지 못함")
            return False

        except Exception as e:
            self.logger.error(f"[ERROR] {device_id} 프록시 타입 선택 예외: {e}")
            return False

    def _input_server_details(self, device_id: str, profile: ProxyProfile) -> bool:
        """서버 정보 입력 (IP, Port, 인증 정보)"""
        try:
            # Server 필드 찾기 및 입력
            if not self._find_and_input_field(device_id, 'Server', profile.server):
                self.logger.error(f"[ERROR] {device_id} Server 필드 입력 실패")
                return False

            time.sleep(1)

            # Port 필드 찾기 및 입력
            if not self._find_and_input_field(device_id, 'Port', str(profile.port)):
                self.logger.error(f"[ERROR] {device_id} Port 필드 입력 실패")
                return False

            time.sleep(1)

            # Username/Password (선택적)
            if profile.username:
                self._find_and_input_field(device_id, 'Username', profile.username)
                time.sleep(1)

            if profile.password:
                self._find_and_input_field(device_id, 'Password', profile.password)
                time.sleep(1)

            self.logger.debug(f"[OK] {device_id} 서버 정보 입력 완료")
            return True

        except Exception as e:
            self.logger.error(f"[ERROR] {device_id} 서버 정보 입력 예외: {e}")
            return False

    def _find_and_input_field(self, device_id: str, field_name: str, value: str) -> bool:
        """특정 필드를 찾아서 값 입력"""
        try:
            ui_xml = self._dump_ui_hierarchy(device_id)
            if not ui_xml:
                return False

            # 필드 레이블 또는 힌트로 EditText 찾기
            field_patterns = [
                {'text': field_name},
                {'hint': field_name},
                {'content-desc': field_name},
            ]

            for pattern in field_patterns:
                element = self._find_element(ui_xml, pattern)
                if element is not None:
                    # EditText 요소인지 확인
                    if 'EditText' in element.get('class', ''):
                        bounds = self._parse_bounds(element.get('bounds', ''))
                        if bounds:
                            center_x, center_y = self._get_center(bounds)
                            # 클릭하여 포커스
                            self._tap_coordinates(device_id, center_x, center_y)
                            time.sleep(0.5)
                            # 텍스트 입력
                            self._input_text(device_id, value)
                            self.logger.debug(f"[OK] {device_id} {field_name} 필드 입력: {value}")
                            return True

            # 레이블로 찾지 못한 경우, 근처의 EditText 찾기
            edit_texts = ui_xml.findall(".//node[@class='android.widget.EditText']")
            for edit_text in edit_texts:
                hint = edit_text.get('hint', '').lower()
                text = edit_text.get('text', '').lower()
                if field_name.lower() in hint or field_name.lower() in text:
                    bounds = self._parse_bounds(edit_text.get('bounds', ''))
                    if bounds:
                        center_x, center_y = self._get_center(bounds)
                        self._tap_coordinates(device_id, center_x, center_y)
                        time.sleep(0.5)
                        self._input_text(device_id, value)
                        self.logger.debug(f"[OK] {device_id} {field_name} 필드 입력 (hint): {value}")
                        return True

            self.logger.warning(f"[WARNING] {device_id} {field_name} 필드를 찾지 못함")
            return False

        except Exception as e:
            self.logger.error(f"[ERROR] {device_id} {field_name} 필드 입력 예외: {e}")
            return False

    def _save_profile(self, device_id: str) -> bool:
        """프로필 저장"""
        try:
            ui_xml = self._dump_ui_hierarchy(device_id)
            if not ui_xml:
                return False

            # 저장 버튼 찾기
            save_button_patterns = [
                {'text': 'Save'},
                {'text': 'save'},
                {'text': '저장'},
                {'content-desc': 'Save'},
                {'resource-id': f'{self.package_name}:id/save'},
            ]

            for pattern in save_button_patterns:
                element = self._find_element(ui_xml, pattern)
                if element is not None:
                    bounds = self._parse_bounds(element.get('bounds', ''))
                    if bounds:
                        center_x, center_y = self._get_center(bounds)
                        if self._tap_coordinates(device_id, center_x, center_y):
                            self.logger.debug(f"[OK] {device_id} 프로필 저장 성공")
                            return True

            # 저장 버튼을 찾지 못한 경우 Back 버튼 시도 (자동 저장)
            self.logger.warning(f"[WARNING] {device_id} 저장 버튼을 찾지 못함, Back 버튼 시도")
            self._adb_command(device_id, 'shell input keyevent KEYCODE_BACK')
            return True

        except Exception as e:
            self.logger.error(f"[ERROR] {device_id} 프로필 저장 예외: {e}")
            return False

    def _configure_via_config_file(self, device_id: str, profile: ProxyProfile) -> bool:
        """설정 파일 직접 수정 방식 (Fallback)"""
        try:
            self.logger.info(f"[FILE] {device_id} 설정 파일 직접 수정 방식")

            # NekoBox 설정 파일 경로 탐색
            config_paths = [
                f'/data/data/{self.package_name}/shared_prefs/',
                f'/data/data/{self.package_name}/files/',
                f'/sdcard/Android/data/{self.package_name}/files/',
            ]

            # 설정 파일 탐색 (root 권한 필요할 수 있음)
            for config_path in config_paths:
                result = self._adb_command(device_id, f'shell ls {config_path}')
                if result.returncode == 0 and result.stdout:
                    self.logger.debug(f"[OK] {device_id} 설정 디렉토리 발견: {config_path}")
                    self.logger.debug(f"파일 목록:\n{result.stdout}")

            # 현재는 탐색만 수행 (실제 파일 수정은 root 권한 필요)
            self.logger.warning(f"[WARNING] {device_id} 설정 파일 수정은 root 권한 필요")
            self.logger.warning(f"[WARNING] UI Automator 방식 사용을 권장합니다")
            return False

        except Exception as e:
            self.logger.error(f"[ERROR] {device_id} 설정 파일 수정 실패: {e}")
            return False

    def configure_all_devices(
        self,
        device_ids: List[str],
        profile: ProxyProfile
    ) -> Dict[str, bool]:
        """모든 디바이스에 프로필 일괄 구성"""
        try:
            self.logger.info(f"[BATCH] {len(device_ids)}대 디바이스 프로필 일괄 구성")
            self.logger.info("=" * 60)

            results = {}

            for i, device_id in enumerate(device_ids, 1):
                self.logger.info(f"[{i}/{len(device_ids)}] {device_id} 프로필 구성 중...")

                try:
                    success = self.configure_proxy_profile(device_id, profile)
                    results[device_id] = success

                    if success:
                        self.logger.info(f"[OK] [{i}/{len(device_ids)}] {device_id} 성공")
                    else:
                        self.logger.error(f"[FAIL] [{i}/{len(device_ids)}] {device_id} 실패")

                except Exception as e:
                    self.logger.error(f"[ERROR] [{i}/{len(device_ids)}] {device_id} 예외: {e}")
                    results[device_id] = False

                time.sleep(2)  # 디바이스 간 구성 간격

            # 결과 요약
            success_count = sum(results.values())
            self.logger.info(f"\n[STATS] 프로필 구성 완료: {success_count}/{len(device_ids)}대 성공")

            return results

        except Exception as e:
            self.logger.error(f"[ERROR] 일괄 구성 실패: {e}")
            return {}

    def verify_profile_exists(self, device_id: str, profile_name: str) -> bool:
        """프로필이 존재하는지 확인"""
        try:
            # NekoBox 실행
            self._launch_nekobox(device_id)
            time.sleep(3)

            # UI 덤프
            ui_xml = self._dump_ui_hierarchy(device_id)
            if not ui_xml:
                return False

            # 프로필 이름 찾기
            profile_element = self._find_element(ui_xml, {'text': profile_name})
            if profile_element is not None:
                self.logger.debug(f"[OK] {device_id} 프로필 '{profile_name}' 존재 확인")
                return True

            self.logger.debug(f"[NOT FOUND] {device_id} 프로필 '{profile_name}' 없음")
            return False

        except Exception as e:
            self.logger.error(f"[ERROR] {device_id} 프로필 확인 예외: {e}")
            return False

    # ========== UI Automator 유틸리티 메서드 ==========

    def _dump_ui_hierarchy(self, device_id: str) -> Optional[ET.Element]:
        """UI 계층 구조 덤프"""
        try:
            # UI 덤프 실행
            dump_cmd = 'shell uiautomator dump /sdcard/window_dump.xml'
            result = self._adb_command(device_id, dump_cmd)

            if result.returncode != 0:
                return None

            # XML 파일 가져오기
            pull_cmd = 'pull /sdcard/window_dump.xml'
            temp_xml = Path(f'./temp_{device_id[:8]}_ui.xml')

            result = subprocess.run(
                ['adb', '-s', device_id] + pull_cmd.split(),
                capture_output=True,
                text=True,
                timeout=10
            )

            if result.returncode == 0 and temp_xml.exists():
                # XML 파싱
                tree = ET.parse(temp_xml)
                root = tree.getroot()

                # 임시 파일 삭제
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
                # XPath 쿼리 생성
                if key == 'text':
                    elements = root.findall(f".//node[@text='{value}']")
                elif key == 'content-desc':
                    elements = root.findall(f".//node[@content-desc='{value}']")
                elif key == 'resource-id':
                    elements = root.findall(f".//node[@resource-id='{value}']")
                elif key == 'hint':
                    elements = root.findall(f".//node[@hint='{value}']")
                else:
                    continue

                if elements:
                    return elements[0]

            return None

        except Exception:
            return None

    def _parse_bounds(self, bounds_str: str) -> Optional[Tuple[int, int, int, int]]:
        """bounds 문자열 파싱 '[x1,y1][x2,y2]'"""
        try:
            # '[540,120][1080,240]' -> (540, 120, 1080, 240)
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

    def _input_text(self, device_id: str, text: str) -> bool:
        """텍스트 입력 (공백은 %s로 치환)"""
        try:
            # 공백을 %s로 치환
            escaped_text = text.replace(' ', '%s')
            cmd = f'shell input text "{escaped_text}"'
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
    profile_manager = NekoBoxProfileManager(logger)

    print("[CONFIG] NekoBox 프로필 자동 구성 시스템")
    print("=" * 60)

    # 연결된 디바이스 확인
    device_ids = phoneboard.scan_devices()

    if not device_ids:
        print("[ERROR] 연결된 디바이스가 없습니다!")
        return

    print(f"[DEVICE] {len(device_ids)}대 디바이스 발견")

    # 프록시 프로필 정보 입력
    print("\n[INPUT] 프록시 프로필 정보를 입력하세요:")
    profile_name = input("프로필 이름 (기본: PhoneBoard_Proxy): ").strip() or "PhoneBoard_Proxy"
    proxy_type = input("프록시 타입 (socks/http, 기본: socks): ").strip().lower() or "socks"
    server = input("프록시 서버 IP: ").strip()
    port = input("프록시 포트 (기본: 1080): ").strip() or "1080"

    if not server:
        print("[ERROR] 프록시 서버 IP는 필수입니다!")
        return

    # ProxyProfile 객체 생성
    profile = ProxyProfile(
        name=profile_name,
        proxy_type=proxy_type,
        server=server,
        port=int(port)
    )

    print(f"\n[PROFILE] 프로필 정보:")
    print(f"  이름: {profile.name}")
    print(f"  타입: {profile.proxy_type}")
    print(f"  서버: {profile.server}:{profile.port}")

    # 구성 방식 선택
    print("\n[SELECT] 구성 방식:")
    print("  [1] UI Automator (권장)")
    print("  [2] 설정 파일 직접 수정 (root 필요)")
    print("  [3] 특정 디바이스만 구성")

    choice = input("\n선택하세요 (1-3): ").strip()

    if choice == "1":
        # 모든 디바이스 UI Automator 방식
        results = profile_manager.configure_all_devices(device_ids, profile)

        success_count = sum(results.values())
        if success_count == len(device_ids):
            print("\n[OK] 모든 디바이스 프로필 구성 완료!")
        else:
            print(f"\n[WARNING] 일부 실패: {success_count}/{len(device_ids)}대 성공")

    elif choice == "2":
        # 설정 파일 방식
        print("\n[WARNING] 설정 파일 직접 수정은 root 권한이 필요합니다.")
        print("[WARNING] UI Automator 방식을 권장합니다.")

    elif choice == "3":
        # 특정 디바이스만
        print("\n[DEVICE] 디바이스 목록:")
        for i, device_id in enumerate(device_ids, 1):
            print(f"  [{i}] {device_id}")

        try:
            idx = int(input(f"\n디바이스 선택 (1-{len(device_ids)}): ").strip()) - 1
            if 0 <= idx < len(device_ids):
                selected_device = device_ids[idx]
                print(f"\n[CONFIG] {selected_device} 프로필 구성 중...")

                if profile_manager.configure_proxy_profile(selected_device, profile):
                    print("[OK] 프로필 구성 성공!")
                else:
                    print("[ERROR] 프로필 구성 실패")
            else:
                print("[ERROR] 잘못된 선택입니다")
        except ValueError:
            print("[ERROR] 숫자를 입력하세요")

    else:
        print("[ERROR] 잘못된 선택입니다")


if __name__ == "__main__":
    main()
