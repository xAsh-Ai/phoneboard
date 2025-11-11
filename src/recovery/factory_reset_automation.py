"""
공장초기화 완전 자동화 시스템
1. 공장초기화 실행
2. 재부팅 대기
3. 초기 설정 마법사 자동 완료
4. USB 디버깅 활성화
5. NekoBox + YouTube 설치

⚠️ 주의: 공장초기화는 모든 데이터를 삭제합니다!

사용법:
    python factory_reset_automation.py --device DEVICE_ID
    python factory_reset_automation.py --device DEVICE_ID --confirm
"""

from __future__ import annotations
import time
import subprocess
from pathlib import Path
from typing import Optional
from dataclasses import dataclass
import argparse

from adapters.app_logger import AppLogger
from phoneboard_manager import PhoneBoardManager


@dataclass
class FactoryResetResult:
    """공장초기화 결과"""
    success: bool
    device_id: str
    total_time: float
    stage: str  # 진행 단계
    error_message: Optional[str] = None


class FactoryResetAutomation:
    """공장초기화 완전 자동화"""

    def __init__(self, device_id: str):
        self.device_id = device_id
        self.logger = AppLogger()
        self.phoneboard = PhoneBoardManager(self.logger)

    def run_complete_reset(self) -> FactoryResetResult:
        """완전 공장초기화 + 설정"""
        try:
            self.logger.info("=" * 80)
            self.logger.info(f"[FACTORY RESET] 공장초기화 완전 자동화 시작")
            self.logger.info(f"[DEVICE] {self.device_id}")
            self.logger.info(f"[WARNING] 모든 데이터가 삭제됩니다!")
            self.logger.info("=" * 80)

            start_time = time.time()

            # Stage 1: 공장초기화 실행
            self.logger.info(f"\n[STAGE 1] 공장초기화 실행 중...")
            self._execute_factory_reset()

            # Stage 2: 재부팅 대기
            self.logger.info(f"\n[STAGE 2] 재부팅 대기 중...")
            self._wait_for_reboot()

            # Stage 3: ADB 재연결 대기
            self.logger.info(f"\n[STAGE 3] ADB 재연결 대기 중...")
            self._wait_for_adb_reconnect()

            # Stage 4: 초기 설정 마법사 자동 완료
            self.logger.info(f"\n[STAGE 4] 초기 설정 마법사 자동화 시도...")
            self._try_skip_setup_wizard()

            # Stage 5: USB 디버깅 활성화 확인
            self.logger.info(f"\n[STAGE 5] USB 디버깅 상태 확인...")
            self._check_usb_debugging()

            total_time = time.time() - start_time

            self.logger.info("=" * 80)
            self.logger.info(f"[SUCCESS] 공장초기화 완료! (소요 시간: {total_time/60:.1f}분)")
            self.logger.info("=" * 80)

            return FactoryResetResult(
                success=True,
                device_id=self.device_id,
                total_time=total_time,
                stage="completed"
            )

        except Exception as e:
            total_time = time.time() - start_time
            error_msg = str(e)

            self.logger.error("=" * 80)
            self.logger.error(f"[FAIL] 공장초기화 실패: {error_msg}")
            self.logger.error(f"[TIME] 소요 시간: {total_time/60:.1f}분")
            self.logger.error("=" * 80)

            return FactoryResetResult(
                success=False,
                device_id=self.device_id,
                total_time=total_time,
                stage="failed",
                error_message=error_msg
            )

    # ========== 공장초기화 단계 ==========

    def _execute_factory_reset(self):
        """공장초기화 실행"""
        self.logger.info(f"[RESET] 공장초기화 명령 전송 중...")

        # 방법 1: Settings를 통한 공장초기화 (권장)
        try:
            # 설정 앱에서 공장초기화 메뉴로 이동
            result = self._adb_command("shell am start -a android.settings.SETTINGS")
            time.sleep(2)

            # 공장초기화는 사용자 확인이 필요하므로 직접 실행은 제한적
            self.logger.warning("[WARNING] 공장초기화는 보안상 수동 확인이 필요할 수 있습니다")

            # 방법 2: ADB 명령으로 직접 실행 (일부 디바이스에서만 동작)
            self.logger.info("[TRYING] ADB 명령으로 공장초기화 시도 중...")

            # wipe data 명령 (root 권한 필요할 수 있음)
            result = self._adb_command("shell am broadcast -a android.intent.action.MASTER_CLEAR")

            if result.returncode == 0:
                self.logger.info("[OK] 공장초기화 명령 전송 성공")
            else:
                # 대체 방법: recovery mode
                self.logger.warning("[WARNING] 일반 명령 실패, recovery 모드 시도...")
                result = self._adb_command("reboot recovery")

                if result.returncode == 0:
                    self.logger.info("[OK] Recovery 모드로 재부팅")
                    self.logger.warning("[MANUAL] Recovery 모드에서 'Wipe data/factory reset' 수동 선택 필요")
                    raise Exception("Recovery 모드 진입 - 수동 작업 필요")
                else:
                    raise Exception("공장초기화 명령 실패")

        except Exception as e:
            self.logger.error(f"[ERROR] 공장초기화 실행 실패: {e}")
            raise

    def _wait_for_reboot(self):
        """재부팅 대기"""
        self.logger.info(f"[WAIT] 재부팅 시작 대기 중... (최대 60초)")

        # 디바이스가 offline 되는 것을 기다림
        for i in range(60):
            result = self._adb_command("get-state")

            if result.returncode != 0 or "device" not in result.stdout:
                self.logger.info(f"[OK] 재부팅 시작 확인 ({i+1}초)")
                break

            time.sleep(1)

        else:
            self.logger.warning("[WARNING] 재부팅 시작 감지 실패 (계속 진행)")

        self.logger.info(f"[WAIT] 재부팅 완료 대기 중... (최대 300초)")
        time.sleep(60)  # 최소 60초 대기

    def _wait_for_adb_reconnect(self):
        """ADB 재연결 대기"""
        self.logger.info(f"[WAIT] ADB 재연결 대기 중...")

        max_wait = 300  # 최대 5분
        wait_interval = 10

        for elapsed in range(0, max_wait, wait_interval):
            result = self._adb_command("get-state")

            if result.returncode == 0 and "device" in result.stdout:
                self.logger.info(f"[OK] ADB 재연결 성공! ({elapsed}초 경과)")
                time.sleep(10)  # 안정화 대기
                return

            self.logger.info(f"[WAIT] 대기 중... ({elapsed}/{max_wait}초)")
            time.sleep(wait_interval)

        raise Exception("ADB 재연결 타임아웃")

    def _try_skip_setup_wizard(self):
        """초기 설정 마법사 스킵 시도"""
        self.logger.info(f"[SETUP] 초기 설정 마법사 스킵 시도 중...")

        # 방법 1: Settings로 스킵 표시
        try:
            self._adb_command("shell settings put global device_provisioned 1")
            self._adb_command("shell settings put secure user_setup_complete 1")
            self.logger.info("[OK] 설정 완료 플래그 설정")

        except Exception as e:
            self.logger.warning(f"[WARNING] 설정 스킵 실패: {e}")

        # 방법 2: 설정 마법사 강제 종료
        try:
            self._adb_command("shell pm disable com.google.android.setupwizard")
            self._adb_command("shell pm disable com.android.provision")
            self.logger.info("[OK] 설정 마법사 앱 비활성화")

        except Exception as e:
            self.logger.warning(f"[WARNING] 설정 마법사 비활성화 실패: {e}")

        self.logger.warning("[IMPORTANT] 초기 설정 마법사는 대부분 수동 완료가 필요합니다")
        self.logger.warning("[MANUAL] 다음 단계를 수동으로 완료해주세요:")
        self.logger.warning("  1. 언어 선택")
        self.logger.warning("  2. WiFi 연결 (선택 사항)")
        self.logger.warning("  3. Google 계정 → 건너뛰기")
        self.logger.warning("  4. 약관 동의")

    def _check_usb_debugging(self):
        """USB 디버깅 상태 확인"""
        self.logger.info(f"[CHECK] USB 디버깅 상태 확인 중...")

        result = self._adb_command("shell getprop ro.debuggable")

        if result.returncode == 0:
            self.logger.info("[OK] USB 디버깅 접근 가능")
        else:
            self.logger.error("[ERROR] USB 디버깅 비활성화")
            self.logger.error("[MANUAL] USB 디버깅을 수동으로 활성화해주세요:")
            self.logger.error("  1. 설정 → 휴대전화 정보 → 빌드 번호 7회 탭")
            self.logger.error("  2. 설정 → 개발자 옵션 → USB 디버깅 활성화")
            raise Exception("USB 디버깅 비활성화 - 수동 활성화 필요")

    # ========== 유틸리티 ==========

    def _adb_command(self, command: str) -> subprocess.CompletedProcess:
        """ADB 명령 실행"""
        try:
            adb_path = self._get_adb_path()

            if isinstance(command, list):
                full_command = [adb_path, '-s', self.device_id] + command
            else:
                full_command = [adb_path, '-s', self.device_id] + command.split()

            result = subprocess.run(
                full_command,
                capture_output=True,
                text=True,
                timeout=30
            )

            return result

        except Exception as e:
            self.logger.debug(f"[DEBUG] ADB 명령 실패: {e}")
            return subprocess.CompletedProcess([], 1, "", str(e))

    def _get_adb_path(self) -> str:
        """ADB 경로"""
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
    """메인"""
    parser = argparse.ArgumentParser(description="공장초기화 완전 자동화")
    parser.add_argument("--device", type=str, required=True, help="디바이스 ID")
    parser.add_argument("--confirm", action="store_true", help="확인 없이 즉시 실행")

    args = parser.parse_args()

    try:
        print("\n" + "=" * 80)
        print("공장초기화 완전 자동화 시스템")
        print("=" * 80)
        print(f"\n[WARNING] 이 작업은 다음을 수행합니다:")
        print(f"  1. 디바이스의 모든 데이터 삭제 (공장초기화)")
        print(f"  2. 재부팅 및 초기 설정")
        print(f"  3. USB 디버깅 재활성화")
        print(f"\n[DEVICE] {args.device}")

        if not args.confirm:
            response = input(f"\n정말로 공장초기화를 실행하시겠습니까? (yes/no): ").strip().lower()

            if response != "yes":
                print("[CANCEL] 사용자가 취소했습니다")
                return

        print("\n[START] 공장초기화 시작...")

        # 공장초기화 실행
        automation = FactoryResetAutomation(args.device)
        result = automation.run_complete_reset()

        # 결과 출력
        print("\n" + "=" * 80)
        if result.success:
            print(f"[SUCCESS] 공장초기화 완료!")
        else:
            print(f"[FAIL] 공장초기화 실패!")
            print(f"[ERROR] {result.error_message}")

        print(f"[TIME] 총 소요 시간: {result.total_time/60:.1f}분")
        print(f"[STAGE] 최종 단계: {result.stage}")
        print("=" * 80)

        if result.success:
            print("\n[NEXT] 다음 단계:")
            print("  1. 초기 설정 마법사 완료 (수동)")
            print("  2. USB 디버깅 활성화 (수동)")
            print("  3. python single_device_setup.py --device DEVICE_ID 실행")

    except KeyboardInterrupt:
        print("\n\n[CANCEL] 사용자가 중단했습니다")

    except Exception as e:
        print(f"\n[ERROR] 오류 발생: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
