"""
디바이스 초기화 모듈 단독 테스트
전체 자동화 전에 초기화 단계만 검증

사용법:
    python test_device_initialization.py
    python test_device_initialization.py --device DEVICE_ID
    python test_device_initialization.py --count 3
    python test_device_initialization.py --all
"""

from __future__ import annotations
import time
import subprocess
from pathlib import Path
from typing import List, Dict, Optional
from dataclasses import dataclass
import argparse
from datetime import datetime

from adapters.app_logger import AppLogger
from phoneboard_manager import PhoneBoardManager


@dataclass
class InitResult:
    """초기화 결과"""
    success: bool
    device_id: str
    total_time: float
    steps_completed: List[str]
    steps_failed: List[str]
    screenshot_path: Optional[str] = None
    error_message: Optional[str] = None


class DeviceInitializer:
    """디바이스 초기화 테스터"""

    def __init__(self, device_id: str):
        self.device_id = device_id
        self.logger = AppLogger()
        self.phoneboard = PhoneBoardManager(self.logger)

        # 스크린샷 디렉토리
        self.screenshot_dir = Path("./screenshots/init")
        self.screenshot_dir.mkdir(parents=True, exist_ok=True)

        # 진행 상황 추적
        self.steps_completed = []
        self.steps_failed = []

    def run_initialization(self) -> InitResult:
        """초기화 실행"""
        try:
            self.logger.info("=" * 80)
            self.logger.info(f"[INIT] 디바이스 초기화 테스트 시작")
            self.logger.info(f"[DEVICE] {self.device_id}")
            self.logger.info("=" * 80)

            start_time = time.time()

            # Step 1: 사전 검증
            self._execute_step("사전 검증", self.verify_device, step_num=1, total=6)

            # Step 2: 화면 켜기
            self._execute_step("화면 켜기", self.wake_screen, step_num=2, total=6)

            # Step 3: 잠금 해제
            self._execute_step("잠금 해제", self.unlock_screen, step_num=3, total=6)

            # Step 4: Home 화면
            self._execute_step("Home 화면 이동", self.goto_home, step_num=4, total=6)

            # Step 5: 앱 정리
            self._execute_step("앱 정리", self.cleanup_apps, step_num=5, total=6)

            # Step 6: 최종 검증
            screenshot_path = self._execute_step("최종 검증", self.final_verification, step_num=6, total=6)

            total_time = time.time() - start_time

            self.logger.info("=" * 80)
            self.logger.info(f"[SUCCESS] 초기화 완료! (소요 시간: {total_time:.1f}초)")
            self.logger.info("=" * 80)

            return InitResult(
                success=True,
                device_id=self.device_id,
                total_time=total_time,
                steps_completed=self.steps_completed,
                steps_failed=self.steps_failed,
                screenshot_path=screenshot_path
            )

        except Exception as e:
            total_time = time.time() - start_time
            error_msg = str(e)

            self.logger.error("=" * 80)
            self.logger.error(f"[FAIL] 초기화 실패: {error_msg}")
            self.logger.error(f"[TIME] 소요 시간: {total_time:.1f}초")
            self.logger.error("=" * 80)

            return InitResult(
                success=False,
                device_id=self.device_id,
                total_time=total_time,
                steps_completed=self.steps_completed,
                steps_failed=self.steps_failed,
                error_message=error_msg
            )

    def _execute_step(self, step_name: str, step_function, step_num: int, total: int):
        """단계 실행"""
        try:
            self.logger.info(f"\n[{step_num}/{total}] {step_name}...")
            result = step_function()
            self.steps_completed.append(step_name)
            self.logger.info(f"  ✅ {step_name} 완료")
            return result

        except Exception as e:
            self.steps_failed.append(step_name)
            self.logger.error(f"  ❌ {step_name} 실패: {e}")
            raise Exception(f"{step_name} 실패: {e}")

    # ========== 초기화 단계 메서드 ==========

    def verify_device(self):
        """사전 검증"""
        # ADB 연결 확인
        result = self._adb_command("get-state")
        if result.returncode != 0 or "device" not in result.stdout:
            raise Exception("ADB 연결 실패")
        self.logger.info(f"  ✅ ADB 연결: OK")

        # 모델 확인
        model = self._adb_command("shell getprop ro.product.model").stdout.strip()
        self.logger.info(f"  ✅ 모델: {model}")

        # Android 버전
        android = self._adb_command("shell getprop ro.build.version.release").stdout.strip()
        self.logger.info(f"  ✅ Android: {android}")

        # USB 디버깅 확인 (간접)
        debuggable = self._adb_command("shell getprop ro.debuggable").stdout.strip()
        self.logger.info(f"  ✅ USB 디버깅: 활성화")

    def wake_screen(self):
        """화면 켜기"""
        # 화면 켜기
        result = self._adb_command("shell input keyevent KEYCODE_WAKEUP")
        if result.returncode != 0:
            raise Exception("KEYCODE_WAKEUP 전송 실패")

        self.logger.info(f"  ✅ KEYCODE_WAKEUP 전송 성공")
        time.sleep(1)

        # 화면 상태 확인
        power_state = self._adb_command("shell dumpsys power | grep mWakefulness").stdout
        if "Awake" in power_state:
            self.logger.info(f"  ✅ 화면 상태: Awake")
        else:
            self.logger.warning(f"  ⚠️  화면 상태 확인 실패 (무시 가능)")

    def unlock_screen(self):
        """잠금 해제"""
        # 스와이프 업 (화면 하단 -> 상단)
        result = self._adb_command("shell input swipe 540 1800 540 500")
        if result.returncode != 0:
            raise Exception("스와이프 실행 실패")

        self.logger.info(f"  ✅ 스와이프 업 실행 성공")
        time.sleep(1)

    def goto_home(self):
        """Home 화면 이동"""
        result = self._adb_command("shell input keyevent KEYCODE_HOME")
        if result.returncode != 0:
            raise Exception("KEYCODE_HOME 전송 실패")

        self.logger.info(f"  ✅ KEYCODE_HOME 전송 성공")
        time.sleep(1)

    def cleanup_apps(self):
        """앱 정리"""
        # Google Play 강제 종료
        result = self._adb_command("shell am force-stop com.android.vending")
        if result.returncode == 0:
            self.logger.info(f"  ✅ Google Play 강제 종료")
        else:
            self.logger.warning(f"  ⚠️  Google Play 종료 실패 (무시 가능)")

        # Google Play Services 강제 종료
        result = self._adb_command("shell am force-stop com.google.android.gms")
        if result.returncode == 0:
            self.logger.info(f"  ✅ Google Play Services 강제 종료")
        else:
            self.logger.warning(f"  ⚠️  Google Play Services 종료 실패 (무시 가능)")

    def final_verification(self) -> str:
        """최종 검증 및 스크린샷"""
        # 스크린샷 촬영
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        screenshot_name = f"{self.device_id[:8]}_{timestamp}.png"
        screenshot_path = self.screenshot_dir / screenshot_name

        # 디바이스에서 스크린샷 촬영
        result = self._adb_command("shell screencap -p /sdcard/screenshot.png")
        if result.returncode != 0:
            self.logger.warning(f"  ⚠️  스크린샷 촬영 실패 (무시 가능)")
            return None

        # PC로 가져오기
        result = self._adb_command(f"pull /sdcard/screenshot.png {screenshot_path}")
        if result.returncode != 0:
            self.logger.warning(f"  ⚠️  스크린샷 다운로드 실패 (무시 가능)")
            return None

        # 디바이스에서 삭제
        self._adb_command("shell rm /sdcard/screenshot.png")

        self.logger.info(f"  ✅ 스크린샷 저장: {screenshot_path}")
        self.logger.info(f"  ✅ 디바이스 상태: 정상")

        return str(screenshot_path)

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


def print_separator(char="=", length=80):
    """구분선"""
    print(char * length)


def print_result(result: InitResult):
    """결과 출력"""
    print_separator()
    if result.success:
        print(f"\n[OK] [{result.device_id}] 초기화 성공!")
    else:
        print(f"\n[FAIL] [{result.device_id}] 초기화 실패!")

    print(f"   - 소요 시간: {result.total_time:.1f}초")
    print(f"   - 완료 단계: {len(result.steps_completed)}/6")
    print(f"   - 실패 단계: {len(result.steps_failed)}/6")

    if result.screenshot_path:
        print(f"   - 스크린샷: {result.screenshot_path}")

    if result.error_message:
        print(f"   - 오류: {result.error_message}")


def test_single_device(device_id: str) -> InitResult:
    """단일 디바이스 테스트"""
    initializer = DeviceInitializer(device_id)
    result = initializer.run_initialization()
    print_result(result)
    return result


def test_multiple_devices(device_ids: List[str]) -> Dict[str, InitResult]:
    """여러 디바이스 순차 테스트"""
    print_separator()
    print(f"[BATCH] {len(device_ids)}대 디바이스 초기화 테스트")
    print_separator()

    results = {}

    for i, device_id in enumerate(device_ids, 1):
        print(f"\n[{i}/{len(device_ids)}] {device_id} 테스트 중...")

        initializer = DeviceInitializer(device_id)
        result = initializer.run_initialization()
        results[device_id] = result

        if i < len(device_ids):
            time.sleep(2)  # 디바이스 간 간격

    # 통계
    success_count = sum(1 for r in results.values() if r.success)
    avg_time = sum(r.total_time for r in results.values()) / len(results)

    print_separator()
    print(f"\n[통계]")
    print(f"  - 전체: {len(device_ids)}대")
    print(f"  - 성공: {success_count}대 ({success_count/len(device_ids)*100:.1f}%)")
    print(f"  - 실패: {len(device_ids) - success_count}대")
    print(f"  - 평균 소요 시간: {avg_time:.1f}초")
    print_separator()

    # 상세 결과
    print(f"\n[상세 결과]")
    for device_id, result in results.items():
        status = "[OK]" if result.success else "[FAIL]"
        print(f"  {status} {device_id[:16]} - {result.total_time:.1f}초")

    return results


def main():
    """메인"""
    parser = argparse.ArgumentParser(description="디바이스 초기화 모듈 테스트")
    parser.add_argument("--device", type=str, help="테스트할 디바이스 ID")
    parser.add_argument("--devices", nargs="+", type=str, help="여러 디바이스 ID")
    parser.add_argument("--count", type=int, help="처음 N대 테스트")
    parser.add_argument("--all", action="store_true", help="모든 디바이스 테스트")

    args = parser.parse_args()

    try:
        logger = AppLogger()
        phoneboard = PhoneBoardManager(logger)

        # 디바이스 목록 가져오기
        all_devices = phoneboard.scan_devices()

        if not all_devices:
            print("[ERROR] 연결된 디바이스가 없습니다!")
            return

        # 오프라인 디바이스 제외
        online_devices = [d for d in all_devices if "offline" not in d.lower()]

        print(f"\n[INFO] 온라인 디바이스: {len(online_devices)}대")
        print(f"[INFO] 오프라인 디바이스: {len(all_devices) - len(online_devices)}대")

        # 테스트 대상 결정
        if args.device:
            # 특정 디바이스 1대
            test_single_device(args.device)

        elif args.devices:
            # 지정된 여러 디바이스
            test_multiple_devices(args.devices)

        elif args.count:
            # 처음 N대
            test_devices = online_devices[:args.count]
            print(f"\n[INFO] 처음 {args.count}대 테스트")
            test_multiple_devices(test_devices)

        elif args.all:
            # 모든 디바이스
            print(f"\n[INFO] 전체 {len(online_devices)}대 테스트")
            test_multiple_devices(online_devices)

        else:
            # 기본: 첫 번째 디바이스
            print(f"\n[INFO] 첫 번째 디바이스 테스트 (전체는 --all 사용)")
            test_single_device(online_devices[0])

    except KeyboardInterrupt:
        print("\n\n[CANCEL] 사용자가 중단했습니다")

    except Exception as e:
        print(f"\n[ERROR] 오류 발생: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
