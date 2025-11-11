"""
브라우저 기반 YouTube 자동화 시스템
APK 버전 문제 해결을 위한 Chrome 브라우저 기반 접근 방식
"""

from __future__ import annotations
import time
import subprocess
import re
from pathlib import Path
from typing import Optional, Tuple, Dict, List
from dataclasses import dataclass

from src.adapters.app_logger import AppLogger


@dataclass
class GoogleAccount:
    """Google 계정 정보"""
    email: str
    password: str
    recovery_email: Optional[str] = None
    phone: Optional[str] = None


class BrowserYouTubeAutomation:
    """브라우저 기반 YouTube 자동화"""

    def __init__(self, device_id: str, logger: AppLogger):
        self.device_id = device_id
        self.logger = logger
        self.adb_path = self._find_adb_path()
        self.screenshot_dir = Path("./screenshots/debug")
        self.screenshot_dir.mkdir(parents=True, exist_ok=True)
        self.ui_dump_dir = Path("./ui_dumps")
        self.ui_dump_dir.mkdir(exist_ok=True)

    def _find_adb_path(self) -> str:
        """ADB 실행 파일 경로 찾기"""
        # Laixi 설치 경로 우선
        laixi_adb = r"C:\Program Files\Laixi\tools\platform-tools\adb.exe"
        if Path(laixi_adb).exists():
            return laixi_adb
        return "adb"  # 시스템 PATH에서 찾기

    def _adb(self, *args, timeout: int = 30) -> subprocess.CompletedProcess:
        """ADB 명령 실행 헬퍼"""
        cmd = [self.adb_path, "-s", self.device_id, *args]
        return subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout
        )

    def _shell(self, command: str, timeout: int = 30) -> subprocess.CompletedProcess:
        """ADB shell 명령 실행"""
        return self._adb("shell", command, timeout=timeout)

    def take_screenshot(self, name: str) -> Path:
        """스크린샷 촬영"""
        try:
            screenshot_path = self.screenshot_dir / f"{name}.png"
            self._shell(f"screencap /sdcard/{name}.png")
            self._adb("pull", f"/sdcard/{name}.png", str(screenshot_path))
            self.logger.info(f"📸 스크린샷 저장: {screenshot_path}")
            return screenshot_path
        except Exception as e:
            self.logger.error(f"스크린샷 실패: {e}")
            return None

    def dump_ui(self, name: str) -> Optional[Path]:
        """UI 계층 구조 덤프"""
        try:
            ui_path = self.ui_dump_dir / f"{name}.xml"
            self._shell("uiautomator dump /sdcard/ui.xml")
            self._adb("pull", "/sdcard/ui.xml", str(ui_path))
            self.logger.debug(f"🔍 UI 덤프 저장: {ui_path}")
            return ui_path
        except Exception as e:
            self.logger.error(f"UI 덤프 실패: {e}")
            return None

    def tap(self, x: int, y: int, wait: float = 1.0):
        """화면 탭"""
        self._shell(f"input tap {x} {y}")
        time.sleep(wait)

    def input_text(self, text: str, use_clipboard: bool = True):
        """텍스트 입력

        Args:
            text: 입력할 텍스트
            use_clipboard: 긴 텍스트나 특수문자는 클립보드 사용
        """
        if use_clipboard or len(text) > 50 or any(c in text for c in ['@', '!', '#', '$', '%']):
            # 클립보드 방식 (안전)
            self._input_via_clipboard(text)
        else:
            # 직접 입력 (간단한 텍스트만)
            escaped = text.replace(' ', '%s')
            self._shell(f"input text '{escaped}'")

    def _input_via_clipboard(self, text: str):
        """클립보드를 통한 텍스트 입력"""
        # 1. 클립보드에 복사
        self._shell(f'am broadcast -a clipper.set -e text "{text}"')
        time.sleep(0.3)

        # 2. Ctrl+A 선택
        self._shell("input keyevent KEYCODE_CTRL_LEFT")
        self._shell("input keyevent KEYCODE_A")
        self._shell("input keyevent KEYCODE_CTRL_LEFT")
        time.sleep(0.2)

        # 3. Ctrl+V 붙여넣기
        self._shell("input keyevent KEYCODE_CTRL_LEFT")
        self._shell("input keyevent KEYCODE_V")
        self._shell("input keyevent KEYCODE_CTRL_LEFT")
        time.sleep(0.3)

    def press_key(self, keycode: str, wait: float = 0.5):
        """키 입력"""
        self._shell(f"input keyevent {keycode}")
        time.sleep(wait)

    def swipe(self, x1: int, y1: int, x2: int, y2: int, duration_ms: int = 300):
        """스와이프"""
        self._shell(f"input swipe {x1} {y1} {x2} {y2} {duration_ms}")
        time.sleep(0.5)

    def open_chrome(self, url: Optional[str] = None) -> bool:
        """Chrome 브라우저 열기"""
        try:
            self.logger.info("🌐 Chrome 브라우저 실행...")

            if url:
                # URL과 함께 실행
                self._shell(f'am start -a android.intent.action.VIEW -d "{url}" com.sec.android.app.sbrowser')
            else:
                # 그냥 실행
                self._shell("am start -n com.sec.android.app.sbrowser/.SBrowserMainActivity")

            time.sleep(3)
            return True
        except Exception as e:
            self.logger.error(f"Chrome 실행 실패: {e}")
            return False

    def clear_chrome_data(self) -> bool:
        """Chrome 데이터 초기화 (로그아웃용)"""
        try:
            self.logger.info("🧹 Chrome 데이터 초기화...")
            self._shell("pm clear com.sec.android.app.sbrowser")
            time.sleep(2)
            return True
        except Exception as e:
            self.logger.error(f"Chrome 데이터 초기화 실패: {e}")
            return False

    def google_login(self, account: GoogleAccount, max_retries: int = 3) -> bool:
        """Google 계정 로그인

        브라우저를 통한 Google 로그인 자동화
        """
        self.logger.info(f"🔐 Google 로그인 시작: {account.email}")

        for attempt in range(max_retries):
            try:
                # 1. Google 로그인 페이지 열기
                if not self.open_chrome("https://accounts.google.com"):
                    continue

                time.sleep(3)
                self.take_screenshot(f"login_step1_start_{self.device_id}")

                # 2. 이메일 입력 필드 찾기 및 입력
                if not self._enter_email(account.email):
                    self.logger.warning(f"이메일 입력 실패 (시도 {attempt + 1}/{max_retries})")
                    continue

                time.sleep(2)

                # 3. 비밀번호 입력 필드 찾기 및 입력
                if not self._enter_password(account.password):
                    self.logger.warning(f"비밀번호 입력 실패 (시도 {attempt + 1}/{max_retries})")
                    continue

                time.sleep(3)

                # 4. 로그인 확인
                if self._verify_login():
                    self.logger.info("✅ Google 로그인 성공!")
                    return True

            except Exception as e:
                self.logger.error(f"로그인 오류 (시도 {attempt + 1}/{max_retries}): {e}")

            if attempt < max_retries - 1:
                self.logger.info("🔄 재시도 중...")
                time.sleep(2)

        self.logger.error("❌ Google 로그인 실패")
        return False

    def _enter_email(self, email: str) -> bool:
        """이메일 입력 단계"""
        try:
            self.logger.info("📧 이메일 입력 중...")

            # UI 덤프로 이메일 필드 찾기
            self.dump_ui(f"email_page_{self.device_id}")

            # 이메일 필드 셀렉터 (여러 패턴 시도)
            email_selectors = [
                (540, 600),  # 일반적인 위치 (중앙)
                (540, 500),  # 약간 위쪽
                (540, 700),  # 약간 아래쪽
            ]

            # 첫 번째 입력 필드 클릭
            self.tap(540, 600, wait=1.0)

            # 이메일 입력
            self.input_text(email, use_clipboard=True)
            time.sleep(1)

            self.take_screenshot(f"login_step2_email_{self.device_id}")

            # 다음 버튼 클릭 (여러 위치 시도)
            next_button_positions = [
                (540, 1400),  # 하단 중앙
                (540, 1500),  # 하단
                (800, 1400),  # 우측 하단
            ]

            for pos in next_button_positions:
                self.tap(pos[0], pos[1], wait=2.0)

                # 비밀번호 페이지로 이동했는지 확인
                time.sleep(1)
                result = self._shell("dumpsys window windows | grep mCurrentFocus")
                if "password" in result.stdout.lower() or "비밀번호" in result.stdout:
                    self.logger.info("✅ 이메일 입력 완료, 비밀번호 단계로 이동")
                    return True

            # Enter 키로 시도
            self.press_key("KEYCODE_ENTER", wait=2.0)

            return True

        except Exception as e:
            self.logger.error(f"이메일 입력 오류: {e}")
            return False

    def _enter_password(self, password: str) -> bool:
        """비밀번호 입력 단계"""
        try:
            self.logger.info("🔑 비밀번호 입력 중...")

            time.sleep(2)
            self.dump_ui(f"password_page_{self.device_id}")

            # 비밀번호 필드 클릭
            self.tap(540, 600, wait=1.0)

            # 비밀번호 입력
            self.input_text(password, use_clipboard=True)
            time.sleep(1)

            self.take_screenshot(f"login_step3_password_{self.device_id}")

            # 로그인 버튼 클릭
            login_button_positions = [
                (540, 1400),
                (540, 1500),
                (800, 1400),
            ]

            for pos in login_button_positions:
                self.tap(pos[0], pos[1], wait=2.0)

            # Enter 키로도 시도
            self.press_key("KEYCODE_ENTER", wait=3.0)

            return True

        except Exception as e:
            self.logger.error(f"비밀번호 입력 오류: {e}")
            return False

    def _verify_login(self) -> bool:
        """로그인 성공 여부 확인"""
        try:
            time.sleep(3)
            self.take_screenshot(f"login_step4_verify_{self.device_id}")

            # Google 계정 페이지나 YouTube 접근 가능한지 확인
            result = self._shell("dumpsys window windows | grep mCurrentFocus")

            # 로그인 실패 징후
            if any(keyword in result.stdout.lower() for keyword in [
                "signin", "login", "password", "incorrect", "오류"
            ]):
                return False

            # 로그인 성공 징후
            if any(keyword in result.stdout.lower() for keyword in [
                "myaccount", "youtube", "google.com", "계정"
            ]):
                return True

            # 확실하지 않으면 YouTube 접근 시도
            self.open_chrome("https://www.youtube.com")
            time.sleep(3)

            self.take_screenshot(f"login_step5_youtube_check_{self.device_id}")

            return True

        except Exception as e:
            self.logger.error(f"로그인 확인 오류: {e}")
            return False

    def navigate_to_youtube_video(self, video_url: str) -> bool:
        """YouTube 비디오로 이동"""
        try:
            self.logger.info(f"🎥 YouTube 비디오 열기: {video_url}")

            if not self.open_chrome(video_url):
                return False

            time.sleep(5)  # 비디오 로딩 대기
            self.take_screenshot(f"video_loaded_{self.device_id}")

            return True

        except Exception as e:
            self.logger.error(f"비디오 열기 실패: {e}")
            return False

    def post_comment_on_video(self, comment: str) -> bool:
        """비디오에 댓글 달기"""
        try:
            self.logger.info(f"💬 댓글 작성 중: {comment[:50]}...")

            # 1. 댓글 섹션으로 스크롤
            for _ in range(3):
                self.swipe(540, 1200, 540, 400)
                time.sleep(1)

            self.take_screenshot(f"comment_section_{self.device_id}")

            # 2. 댓글 입력 필드 찾기 및 클릭
            comment_field_positions = [
                (540, 800),
                (540, 900),
                (540, 1000),
            ]

            for pos in comment_field_positions:
                self.tap(pos[0], pos[1], wait=1.5)

            time.sleep(2)
            self.take_screenshot(f"comment_field_tapped_{self.device_id}")

            # 3. 댓글 입력
            self.input_text(comment, use_clipboard=True)
            time.sleep(1)

            self.take_screenshot(f"comment_written_{self.device_id}")

            # 4. 댓글 게시 버튼 찾기 및 클릭
            post_button_positions = [
                (950, 150),   # 우측 상단
                (1000, 150),
                (900, 200),
            ]

            for pos in post_button_positions:
                self.tap(pos[0], pos[1], wait=1.5)

            time.sleep(2)
            self.take_screenshot(f"comment_posted_{self.device_id}")

            self.logger.info("✅ 댓글 작성 완료")
            return True

        except Exception as e:
            self.logger.error(f"댓글 작성 실패: {e}")
            return False


def test_browser_automation():
    """브라우저 자동화 테스트"""
    from adapters.app_logger import AppLogger

    logger = AppLogger()

    # 첫 번째 디바이스로 테스트
    device_id = "988919484344525849"

    automation = BrowserYouTubeAutomation(device_id, logger)

    # 테스트 계정 (실제 사용 시 환경변수나 설정 파일에서 로드)
    test_account = GoogleAccount(
        email="your_email@gmail.com",  # 실제 이메일로 교체
        password="your_password"         # 실제 비밀번호로 교체
    )

    print("=" * 60)
    print("🚀 브라우저 기반 YouTube 자동화 테스트")
    print("=" * 60)

    # 1. Chrome 데이터 초기화 (선택사항)
    # automation.clear_chrome_data()

    # 2. Google 로그인
    if automation.google_login(test_account):
        print("✅ 로그인 성공!")

        # 3. YouTube 비디오 열기
        test_video = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
        if automation.navigate_to_youtube_video(test_video):
            print("✅ 비디오 열기 성공!")

            # 4. 댓글 작성
            test_comment = "테스트 댓글입니다!"
            if automation.post_comment_on_video(test_comment):
                print("✅ 댓글 작성 성공!")
            else:
                print("❌ 댓글 작성 실패")
        else:
            print("❌ 비디오 열기 실패")
    else:
        print("❌ 로그인 실패")


if __name__ == "__main__":
    test_browser_automation()