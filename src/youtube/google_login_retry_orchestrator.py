"""
Google Login Retry Orchestrator
2FA 감지 시 계정 회전 및 자동 재시도 워크플로우

워크플로우:
1. 계정 A로 로그인 시도
2. 2FA 감지 → 계정 A 블랙리스트
3. 디바이스 빠른 초기화 (~20초)
4. 디바이스 재표준화
5. 다른 계정 B로 로그인 재시도
6. 성공 시 → YouTube 접속
"""

from __future__ import annotations
import time
from dataclasses import dataclass
from typing import Optional, List
from pathlib import Path

from src.youtube.account_manager import AccountManager, GoogleAccount
from src.adapters.app_logger import AppLogger

# Conditional imports (may not exist in all environments)
try:
    from src.youtube.natural_google_login import NaturalGoogleLogin
except ImportError:
    NaturalGoogleLogin = None

try:
    from src.recovery.quick_reset_youtube import YouTubeQuickReset
except ImportError:
    YouTubeQuickReset = None

try:
    from src.setup.device_standardization import DeviceStandardization
except ImportError:
    DeviceStandardization = None


@dataclass
class LoginWorkflowResult:
    """로그인 워크플로우 결과"""
    success: bool
    status: str  # SUCCESS, FAILED, NO_ACCOUNTS_AVAILABLE
    account_email: Optional[str] = None
    device_id: Optional[str] = None
    accounts_tried: List[str] = None
    final_message: str = ""
    attempts_made: int = 0

    def __post_init__(self):
        if self.accounts_tried is None:
            self.accounts_tried = []


class GoogleLoginRetryOrchestrator:
    """
    Google 로그인 재시도 오케스트레이터

    2FA 감지 시 다른 계정으로 자동 회전하며 재시도하는 워크플로우를 관리합니다.
    """

    def __init__(
        self,
        account_manager: AccountManager,
        logger: AppLogger = None,
        max_attempts: int = 3,
        reset_wait_seconds: int = 5
    ):
        """
        Args:
            account_manager: 계정 관리자
            logger: 로거 (선택사항)
            max_attempts: 최대 시도 횟수 (다른 계정으로)
            reset_wait_seconds: 디바이스 리셋 후 안정화 대기 시간 (초)
        """
        self.account_manager = account_manager
        self.logger = logger or AppLogger()
        self.max_attempts = max_attempts
        self.reset_wait_seconds = reset_wait_seconds

    def login_with_auto_retry(
        self,
        device_id: str,
        thread_id: str = None,
        progress_callback = None
    ) -> LoginWorkflowResult:
        """
        자동 재시도를 포함한 로그인 워크플로우 실행

        Args:
            device_id: 디바이스 ID
            thread_id: 스레드 ID (병렬 실행 시)
            progress_callback: 진행 상황 콜백 함수

        Returns:
            LoginWorkflowResult - 최종 결과
        """
        accounts_tried = []
        attempt = 0

        self.logger.log("INFO", f"🚀 로그인 워크플로우 시작 (디바이스: {device_id})", device_id)

        while attempt < self.max_attempts:
            attempt += 1

            # Step 1: Get next available account
            account = self.account_manager.get_next_available_account(device_id, thread_id)

            if not account:
                self.logger.log(
                    "WARNING",
                    f"❌ 사용 가능한 계정 없음 (시도: {attempt}/{self.max_attempts})",
                    device_id
                )
                return LoginWorkflowResult(
                    success=False,
                    status="NO_ACCOUNTS_AVAILABLE",
                    device_id=device_id,
                    accounts_tried=accounts_tried,
                    final_message="사용 가능한 계정이 없습니다",
                    attempts_made=attempt
                )

            accounts_tried.append(account.email)

            if progress_callback:
                progress_callback(f"시도 {attempt}: {account.email}")

            self.logger.log(
                "INFO",
                f"📧 계정 선택 (시도 {attempt}/{self.max_attempts}): {account.email}",
                device_id
            )

            # Step 2: Attempt login
            login_result = self._perform_login(device_id, account, progress_callback)

            # Step 3: Handle result
            if login_result["status"] == "SUCCESS":
                # ✅ Login successful
                self.account_manager.release_account(account.email, success=True)

                # Step 4: Navigate to YouTube
                youtube_success = self._navigate_to_youtube(device_id, account)

                if youtube_success:
                    self.logger.log(
                        "INFO",
                        f"✅ 로그인 성공: {account.email} → YouTube 접속 완료",
                        device_id
                    )

                    return LoginWorkflowResult(
                        success=True,
                        status="SUCCESS",
                        account_email=account.email,
                        device_id=device_id,
                        accounts_tried=accounts_tried,
                        final_message="로그인 및 YouTube 접속 성공",
                        attempts_made=attempt
                    )
                else:
                    self.logger.log(
                        "WARNING",
                        f"⚠️ 로그인 성공했으나 YouTube 접속 실패: {account.email}",
                        device_id
                    )
                    # Continue to next account
                    continue

            elif login_result["status"] == "CHALLENGE_2FA":
                # 🚫 2FA detected → Blacklist account
                self.logger.log(
                    "WARNING",
                    f"🔐 2FA 감지: {account.email} → 블랙리스트 추가",
                    device_id
                )

                two_fa_type = login_result.get("message", "UNKNOWN_2FA")
                self.account_manager.blacklist_account(
                    account.email,
                    reason=two_fa_type,
                    device_id=device_id
                )

                # Perform device reset
                if attempt < self.max_attempts:
                    self._perform_device_reset(device_id, progress_callback)
                    self._restandardize_device(device_id, progress_callback)

                    # Wait for stabilization
                    if self.reset_wait_seconds > 0:
                        if progress_callback:
                            progress_callback(f"안정화 대기 중... ({self.reset_wait_seconds}초)")

                        self.logger.log(
                            "INFO",
                            f"⏳ 안정화 대기: {self.reset_wait_seconds}초",
                            device_id
                        )
                        time.sleep(self.reset_wait_seconds)

                # Continue to next account
                continue

            else:
                # ❌ Login failed for other reasons
                self.logger.log(
                    "WARNING",
                    f"❌ 로그인 실패: {account.email} - {login_result.get('message')}",
                    device_id
                )

                self.account_manager.release_account(
                    account.email,
                    success=False,
                    mark_as_failed=True
                )

                # Continue to next account
                continue

        # All attempts exhausted
        self.logger.log(
            "ERROR",
            f"❌ 모든 시도 실패 ({self.max_attempts}회) - 시도한 계정: {', '.join(accounts_tried)}",
            device_id
        )

        return LoginWorkflowResult(
            success=False,
            status="FAILED",
            device_id=device_id,
            accounts_tried=accounts_tried,
            final_message=f"{self.max_attempts}회 시도 후 실패",
            attempts_made=attempt
        )

    def _perform_login(
        self,
        device_id: str,
        account: GoogleAccount,
        progress_callback = None
    ) -> dict:
        """
        로그인 시도 수행

        Args:
            device_id: 디바이스 ID
            account: 계정 정보
            progress_callback: 진행 상황 콜백

        Returns:
            로그인 결과 딕셔너리
        """
        if progress_callback:
            progress_callback(f"로그인 시도 중: {account.email}")

        login_system = NaturalGoogleLogin(device_id, self.logger)
        result = login_system.natural_google_login(account, progress_callback=progress_callback)

        return result

    def _perform_device_reset(
        self,
        device_id: str,
        progress_callback = None
    ) -> bool:
        """
        디바이스 빠른 초기화 수행

        Args:
            device_id: 디바이스 ID
            progress_callback: 진행 상황 콜백

        Returns:
            성공 여부
        """
        try:
            if progress_callback:
                progress_callback("디바이스 초기화 중... (~20초)")

            self.logger.log("INFO", "🔄 디바이스 빠른 초기화 시작", device_id)

            reset_system = YouTubeQuickReset(device_id, self.logger)
            success = reset_system.reset_youtube_data(
                reboot=False,  # USB 디버깅 유지
                clear_google_services=True
            )

            if success:
                self.logger.log("INFO", "✅ 디바이스 초기화 완료", device_id)
            else:
                self.logger.log("WARNING", "⚠️ 디바이스 초기화 실패", device_id)

            return success

        except Exception as e:
            self.logger.log("ERROR", f"❌ 디바이스 초기화 오류: {e}", device_id)
            return False

    def _restandardize_device(
        self,
        device_id: str,
        progress_callback = None
    ) -> bool:
        """
        디바이스 재표준화 (다른 폰보드 디바이스들과 동일한 설정)

        Args:
            device_id: 디바이스 ID
            progress_callback: 진행 상황 콜백

        Returns:
            성공 여부
        """
        try:
            if progress_callback:
                progress_callback("디바이스 재표준화 중...")

            self.logger.log("INFO", "🔧 디바이스 재표준화 시작", device_id)

            standardization = DeviceStandardization(device_id, self.logger)
            success = standardization.standardize(reboot=False)

            if success:
                self.logger.log("INFO", "✅ 디바이스 재표준화 완료", device_id)
            else:
                self.logger.log("WARNING", "⚠️ 디바이스 재표준화 실패", device_id)

            return success

        except Exception as e:
            self.logger.log("ERROR", f"❌ 디바이스 재표준화 오류: {e}", device_id)
            return False

    def _navigate_to_youtube(
        self,
        device_id: str,
        account: GoogleAccount
    ) -> bool:
        """
        YouTube로 이동 및 로그인 상태 확인

        Args:
            device_id: 디바이스 ID
            account: 계정 정보

        Returns:
            성공 여부
        """
        try:
            self.logger.log("INFO", "🎥 YouTube 접속 시도", device_id)

            login_system = NaturalGoogleLogin(device_id, self.logger)

            # Navigate to YouTube
            login_system.open_browser("https://www.youtube.com")
            time.sleep(3)  # Wait for page load

            # Verify login state (check if user icon is visible)
            dump_xml = login_system._shell("uiautomator dump /sdcard/yt_check.xml && cat /sdcard/yt_check.xml")

            # Simple check: if we can see user-related elements, we're logged in
            if "Sign in" in dump_xml or "로그인" in dump_xml:
                self.logger.log("WARNING", "⚠️ YouTube 로그인 상태 아님", device_id)
                return False

            self.logger.log("INFO", "✅ YouTube 접속 및 로그인 상태 확인 완료", device_id)
            return True

        except Exception as e:
            self.logger.log("ERROR", f"❌ YouTube 접속 오류: {e}", device_id)
            return False


# ===== 편의 함수 =====

def quick_login_workflow(
    device_id: str,
    accounts_file: str = "config/google_accounts.json",
    max_attempts: int = 3
) -> LoginWorkflowResult:
    """
    빠른 로그인 워크플로우 실행 (모든 컴포넌트 자동 초기화)

    Args:
        device_id: 디바이스 ID
        accounts_file: 계정 파일 경로
        max_attempts: 최대 시도 횟수

    Returns:
        LoginWorkflowResult
    """
    logger = AppLogger()
    account_manager = AccountManager(accounts_file)
    orchestrator = GoogleLoginRetryOrchestrator(
        account_manager,
        logger,
        max_attempts=max_attempts
    )

    return orchestrator.login_with_auto_retry(device_id)
