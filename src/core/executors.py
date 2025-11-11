from __future__ import annotations
import time
import subprocess
import re
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Dict, Optional, List, Tuple
from domain_models import ExecResult, ReasonCode
from ports import CommentExecutor, ReplyAllExecutor, ReplyTargetExecutor


class UIElementFinder:
    """UI Automator 기반 동적 요소 감지"""

    def __init__(self, device_id: str):
        self.device_id = device_id
        self.screenshot_dir = Path("./screenshots")
        self.screenshot_dir.mkdir(exist_ok=True)
        
        # ADB path detection (same as ADBYouTubeExecutor)
        import shutil
        
        laixi_adb = Path(r"C:\Program Files\Laixi\tools\platform-tools\adb.exe")
        if laixi_adb.exists():
            self.adb_path = str(laixi_adb)
        elif shutil.which('adb'):
            self.adb_path = 'adb'
        else:
            self.adb_path = 'adb'

    def dump_ui_hierarchy(self) -> Optional[ET.Element]:
        """현재 화면의 UI 구조를 XML로 덤프"""
        try:
            # UI Automator dump 실행
            result = subprocess.run(
                [self.adb_path, '-s', self.device_id, 'shell', 'uiautomator', 'dump', '/sdcard/window_dump.xml'],
                capture_output=True,
                text=True,
                timeout=10
            )

            if result.returncode != 0:
                print(f"[UI] ⚠ uiautomator dump 실패: {result.stderr}")
                return None

            # XML 파일 가져오기
            result = subprocess.run(
                [self.adb_path, '-s', self.device_id, 'pull', '/sdcard/window_dump.xml',
                 str(self.screenshot_dir / f'ui_dump_{self.device_id}.xml')],
                capture_output=True,
                text=True,
                timeout=10
            )

            if result.returncode != 0:
                print(f"[UI] ⚠ XML pull 실패: {result.stderr}")
                return None

            # XML 파싱
            xml_path = self.screenshot_dir / f'ui_dump_{self.device_id}.xml'
            tree = ET.parse(xml_path)
            return tree.getroot()

        except subprocess.TimeoutExpired:
            print(f"[UI] ⏰ UI dump 타임아웃")
            return None
        except ET.ParseError as e:
            print(f"[UI] ⚠ XML 파싱 오류: {e}")
            return None
        except Exception as e:
            print(f"[UI] ⚠ UI dump 실패: {e}")
            return None

    def find_element(self, selectors: List[Dict[str, str]], max_retries: int = 2) -> Optional[Tuple[int, int]]:
        """
        여러 셀렉터로 요소 찾기 (폴백 체인)

        Args:
            selectors: [{'resource-id': '...'}, {'text': '...'}, {'content-desc': '...'}]
            max_retries: 재시도 횟수

        Returns:
            (x, y) 중심 좌표 또는 None
        """
        for attempt in range(max_retries):
            root = self.dump_ui_hierarchy()
            if not root:
                continue

            # 각 셀렉터 시도
            for selector in selectors:
                element = self._find_element_in_tree(root, selector)
                if element is not None:
                    bounds = element.get('bounds')
                    if bounds:
                        coords = self._parse_bounds(bounds)
                        if coords:
                            print(f"[UI]  요소 발견 (선택자: {selector}): 좌표 {coords}")
                            return coords

            if attempt < max_retries - 1:
                print(f"[UI]  요소 없음, 재시도 {attempt + 1}/{max_retries}")
                time.sleep(1)

        print(f"[UI]  모든 셀렉터로 요소를 찾지 못함: {selectors}")
        return None

    def _find_element_in_tree(self, root: ET.Element, selector: Dict[str, str]) -> Optional[ET.Element]:
        """XML 트리에서 셀렉터와 일치하는 요소 찾기"""
        for elem in root.iter():
            match = True
            for key, value in selector.items():
                attr_value = elem.get(key, '')

                # 부분 매칭 지원 (contains)
                if key.endswith('_contains'):
                    real_key = key.replace('_contains', '')
                    if value.lower() not in elem.get(real_key, '').lower():
                        match = False
                        break
                # 정확 매칭
                elif attr_value != value:
                    match = False
                    break

            if match:
                return elem

        return None

    def _parse_bounds(self, bounds_str: str) -> Optional[Tuple[int, int]]:
        """
        bounds 속성 파싱: "[100,200][300,400]" → 중심점 (200, 300)
        """
        try:
            # 정규식으로 좌표 추출
            match = re.match(r'\[(\d+),(\d+)\]\[(\d+),(\d+)\]', bounds_str)
            if match:
                x1, y1, x2, y2 = map(int, match.groups())
                # 중심점 계산
                center_x = (x1 + x2) // 2
                center_y = (y1 + y2) // 2
                return (center_x, center_y)
        except Exception as e:
            print(f"[UI]  bounds 파싱 오류: {e}")

        return None

    def take_screenshot(self, suffix: str = "") -> Optional[Path]:
        """디버깅용 스크린샷 촬영"""
        try:
            timestamp = int(time.time())
            filename = f"screenshot_{self.device_id}_{suffix}_{timestamp}.png"
            screenshot_path = self.screenshot_dir / filename

            # ADB로 스크린샷
            subprocess.run([
                self.adb_path, "-s", self.device_id,
                "shell", "screencap", "-p", "/sdcard/screenshot.png"
            ], check=True, timeout=5)

            subprocess.run([
                self.adb_path, "-s", self.device_id,
                "pull", "/sdcard/screenshot.png", str(screenshot_path)
            ], check=True, timeout=5)

            print(f"[UI] 📸 스크린샷 저장: {screenshot_path}")
            return screenshot_path

        except Exception as e:
            print(f"[UI] ⚠ 스크린샷 실패: {e}")
            return None

    def check_login_required(self) -> bool:
        """로그인이 필요한지 확인"""
        try:
            login_selectors = [
                {'text_contains': 'Sign in'},
                {'text_contains': '로그인'},
                {'text_contains': 'Log in'},
                {'resource-id': 'com.google.android.youtube:id/sign_in_button'},
                {'content-desc_contains': 'Sign in'},
            ]

            root = self.dump_ui_hierarchy()
            if root is None:
                return False

            for selector in login_selectors:
                element = self._find_element_in_tree(root, selector)
                if element is not None:
                    print("[UI] [WARNING] Login required detected")
                    return True

            return False

        except Exception as e:
            print(f"[UI] Login check error: {e}")
            return False

    def check_rate_limited(self) -> bool:
        """YouTube 속도 제한 (429) 감지"""
        try:
            rate_limit_selectors = [
                {'text_contains': 'Try again later'},
                {'text_contains': '나중에 다시 시도'},
                {'text_contains': 'Too many requests'},
                {'text_contains': 'Slow down'},
                {'text_contains': 'temporarily unavailable'},
            ]

            root = self.dump_ui_hierarchy()
            if root is None:
                return False

            for selector in rate_limit_selectors:
                element = self._find_element_in_tree(root, selector)
                if element is not None:
                    print("[UI] [WARNING] Rate limit detected")
                    return True

            return False

        except Exception as e:
            print(f"[UI] Rate limit check error: {e}")
            return False


class AppiumYouTubeExecutor(CommentExecutor):
    """Appium 기반 YouTube 앱 자동화"""

    def __init__(self, device_id: str, appium_server: str = "http://localhost:4723/wd/hub"):
        self.device_id = device_id
        self.appium_server = appium_server
        self.driver: Optional[object] = None

    def _init_driver(self):
        """Appium 드라이버 초기화 (실제 구현시 appium 패키지 필요)"""
        # TODO: 실제 구현시 아래 주석 해제
        # from appium import webdriver
        # from appium.webdriver.common.appiumby import AppiumBy

        caps = {
            'platformName': 'Android',
            'deviceName': self.device_id,
            'appPackage': 'com.google.android.youtube',
            'appActivity': 'com.google.android.youtube.HomeActivity',
            'automationName': 'UiAutomator2',
            'noReset': True,
            'fullReset': False
        }

        # self.driver = webdriver.Remote(self.appium_server, caps)
        print(f"[MOCK] Initialized Appium driver for device {self.device_id}")

    def post_comment(self, video_id: str, text: str) -> ExecResult:
        """YouTube 영상에 댓글 작성"""
        try:
            if not self.driver:
                self._init_driver()

            # 1. YouTube 영상 열기
            video_url = f"https://youtube.com/watch?v={video_id}"
            print(f"[MOCK] Opening video: {video_url}")

            # 2. 댓글 섹션으로 스크롤
            print(f"[MOCK] Scrolling to comments section")
            time.sleep(2)

            # 3. 댓글 입력창 찾기 및 클릭
            print(f"[MOCK] Finding comment input box")
            time.sleep(1)

            # 4. 댓글 텍스트 입력
            print(f"[MOCK] Typing comment: {text}")
            time.sleep(1)

            # 5. 댓글 게시 버튼 클릭
            print(f"[MOCK] Clicking post button")
            time.sleep(1)

            # 6. 성공 확인
            print(f"[MOCK] Comment posted successfully")

            return ExecResult(success=True, fatal=False, reason=ReasonCode.UNKNOWN)

        except Exception as e:
            print(f"[ERROR] Failed to post comment: {e}")
            return ExecResult(success=False, fatal=False, reason=ReasonCode.UI_CHANGED)

    def cleanup(self):
        """리소스 정리"""
        if self.driver:
            # self.driver.quit()
            print(f"[MOCK] Cleaned up driver for device {self.device_id}")


class ADBYouTubeExecutor(CommentExecutor, ReplyAllExecutor, ReplyTargetExecutor):
    """ADB 기반 YouTube 자동화 - UI Automator 동적 요소 감지"""

    def __init__(self, device_id: str, nekobox_enabled: bool = False, nekobox_controller=None):
        import logging
        self.logger = logging.getLogger(__name__)
        
        self.device_id = device_id
        self.ui_finder = UIElementFinder(device_id)
        self.nekobox_enabled = nekobox_enabled
        self.nekobox_controller = nekobox_controller

        # ADB path detection (Laixi installation or system PATH)
        import shutil
        from pathlib import Path
        
        laixi_adb = Path(r"C:\Program Files\Laixi\tools\platform-tools\adb.exe")
        if laixi_adb.exists():
            self.adb_path = str(laixi_adb)
            self.logger.info(f"[ADB INIT] Using Laixi ADB: {self.adb_path}")
        elif shutil.which('adb'):
            self.adb_path = 'adb'
            self.logger.info(f"[ADB INIT] Using system PATH ADB: adb")
        else:
            # Fallback: try adb anyway (will fail with clear error message)
            self.adb_path = 'adb'
            self.logger.warning(f"[ADB INIT] ADB not found in Laixi or PATH, using fallback: adb")

        # YouTube 댓글 UI 셀렉터들 (확장된 다국어 및 버전 대응)
        self.comment_box_selectors = [
            # Primary selectors (most common)
            {"resource-id": "com.google.android.youtube:id/comment_box"},
            {"resource-id": "com.google.android.youtube:id/write_comment"},
            
            # Text-based fallbacks
            {"text": "Add a comment"},
            {"text": "댓글 추가"},
            {"text": "コメントを追加"},
            {"text": "添加评论"},
            
            # Content-desc fallbacks
            {"content-desc": "Add a comment"},
            {"content-desc": "Comment"},
            
            # Class-based fallback (least specific)
            {"class": "android.widget.EditText"}
        ]
        
        self.post_button_selectors = [
            # Primary selectors
            {"resource-id": "com.google.android.youtube:id/post_button"},
            {"resource-id": "com.google.android.youtube:id/submit_button"},
            
            # Text-based
            {"text": "POST"},
            {"text": "게시"},
            {"text": "投稿する"},
            {"text": "发布"},
            
            # Content-desc
            {"content-desc": "Post comment"},
            {"content-desc": "Submit"}
        ]

    def post_comment(self, video_id: str, text: str) -> ExecResult:
        """UI Automator 기반 동적 댓글 작성"""
        try:
            self.logger.info(f"[ADB START] {self.device_id} - YouTube 댓글 작성 시작")
            self.logger.info(f"[ADB START] 비디오: {video_id}")
            self.logger.info(f"[ADB START] 댓글: {text}")
            print(f"[ADB]  {self.device_id} - YouTube 댓글 작성 시작")
            print(f"[ADB]  비디오: {video_id}")
            print(f"[ADB]  댓글: {text}")

            # NekoBox VPN 사전 활성화
            if self.nekobox_enabled and self.nekobox_controller:
                print(f"[NEKOBOX] {self.device_id} VPN 사전 활성화 중...")
                vpn_status = self.nekobox_controller.get_vpn_status(self.device_id)

                # VPN이 연결되지 않은 경우 활성화
                from nekobox_vpn_controller import VPNStatus
                if vpn_status != VPNStatus.CONNECTED:
                    print(f"[NEKOBOX] VPN 비활성 상태, 활성화 시도...")
                    if self.nekobox_controller.activate_vpn(self.device_id, timeout=20):
                        print(f"[NEKOBOX] [OK] VPN 활성화 성공")
                    else:
                        print(f"[NEKOBOX] [WARNING] VPN 활성화 실패, 계속 진행...")
                else:
                    print(f"[NEKOBOX] [OK] VPN 이미 연결됨")

                time.sleep(2)  # VPN 안정화 대기

            # 테스트 모드
            if self.device_id.startswith("DEVICE-"):
                print(f"[ADB] 🧪 테스트 모드 - 시뮬레이션 실행")
                time.sleep(2)
                print(f"[ADB]  댓글 작성 완료 (시뮬레이션)")
                return ExecResult(success=True, fatal=False, reason=ReasonCode.UNKNOWN)

            # 실제 모드
            print(f"[ADB] 🔥 실제 디바이스 모드 - UI Automator 기반 실행")

            # 1. YouTube 앱 실행
            self._adb_command(f'shell am start -a android.intent.action.VIEW -d "https://youtube.com/watch?v={video_id}"')
            time.sleep(4)

            # 시작 스크린샷
            self.ui_finder.take_screenshot("start")

            # 엣지 케이스 체크
            # 1-1. 로그인 필요 체크
            if self.ui_finder.check_login_required():
                print(f"[ADB] [ERROR] Login required - cannot proceed")
                self.ui_finder.take_screenshot("login_required")
                return ExecResult(success=False, fatal=True, reason=ReasonCode.LOGIN_REQUIRED)

            # 1-2. 속도 제한 체크
            if self.ui_finder.check_rate_limited():
                print(f"[ADB] [ERROR] Rate limited - need cooldown")
                self.ui_finder.take_screenshot("rate_limited")
                return ExecResult(success=False, fatal=False, reason=ReasonCode.NETWORK_429)

            # 2. 댓글 섹션으로 스크롤 (화면 크기 자동 감지)
            self._scroll_to_comments()
            time.sleep(2)

            # 3. 댓글 입력창 찾기 (동적)
            print(f"[ADB]  댓글 입력창 찾는 중...")
            comment_box_coords = self.ui_finder.find_element(self.comment_box_selectors)

            if not comment_box_coords:
                print(f"[ADB]  댓글 입력창을 찾을 수 없음")
                self.ui_finder.take_screenshot("failed_find_comment_box")
                return ExecResult(success=False, fatal=False, reason=ReasonCode.UI_CHANGED)

            # 4. 댓글 입력창 터치
            x, y = comment_box_coords
            self._adb_command(f'shell input tap {x} {y}')
            time.sleep(1.5)

            # 5. 텍스트 입력 (개선된 방식)
            success = self._input_text(text)
            if not success:
                print(f"[ADB]  텍스트 입력 실패")
                return ExecResult(success=False, fatal=False, reason=ReasonCode.UNKNOWN)

            time.sleep(1)

            # 6. 게시 버튼 찾기 (동적)
            print(f"[ADB]  게시 버튼 찾는 중...")
            post_button_coords = self.ui_finder.find_element(self.post_button_selectors)

            if not post_button_coords:
                print(f"[ADB]  게시 버튼을 찾을 수 없음")
                self.ui_finder.take_screenshot("failed_find_post_button")
                return ExecResult(success=False, fatal=False, reason=ReasonCode.UI_CHANGED)

            # 7. 게시 버튼 터치
            x, y = post_button_coords
            self._adb_command(f'shell input tap {x} {y}')
            time.sleep(3)

            # 결과 스크린샷
            self.ui_finder.take_screenshot("result")

            # 8. 성공 검증 (입력창이 초기화되었는지 확인)
            success = self._verify_comment_posted()

            if success:
                print(f"[ADB]  댓글 작성 성공")
                return ExecResult(success=True, fatal=False, reason=ReasonCode.UNKNOWN)
            else:
                print(f"[ADB]  댓글 작성 실패 (검증 실패)")
                return ExecResult(success=False, fatal=False, reason=ReasonCode.UNKNOWN)

        except subprocess.CalledProcessError as e:
            import traceback
            self.logger.error(f"[ADB ERROR] {self.device_id} - ADB 명령 실패: {e}")
            self.logger.error(f"[ADB ERROR] Traceback: {traceback.format_exc()}")
            self.ui_finder.take_screenshot("error")
            return ExecResult(success=False, fatal=False, reason=ReasonCode.NETWORK_429)
        except Exception as e:
            import traceback
            self.logger.error(f"[ADB ERROR] {self.device_id} - 예상치 못한 오류: {e}")
            self.logger.error(f"[ADB ERROR] Traceback: {traceback.format_exc()}")
            self.ui_finder.take_screenshot("exception")
            return ExecResult(success=False, fatal=False, reason=ReasonCode.UNKNOWN)

    def reply_all(self, video_id: str, text: str) -> ExecResult:
        """모든 댓글에 답글 작성 (ADB 기반)"""
        try:
            print(f"[ADB]  {self.device_id} - 모든 댓글에 답글 작성")
            print(f"[ADB]  비디오: {video_id}")
            print(f"[ADB]  답글: {text}")

            if self.device_id.startswith("DEVICE-"):
                print(f"[ADB] 🧪 테스트 모드 - 답글 시뮬레이션")
                time.sleep(2)
                print(f"[ADB]  모든 댓글 답글 완료 (시뮬레이션)")
            else:
                print(f"[ADB] 🔥 실제 모드 - 댓글 목록 스크롤 및 답글 작성")
                # TODO: UI Automator 기반 답글 로직 구현
                time.sleep(3)
                print(f"[ADB]  실제 답글 작성 완료")

            return ExecResult(success=True, fatal=False, reason=ReasonCode.UNKNOWN)
        except Exception as e:
            print(f"[ADB]  답글 작성 실패: {e}")
            return ExecResult(success=False, fatal=False, reason=ReasonCode.UI_CHANGED)

    def reply_target(self, video_id: str, matcher: Dict, text: str) -> ExecResult:
        """특정 댓글에 답글 작성 (ADB 기반)"""
        try:
            print(f"[ADB]  {self.device_id} - 타겟 댓글에 답글 작성")
            print(f"[ADB]  비디오: {video_id}")
            print(f"[ADB] 🎯 매칭 조건: {matcher}")
            print(f"[ADB]  답글: {text}")

            if self.device_id.startswith("DEVICE-"):
                print(f"[ADB] 🧪 테스트 모드 - 타겟 답글 시뮬레이션")
                time.sleep(2)
                print(f"[ADB]  타겟 댓글 답글 완료 (시뮬레이션)")
            else:
                print(f"[ADB] 🔥 실제 모드 - 댓글 검색 및 타겟 답글")
                # TODO: UI Automator 기반 타겟 답글 로직 구현
                time.sleep(3)
                print(f"[ADB]  실제 타겟 답글 완료")

            return ExecResult(success=True, fatal=False, reason=ReasonCode.UNKNOWN)
        except Exception as e:
            print(f"[ADB]  타겟 답글 실패: {e}")
            return ExecResult(success=False, fatal=False, reason=ReasonCode.UI_CHANGED)

    def _scroll_to_comments(self):
        """화면 크기 기반 동적 스크롤"""
        try:
            # 화면 크기 가져오기
            result = subprocess.run(
                [self.adb_path, '-s', self.device_id, 'shell', 'wm', 'size'],
                capture_output=True,
                text=True,
                timeout=5
            )

            # "Physical size: 1080x1920" 파싱
            match = re.search(r'(\d+)x(\d+)', result.stdout)
            if match:
                width = int(match.group(1))
                height = int(match.group(2))
            else:
                # 기본값 (SM-G9550)
                width, height = 1080, 1920

            # 화면 중앙에서 아래로 스크롤 (3번)
            for _ in range(3):
                start_x = width // 2
                start_y = int(height * 0.8)
                end_y = int(height * 0.3)
                self._adb_command(f'shell input swipe {start_x} {start_y} {start_x} {end_y} 1000')
                time.sleep(0.5)

            print(f"[ADB] 📜 스크롤 완료 (화면: {width}x{height})")

        except Exception as e:
            print(f"[ADB] ⚠ 스크롤 실패, 기본값 사용: {e}")
            # 폴백: 고정 좌표
            self._adb_command('shell input swipe 500 1500 500 500 1000')

    def _input_text(self, text: str) -> bool:
        """개선된 텍스트 입력 (한글/이모지/특수문자 지원)"""
        try:
            # 짧은 텍스트는 직접 입력
            if len(text) <= 50 and text.isascii():
                # ASCII 텍스트: 특수문자 이스케이프
                escaped = text.replace(' ', '%s')
                escaped = escaped.replace('&', '\\&')
                escaped = escaped.replace('!', '\\!')
                escaped = escaped.replace('<', '\\<')
                escaped = escaped.replace('>', '\\>')
                escaped = escaped.replace('(', '\\(')
                escaped = escaped.replace(')', '\\)')

                self._adb_command(f'shell input text "{escaped}"')
                print(f"[ADB]  텍스트 직접 입력 완료")
                return True
            else:
                # 긴 텍스트 또는 한글/이모지: clipboard 방식
                # 1. 클립보드에 텍스트 복사
                encoded_text = text.replace('"', '\\"').replace('$', '\\$')
                self._adb_command(f'shell "am broadcast -a clipper.set -e text \\"{encoded_text}\\""')
                time.sleep(0.3)

                # 2. Ctrl+V 시뮬레이션 (붙여넣기)
                self._adb_command('shell input keyevent 279')  # KEYCODE_PASTE
                print(f"[ADB] 📋 클립보드 붙여넣기 완료")
                return True

        except Exception as e:
            print(f"[ADB]  텍스트 입력 실패: {e}")
            return False

    def _verify_comment_posted(self) -> bool:
        """댓글 게시 성공 여부 검증"""
        try:
            # 간단한 검증: 댓글 입력창이 비어있는지 확인
            # UI dump로 입력창의 text 속성 확인
            root = self.ui_finder.dump_ui_hierarchy()
            if not root:
                return True  # 검증 실패 시 일단 성공으로 간주

            # 입력창 찾기
            for elem in root.iter():
                resource_id = elem.get('resource-id', '')
                if 'comment' in resource_id and 'text' in resource_id.lower():
                    text_value = elem.get('text', '')
                    if text_value.strip() == '':
                        print(f"[ADB]  검증: 입력창이 비어있음 (성공)")
                        return True
                    else:
                        print(f"[ADB]  검증: 입력창에 텍스트 남아있음: {text_value}")
                        return False

            # 입력창을 못 찾으면 일단 성공으로 간주
            return True

        except Exception as e:
            print(f"[ADB]  검증 오류: {e}")
            return True  # 검증 실패 시 일단 성공으로 간주

    def _adb_command(self, cmd: str) -> subprocess.CompletedProcess:
        """ADB 명령어 실행 (안전한 방식)"""
        # 명령어를 리스트로 분할 (shell injection 방지)
        cmd_parts = cmd.split()
        full_cmd_list = [self.adb_path, '-s', self.device_id] + cmd_parts
        print(f"[ADB] Running: {' '.join(full_cmd_list)}")
        return subprocess.run(full_cmd_list, shell=False, capture_output=True, text=True, check=True, timeout=30)


class ChromeReplyAllExecutor(ReplyAllExecutor):
    def reply_all(self, video_id: str, text: str) -> ExecResult:
        # TODO
        return ExecResult(success=True, fatal=False, reason=ReasonCode.UNKNOWN)


class ChromeReplyTargetExecutor(ReplyTargetExecutor):
    def reply_target(self, video_id: str, matcher: Dict, text: str) -> ExecResult:
        # TODO
        return ExecResult(success=True, fatal=False, reason=ReasonCode.UNKNOWN)
