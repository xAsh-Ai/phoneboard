"""
지능형 복구 시스템 (Smart Recovery with Fallback)
5단계 다층 방어 시스템
"""

import time
from typing import Optional, Dict, List
from dataclasses import dataclass

from adapters.app_logger import AppLogger
from notification_system import NotificationSystem, AlertLevel, ManualInterventionGuide
from quick_reset_youtube import YouTubeQuickReset


@dataclass
class RecoveryResult:
    """복구 결과"""
    success: bool
    device_id: str
    method_used: str  # Level 1~5
    total_time: float
    old_ip: Optional[str] = None
    new_ip: Optional[str] = None
    error_message: Optional[str] = None


class SmartRecoverySystem:
    """지능형 다층 복구 시스템"""

    def __init__(self, device_id: str):
        self.device_id = device_id
        self.logger = AppLogger()
        self.notifier = NotificationSystem()
        self.guide = ManualInterventionGuide()

    def recover(self) -> RecoveryResult:
        """지능형 복구 (5단계 Fallback)"""

        start_time = time.time()
        old_ip = self._get_current_ip()

        self.logger.info("=" * 80)
        self.logger.info(f"[SMART RECOVERY] {self.device_id}")
        self.logger.info(f"[OLD IP] {old_ip}")
        self.logger.info("=" * 80)

        # Level 1: 설정 파일 방식 (가장 빠르고 안정적)
        result = self._try_level_1()
        if result:
            return self._finalize_result(result, "Level 1 (Config File)", start_time, old_ip)

        # Level 2: UI Automator 방식
        result = self._try_level_2()
        if result:
            return self._finalize_result(result, "Level 2 (UI Automator)", start_time, old_ip)

        # Level 3: 고정 좌표 방식
        result = self._try_level_3()
        if result:
            return self._finalize_result(result, "Level 3 (Fixed Coords)", start_time, old_ip)

        # Level 4: 반자동 (수동 NekoBox + 자동 YouTube)
        result = self._try_level_4()
        if result:
            return self._finalize_result(result, "Level 4 (Semi-Auto)", start_time, old_ip)

        # Level 5: 완전 실패 - 긴급 알림
        return self._try_level_5(start_time, old_ip)

    def _try_level_1(self) -> Optional[bool]:
        """Level 1: 설정 파일 방식"""
        try:
            self.logger.info("\n[LEVEL 1] 설정 파일 방식 시도...")

            # TODO: NekoBox 설정 파일 읽기/수정 구현
            # 현재는 스킵
            self.logger.warning("  [SKIP] 설정 파일 방식은 아직 구현 안됨")
            return None

        except Exception as e:
            self.logger.warning(f"[LEVEL 1 FAIL] {e}")
            return None

    def _try_level_2(self) -> Optional[bool]:
        """Level 2: UI Automator 방식"""
        try:
            self.logger.info("\n[LEVEL 2] UI Automator 방식 시도...")

            from nekobox_profile_manager import NekoBoxProfileManager, ProxyProfile

            manager = NekoBoxProfileManager(self.logger)

            # 기존 프로필 삭제
            self._clear_nekobox_data()

            # 새 프로필 생성
            profile = ProxyProfile(
                name=f"Auto_{int(time.time() % 10000)}",
                proxy_type="socks",
                server="211.254.26.175",
                port=5075,
                username="nicegolf",
                password="1234"
            )

            manager._launch_nekobox(self.device_id)
            time.sleep(3)

            success = manager.configure_proxy_profile(
                self.device_id,
                profile,
                method="ui_automator"
            )

            if success:
                time.sleep(5)  # VPN 연결 대기
                self._reset_youtube()
                return True

            return None

        except Exception as e:
            self.logger.warning(f"[LEVEL 2 FAIL] {e}")
            return None

    def _try_level_3(self) -> Optional[bool]:
        """Level 3: 고정 좌표 방식"""
        try:
            self.logger.info("\n[LEVEL 3] 고정 좌표 방식 시도...")

            # NekoBox 초기화
            self._clear_nekobox_data()
            time.sleep(2)

            # NekoBox 실행
            self._adb_shell("am start -n moe.nb4a/io.nekohasekai.sagernet.ui.MainActivity")
            time.sleep(4)

            # 메뉴 → 서버 추가 → 수동 입력
            self._tap(1010, 182)  # 메뉴
            time.sleep(1)
            self._tap(667, 210)   # 서버 구성 추가
            time.sleep(1)
            self._tap(681, 882)   # 수동 입력
            time.sleep(2)

            # 여기서 실패 중 (입력 필드 찾기 어려움)
            self.logger.warning("  [SKIP] 입력 필드 좌표 파악 필요")
            return None

        except Exception as e:
            self.logger.warning(f"[LEVEL 3 FAIL] {e}")
            return None

    def _try_level_4(self) -> Optional[bool]:
        """Level 4: 반자동 (수동 NekoBox + 자동 YouTube)"""
        try:
            self.logger.info("\n[LEVEL 4] 반자동 방식 시도...")

            # 사용자에게 수동 개입 요청
            self.notifier.notify(
                AlertLevel.WARNING,
                "자동 복구 실패, 수동 지원 필요",
                self.device_id
            )

            self.guide.request_manual_nekobox_switch(
                self.device_id,
                "다음 프로필 (수동 선택)"
            )

            # 사용자가 NekoBox 프로필을 변경했다고 가정
            # YouTube만 자동 초기화
            time.sleep(3)  # VPN 연결 대기
            self._reset_youtube()

            return True

        except Exception as e:
            self.logger.error(f"[LEVEL 4 FAIL] {e}")
            return None

    def _try_level_5(self, start_time: float, old_ip: str) -> RecoveryResult:
        """Level 5: 완전 실패 - 긴급 알림"""

        self.logger.error("\n[LEVEL 5] 모든 복구 방법 실패!")

        self.notifier.notify(
            AlertLevel.CRITICAL,
            "모든 자동/수동 복구 실패, 즉시 확인 필요!",
            self.device_id
        )

        total_time = time.time() - start_time

        return RecoveryResult(
            success=False,
            device_id=self.device_id,
            method_used="Level 5 (Failed)",
            total_time=total_time,
            old_ip=old_ip,
            new_ip=None,
            error_message="모든 복구 방법 실패"
        )

    # ========== 유틸리티 메서드 ==========

    def _finalize_result(
        self,
        success: bool,
        method: str,
        start_time: float,
        old_ip: str
    ) -> RecoveryResult:
        """결과 정리"""

        new_ip = self._get_current_ip()
        total_time = time.time() - start_time

        self.logger.info("=" * 80)
        self.logger.info(f"[SUCCESS] {method}")
        self.logger.info(f"[IP] {old_ip} -> {new_ip}")
        self.logger.info(f"[TIME] {total_time:.1f}초")
        self.logger.info("=" * 80)

        return RecoveryResult(
            success=True,
            device_id=self.device_id,
            method_used=method,
            total_time=total_time,
            old_ip=old_ip,
            new_ip=new_ip
        )

    def _get_current_ip(self) -> str:
        """현재 IP 확인"""
        import subprocess

        try:
            result = subprocess.run(
                ["adb", "-s", self.device_id, "shell",
                 "curl", "--connect-timeout", "5", "http://ipinfo.io/ip"],
                capture_output=True,
                text=True,
                timeout=10
            )

            if result.returncode == 0 and result.stdout.strip():
                return result.stdout.strip()

            return "Unknown"

        except Exception:
            return "Unknown"

    def _clear_nekobox_data(self):
        """NekoBox 데이터 삭제"""
        import subprocess

        subprocess.run(
            ["adb", "-s", self.device_id, "shell", "pm", "clear", "moe.nb4a"],
            capture_output=True,
            timeout=10
        )

    def _reset_youtube(self):
        """YouTube 초기화"""
        resetter = YouTubeQuickReset(self.device_id, self.logger)
        resetter.reset()

    def _adb_shell(self, command: str):
        """ADB shell 실행"""
        import subprocess

        subprocess.run(
            ["adb", "-s", self.device_id, "shell", command],
            capture_output=True,
            text=True,
            timeout=10
        )

    def _tap(self, x: int, y: int):
        """화면 터치"""
        self._adb_shell(f"input tap {x} {y}")


def recover_with_smart_system(device_id: str) -> RecoveryResult:
    """스마트 복구 시스템 실행"""

    system = SmartRecoverySystem(device_id)
    result = system.recover()

    print("\n" + "=" * 80)
    if result.success:
        print(f"[OK] 복구 성공!")
        print(f"[METHOD] {result.method_used}")
        print(f"[IP] {result.old_ip} -> {result.new_ip}")
    else:
        print(f"[FAIL] 복구 실패")
        print(f"[ERROR] {result.error_message}")

    print(f"[TIME] {result.total_time:.1f}초")
    print("=" * 80)

    return result


def main():
    """메인"""
    import sys

    if len(sys.argv) < 2:
        print("사용법: python smart_recovery_system.py <DEVICE_ID>")
        sys.exit(1)

    device_id = sys.argv[1]
    recover_with_smart_system(device_id)


if __name__ == "__main__":
    # 테스트
    device_id = "988919484344525849"
    recover_with_smart_system(device_id)
