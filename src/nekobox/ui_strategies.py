"""
NekoBox UI 버전별 자동화 전략
각 UI 버전에 맞는 자동화 로직을 Strategy 패턴으로 구현
"""

import subprocess
import time
import shlex
import xml.etree.ElementTree as ET
from abc import ABC, abstractmethod
from typing import Optional, List, Tuple, Dict
from dataclasses import dataclass

from adapters.app_logger import AppLogger
from nekobox.ui_version_detector import UIVersion


@dataclass
class ProxyProfile:
    """프록시 프로필 데이터"""
    name: str
    proxy_type: str  # socks, http, https
    server: str
    port: int
    username: Optional[str] = None
    password: Optional[str] = None


class UIAutomationStrategy(ABC):
    """UI 자동화 전략 추상 클래스"""

    def __init__(self, device_id: str, logger: AppLogger):
        self.device_id = device_id
        self.logger = logger
        self.package_name = "moe.nb4a"

    @abstractmethod
    def open_add_profile_menu(self) -> bool:
        """프로필 추가 메뉴 열기"""
        pass

    @abstractmethod
    def select_manual_input(self) -> bool:
        """Manual Input 옵션 선택"""
        pass

    @abstractmethod
    def select_proxy_type(self, proxy_type: str) -> bool:
        """프록시 타입 선택 (SOCKS/HTTP)"""
        pass

    @abstractmethod
    def input_server_details(self, profile: ProxyProfile) -> bool:
        """서버 정보 입력"""
        pass

    @abstractmethod
    def save_profile(self) -> bool:
        """프로필 저장"""
        pass

    # 공통 유틸리티 메서드들
    def _adb_command(self, cmd: str, timeout: int = 10) -> subprocess.CompletedProcess:
        """ADB 명령 실행"""
        full_cmd = f"adb -s {self.device_id} {cmd}"
        # shlex.split() 사용하여 경로 공백 처리
        return subprocess.run(
            shlex.split(full_cmd),
            capture_output=True,
            text=True,
            timeout=timeout
        )

    def _dump_ui_hierarchy(self, max_retries: int = 3) -> Optional[ET.Element]:
        """UI 계층 구조 덤프"""
        for attempt in range(max_retries):
            try:
                # 기존 덤프 파일 삭제
                self._adb_command("shell rm -f /sdcard/window_dump.xml /sdcard/*.xml", timeout=5)
                time.sleep(0.5)

                # UI 덤프 생성
                result = self._adb_command("shell uiautomator dump /sdcard/window_dump.xml", timeout=15)

                if result.returncode != 0:
                    self.logger.warning(f"[RETRY {attempt+1}/{max_retries}] UI 덤프 실패: {result.stderr}")
                    time.sleep(2)
                    continue

                # XML 내용 가져오기
                result = self._adb_command("shell cat /sdcard/window_dump.xml", timeout=10)

                if result.returncode == 0 and result.stdout:
                    xml_content = result.stdout

                    # XML 선언 찾기
                    xml_start = xml_content.find('<?xml')
                    if xml_start >= 0:
                        xml_content = xml_content[xml_start:]

                    root = ET.fromstring(xml_content)
                    return root

            except subprocess.TimeoutExpired:
                self.logger.warning(f"[RETRY {attempt+1}/{max_retries}] UI 덤프 타임아웃")
                time.sleep(2)
            except Exception as e:
                self.logger.warning(f"[RETRY {attempt+1}/{max_retries}] UI 덤프 예외: {e}")
                time.sleep(2)

        self.logger.error(f"[ERROR] {self.device_id} UI 덤프 실패 (모든 재시도 소진)")
        return None

    def _find_element(self, root: ET.Element, patterns: List[Dict]) -> Optional[ET.Element]:
        """패턴 목록으로 엘리먼트 찾기 (fallback chain)"""
        for pattern in patterns:
            # XPath 쿼리 생성
            conditions = []
            for key, value in pattern.items():
                conditions.append(f'@{key}="{value}"')

            xpath = f'.//node[{" and ".join(conditions)}]' if conditions else './/node'

            element = root.find(xpath)
            if element is not None:
                return element

        return None

    def _parse_bounds(self, bounds_str: str) -> Optional[Tuple[int, int, int, int]]:
        """bounds 문자열 파싱: "[x1,y1][x2,y2]" -> (x1, y1, x2, y2)"""
        try:
            bounds_str = bounds_str.replace('[', '').replace(']', ',')
            coords = [int(x) for x in bounds_str.split(',') if x]
            if len(coords) == 4:
                return tuple(coords)
        except:
            pass
        return None

    def _get_center(self, bounds: Tuple[int, int, int, int]) -> Tuple[int, int]:
        """bounds 중심점 계산"""
        x1, y1, x2, y2 = bounds
        return ((x1 + x2) // 2, (y1 + y2) // 2)

    def _tap_coordinates(self, x: int, y: int) -> bool:
        """좌표 탭"""
        try:
            result = self._adb_command(f"shell input tap {x} {y}")
            return result.returncode == 0
        except:
            return False

    def _input_text(self, text: str, use_clipboard: bool = False) -> bool:
        """텍스트 입력"""
        try:
            if use_clipboard or len(text) > 50 or not text.isascii():
                # 클립보드 방식
                escaped = text.replace('"', '\\"')
                self._adb_command(f'shell am broadcast -a clipper.set -e text "{escaped}"', timeout=5)
                time.sleep(0.5)
                self._adb_command("shell input keyevent KEYCODE_PASTE")
                return True
            else:
                # 직접 입력 (ASCII만)
                escaped = text.replace(' ', '%s').replace('&', '\\&')
                result = self._adb_command(f"shell input text {escaped}")
                return result.returncode == 0
        except:
            return False

    def _clear_text_field(self) -> bool:
        """텍스트 필드 지우기"""
        try:
            # 전체 선택 후 삭제
            self._adb_command("shell input keyevent KEYCODE_MOVE_END")
            time.sleep(0.2)

            # 5번 백스페이스 (충분한 삭제)
            for _ in range(10):
                self._adb_command("shell input keyevent KEYCODE_DEL")
                time.sleep(0.05)

            return True
        except:
            return False


class UIVersion1Strategy(UIAutomationStrategy):
    """UI 버전 1 전략 (ViewPager 기반)"""

    def open_add_profile_menu(self) -> bool:
        """프로필 추가 메뉴 열기"""
        try:
            self.logger.debug(f"[V1] {self.device_id} 프로필 추가 메뉴 열기")

            ui_xml = self._dump_ui_hierarchy()
            if not ui_xml:
                return False

            # 우측 상단 메뉴 버튼 찾기
            menu_patterns = [
                {'content-desc': '更多选项'},
                {'content-desc': 'More options'},
                {'content-desc': '옵션 더보기'},  # 한국어 UI
                {'resource-id': f'{self.package_name}:id/action_misc'},
            ]

            element = self._find_element(ui_xml, menu_patterns)
            if element is not None:
                bounds = self._parse_bounds(element.get('bounds', ''))
                if bounds:
                    cx, cy = self._get_center(bounds)
                    if self._tap_coordinates(cx, cy):
                        self.logger.debug(f"[V1] 메뉴 버튼 클릭 성공")
                        time.sleep(1.5)

                        # 서브메뉴에서 "添加服务器配置" 클릭
                        ui_xml = self._dump_ui_hierarchy()
                        if ui_xml:
                            add_patterns = [
                                {'text': '添加服务器配置'},
                                {'text': 'Add server configuration'},
                                {'text': 'Add Server'},
                                {'text': 'Add Profile'},  # 한국어 UI (영문 표시)
                            ]

                            add_element = self._find_element(ui_xml, add_patterns)
                            if add_element is not None:
                                bounds = self._parse_bounds(add_element.get('bounds', ''))
                                if bounds:
                                    cx, cy = self._get_center(bounds)
                                    if self._tap_coordinates(cx, cy):
                                        self.logger.debug(f"[V1] 서버 구성 추가 클릭 성공")
                                        time.sleep(1)
                                        return True

            # Fallback: 기본 좌표
            self.logger.warning(f"[V1] 패턴 매칭 실패, fallback 좌표 사용")
            if self._tap_coordinates(1010, 182):
                time.sleep(1)
                if self._tap_coordinates(667, 210):
                    time.sleep(1)
                    return True

            return False

        except Exception as e:
            self.logger.error(f"[V1] 메뉴 열기 실패: {e}")
            return False

    def select_manual_input(self) -> bool:
        """Manual Input 옵션 선택"""
        try:
            self.logger.debug(f"[V1] {self.device_id} Manual Input 선택")

            ui_xml = self._dump_ui_hierarchy()
            if not ui_xml:
                return False

            manual_patterns = [
                {'text': '手动输入'},
                {'text': 'Manual input'},
                {'text': 'Manual Input'},
                {'text': 'Manual Settings'},  # 한국어 UI (영문 표시)
            ]

            element = self._find_element(ui_xml, manual_patterns)
            if element is not None:
                bounds = self._parse_bounds(element.get('bounds', ''))
                if bounds:
                    cx, cy = self._get_center(bounds)
                    if self._tap_coordinates(cx, cy):
                        self.logger.debug(f"[V1] Manual Input 선택 성공")
                        return True

            # Fallback 좌표
            self.logger.warning(f"[V1] Manual Input 패턴 실패, fallback 사용")
            return self._tap_coordinates(681, 882)

        except Exception as e:
            self.logger.error(f"[V1] Manual Input 선택 실패: {e}")
            return False

    def select_proxy_type(self, proxy_type: str) -> bool:
        """프록시 타입 선택"""
        try:
            self.logger.debug(f"[V1] {self.device_id} 프록시 타입 선택: {proxy_type}")

            ui_xml = self._dump_ui_hierarchy()
            if not ui_xml:
                return False

            # 프록시 타입 패턴
            if proxy_type.lower() == 'socks':
                type_patterns = [
                    {'text': 'SOCKS'},
                    {'text': 'Socks'},
                ]
            else:
                type_patterns = [
                    {'text': 'HTTP'},
                    {'text': 'Http'},
                ]

            element = self._find_element(ui_xml, type_patterns)
            if element is not None:
                bounds = self._parse_bounds(element.get('bounds', ''))
                if bounds:
                    cx, cy = self._get_center(bounds)
                    if self._tap_coordinates(cx, cy):
                        self.logger.debug(f"[V1] {proxy_type} 타입 선택 성공")
                        return True

            return False

        except Exception as e:
            self.logger.error(f"[V1] 프록시 타입 선택 실패: {e}")
            return False

    def input_server_details(self, profile: ProxyProfile) -> bool:
        """서버 정보 입력"""
        try:
            self.logger.debug(f"[V1] {self.device_id} 서버 정보 입력")

            ui_xml = self._dump_ui_hierarchy()
            if not ui_xml:
                return False

            # 서버 주소 입력
            server_patterns = [
                {'resource-id': f'{self.package_name}:id/server_address'},
                {'text': 'Server'},
            ]

            server_elem = self._find_element(ui_xml, server_patterns)
            if server_elem:
                bounds = self._parse_bounds(server_elem.get('bounds', ''))
                if bounds:
                    cx, cy = self._get_center(bounds)
                    self._tap_coordinates(cx, cy)
                    time.sleep(0.5)
                    self._clear_text_field()
                    self._input_text(profile.server)
                    time.sleep(0.5)

            # 포트 입력
            port_patterns = [
                {'resource-id': f'{self.package_name}:id/server_port'},
                {'text': 'Port'},
            ]

            port_elem = self._find_element(ui_xml, port_patterns)
            if port_elem:
                bounds = self._parse_bounds(port_elem.get('bounds', ''))
                if bounds:
                    cx, cy = self._get_center(bounds)
                    self._tap_coordinates(cx, cy)
                    time.sleep(0.5)
                    self._clear_text_field()
                    self._input_text(str(profile.port))
                    time.sleep(0.5)

            # 사용자명 (있는 경우)
            if profile.username:
                username_patterns = [
                    {'resource-id': f'{self.package_name}:id/username'},
                ]

                username_elem = self._find_element(ui_xml, username_patterns)
                if username_elem:
                    bounds = self._parse_bounds(username_elem.get('bounds', ''))
                    if bounds:
                        cx, cy = self._get_center(bounds)
                        self._tap_coordinates(cx, cy)
                        time.sleep(0.5)
                        self._clear_text_field()
                        self._input_text(profile.username)
                        time.sleep(0.5)

            # 비밀번호 (있는 경우)
            if profile.password:
                password_patterns = [
                    {'resource-id': f'{self.package_name}:id/password'},
                ]

                password_elem = self._find_element(ui_xml, password_patterns)
                if password_elem:
                    bounds = self._parse_bounds(password_elem.get('bounds', ''))
                    if bounds:
                        cx, cy = self._get_center(bounds)
                        self._tap_coordinates(cx, cy)
                        time.sleep(0.5)
                        self._clear_text_field()
                        self._input_text(profile.password)
                        time.sleep(0.5)

            return True

        except Exception as e:
            self.logger.error(f"[V1] 서버 정보 입력 실패: {e}")
            return False

    def save_profile(self) -> bool:
        """프로필 저장"""
        try:
            self.logger.debug(f"[V1] {self.device_id} 프로필 저장")

            ui_xml = self._dump_ui_hierarchy()
            if not ui_xml:
                return False

            # 저장 버튼 찾기
            save_patterns = [
                {'text': 'OK'},
                {'text': '确定'},
                {'text': 'Save'},
                {'content-desc': 'OK'},
            ]

            element = self._find_element(ui_xml, save_patterns)
            if element:
                bounds = self._parse_bounds(element.get('bounds', ''))
                if bounds:
                    cx, cy = self._get_center(bounds)
                    if self._tap_coordinates(cx, cy):
                        self.logger.debug(f"[V1] 저장 버튼 클릭 성공")
                        return True

            return False

        except Exception as e:
            self.logger.error(f"[V1] 프로필 저장 실패: {e}")
            return False


class UIVersion2Strategy(UIAutomationStrategy):
    """UI 버전 2 전략 (RecyclerView 기반)"""

    def open_add_profile_menu(self) -> bool:
        """프로필 추가 메뉴 열기 (버전2 방식)"""
        try:
            self.logger.debug(f"[V2] {self.device_id} 프로필 추가 메뉴 열기")

            # 버전2는 다른 방식으로 프로필 추가
            # (실제 UI에 맞게 구현 필요)
            ui_xml = self._dump_ui_hierarchy()
            if not ui_xml:
                return False

            # FAB 버튼이나 다른 추가 버튼 찾기
            add_patterns = [
                {'resource-id': f'{self.package_name}:id/add_profile'},
                {'content-desc': 'Add'},
                {'text': '+'},
            ]

            element = self._find_element(ui_xml, add_patterns)
            if element:
                bounds = self._parse_bounds(element.get('bounds', ''))
                if bounds:
                    cx, cy = self._get_center(bounds)
                    if self._tap_coordinates(cx, cy):
                        self.logger.debug(f"[V2] 추가 버튼 클릭 성공")
                        return True

            return False

        except Exception as e:
            self.logger.error(f"[V2] 메뉴 열기 실패: {e}")
            return False

    def select_manual_input(self) -> bool:
        """Manual Input 옵션 선택 (버전2)"""
        # 버전1과 유사할 수 있음
        return UIVersion1Strategy.select_manual_input(self)

    def select_proxy_type(self, proxy_type: str) -> bool:
        """프록시 타입 선택 (버전2)"""
        return UIVersion1Strategy.select_proxy_type(self, proxy_type)

    def input_server_details(self, profile: ProxyProfile) -> bool:
        """서버 정보 입력 (버전2)"""
        return UIVersion1Strategy.input_server_details(self, profile)

    def save_profile(self) -> bool:
        """프로필 저장 (버전2)"""
        return UIVersion1Strategy.save_profile(self)


def create_strategy(version: UIVersion, device_id: str, logger: AppLogger) -> UIAutomationStrategy:
    """UI 버전에 맞는 전략 생성"""
    if version == UIVersion.VERSION_1:
        return UIVersion1Strategy(device_id, logger)
    elif version == UIVersion.VERSION_2:
        return UIVersion2Strategy(device_id, logger)
    else:
        # 기본값은 버전1 전략
        logger.warning(f"[WARNING] Unknown UI version, using V1 strategy as default")
        return UIVersion1Strategy(device_id, logger)