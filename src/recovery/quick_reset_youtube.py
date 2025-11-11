"""
YouTube 빠른 초기화 (Google 계정 인증 해제)
공장초기화 없이 YouTube 앱만 초기화하여 새로운 계정으로 다시 시작

공장초기화: 3-5분
이 방법: 5-10초

사용법:
    python quick_reset_youtube.py --device DEVICE_ID
    python quick_reset_youtube.py --all
"""

from __future__ import annotations
import time
import subprocess
from pathlib import Path
from typing import List, Dict
from dataclasses import dataclass
import argparse

from adapters.app_logger import AppLogger
from phoneboard_manager import PhoneBoardManager


@dataclass
class QuickResetResult:
    """빠른 초기화 결과"""
    success: bool
    device_id: str
    total_time: float
    methods_used: List[str]
    error_message: str = ""


class YouTubeQuickReset:
    """YouTube 빠른 초기화"""

    def __init__(self, device_id: str):
        self.device_id = device_id
        self.logger = AppLogger()
        self.methods_used = []

    def reset_youtube(self) -> QuickResetResult:
        """YouTube 초기화 실행"""
        try:
            self.logger.info("=" * 80)
            self.logger.info(f"[RESET] YouTube 빠른 초기화 시작")
            self.logger.info(f"[DEVICE] {self.device_id}")
            self.logger.info("=" * 80)

            start_time = time.time()

            # Method 1: YouTube 앱 데이터 및 캐시 삭제
            self.logger.info(f"\n[METHOD 1] YouTube 앱 데이터 삭제...")
            self._clear_youtube_data()
            self.methods_used.append("앱 데이터 삭제")

            # Method 2: Google Play Services 캐시 삭제 (선택)
            self.logger.info(f"\n[METHOD 2] Google Play Services 캐시 삭제...")
            self._clear_play_services_cache()
            self.methods_used.append("Play Services 캐시")

            # Method 3: Google 계정 제거 (선택)
            self.logger.info(f"\n[METHOD 3] Google 계정 확인...")
            self._check_google_accounts()
            self.methods_used.append("계정 확인")

            # Method 4: YouTube 재실행
            self.logger.info(f"\n[METHOD 4] YouTube 재실행...")
            self._restart_youtube()
            self.methods_used.append("YouTube 재실행")

            total_time = time.time() - start_time

            self.logger.info("=" * 80)
            self.logger.info(f"[SUCCESS] YouTube 초기화 완료! (소요 시간: {total_time:.1f}초)")
            self.logger.info("=" * 80)

            return QuickResetResult(
                success=True,
                device_id=self.device_id,
                total_time=total_time,
                methods_used=self.methods_used
            )

        except Exception as e:
            total_time = time.time() - start_time
            error_msg = str(e)

            self.logger.error("=" * 80)
            self.logger.error(f"[FAIL] YouTube 초기화 실패: {error_msg}")
            self.logger.error("=" * 80)

            return QuickResetResult(
                success=False,
                device_id=self.device_id,
                total_time=total_time,
                methods_used=self.methods_used,
                error_message=error_msg
            )

    # ========== 초기화 메서드 ==========

    def _clear_youtube_data(self):
        """YouTube 앱 데이터 완전 삭제"""
        # YouTube 강제 종료
        result = self._adb_command("shell am force-stop com.google.android.youtube")
        if result.returncode == 0:
            self.logger.info("  [OK] YouTube 강제 종료")

        time.sleep(1)

        # 앱 데이터 삭제 (모든 로그인 정보, 캐시, 설정 삭제)
        result = self._adb_command("shell pm clear com.google.android.youtube")

        if result.returncode == 0:
            self.logger.info("  [OK] YouTube 앱 데이터 완전 삭제 성공!")
            self.logger.info("  [INFO] 로그인 정보, 캐시, 설정이 모두 삭제되었습니다")
        else:
            self.logger.warning(f"  [WARNING] 앱 데이터 삭제 실패: {result.stderr}")
            raise Exception("YouTube 앱 데이터 삭제 실패")

    def _clear_play_services_cache(self):
        """Google Play Services 캐시 삭제 (선택)"""
        try:
            # Google Play Services 캐시만 삭제 (데이터는 유지)
            result = self._adb_command("shell pm clear --cache-only com.google.android.gms")

            if result.returncode == 0:
                self.logger.info("  [OK] Google Play Services 캐시 삭제")
            else:
                self.logger.warning("  [WARNING] 캐시 삭제 실패 (무시 가능)")

        except Exception as e:
            self.logger.warning(f"  [WARNING] Play Services 캐시 삭제 실패: {e} (무시 가능)")

    def _check_google_accounts(self):
        """Google 계정 확인"""
        try:
            # 등록된 Google 계정 확인
            result = self._adb_command("shell dumpsys account")

            if "google.com" in result.stdout:
                account_count = result.stdout.count("@gmail.com") + result.stdout.count("@googlemail.com")
                self.logger.info(f"  [INFO] Google 계정 {account_count}개 등록됨")

                # 계정 제거는 사용자가 직접 하도록 안내
                if account_count > 0:
                    self.logger.warning(f"  [TIP] Google 계정 완전 제거를 원하면:")
                    self.logger.warning(f"        설정 → 계정 → Google → 계정 제거")
            else:
                self.logger.info("  [INFO] Google 계정 없음")

        except Exception as e:
            self.logger.warning(f"  [WARNING] 계정 확인 실패: {e} (무시 가능)")

    def _restart_youtube(self):
        """YouTube 재실행"""
        time.sleep(2)  # 안정화 대기

        # YouTube 실행
        result = self._adb_command("shell am start -n com.google.android.youtube/.HomeActivity")

        if result.returncode == 0:
            self.logger.info("  [OK] YouTube 재실행 성공")
            self.logger.info("  [INFO] 이제 새로운 계정으로 로그인할 수 있습니다")
        else:
            self.logger.warning("  [WARNING] YouTube 재실행 실패 (수동 실행 가능)")

        time.sleep(3)  # 앱 로딩 대기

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


def reset_single_device(device_id: str) -> QuickResetResult:
    """단일 디바이스 초기화"""
    resetter = YouTubeQuickReset(device_id)
    result = resetter.reset_youtube()

    print("\n" + "=" * 80)
    if result.success:
        print(f"[OK] [{result.device_id}] YouTube 초기화 성공!")
    else:
        print(f"[FAIL] [{result.device_id}] YouTube 초기화 실패!")
        print(f"[ERROR] {result.error_message}")

    print(f"[TIME] 소요 시간: {result.total_time:.1f}초")
    print(f"[METHODS] 사용된 방법: {', '.join(result.methods_used)}")
    print("=" * 80)

    return result


def reset_multiple_devices(device_ids: List[str]) -> Dict[str, QuickResetResult]:
    """여러 디바이스 일괄 초기화"""
    print("\n" + "=" * 80)
    print(f"[BATCH] {len(device_ids)}대 디바이스 YouTube 일괄 초기화")
    print("=" * 80)

    results = {}

    for i, device_id in enumerate(device_ids, 1):
        print(f"\n[{i}/{len(device_ids)}] {device_id} 초기화 중...")

        resetter = YouTubeQuickReset(device_id)
        result = resetter.reset_youtube()
        results[device_id] = result

        if i < len(device_ids):
            time.sleep(1)  # 디바이스 간 간격

    # 통계
    success_count = sum(1 for r in results.values() if r.success)
    avg_time = sum(r.total_time for r in results.values()) / len(results)

    print("\n" + "=" * 80)
    print(f"[통계]")
    print(f"  - 전체: {len(device_ids)}대")
    print(f"  - 성공: {success_count}대 ({success_count/len(device_ids)*100:.1f}%)")
    print(f"  - 실패: {len(device_ids) - success_count}대")
    print(f"  - 평균 소요 시간: {avg_time:.1f}초")
    print("=" * 80)

    # 상세 결과
    print(f"\n[상세 결과]")
    for device_id, result in results.items():
        status = "[OK]" if result.success else "[FAIL]"
        print(f"  {status} {device_id[:16]} - {result.total_time:.1f}초")

    return results


def main():
    """메인"""
    parser = argparse.ArgumentParser(description="YouTube 빠른 초기화 (계정 인증 해제)")
    parser.add_argument("--device", type=str, help="디바이스 ID")
    parser.add_argument("--devices", nargs="+", type=str, help="여러 디바이스 ID")
    parser.add_argument("--all", action="store_true", help="모든 디바이스")

    args = parser.parse_args()

    try:
        logger = AppLogger()
        phoneboard = PhoneBoardManager(logger)

        # 디바이스 목록
        all_devices = phoneboard.scan_devices()
        online_devices = [d for d in all_devices if "offline" not in d.lower()]

        print(f"\n[INFO] 온라인 디바이스: {len(online_devices)}대")

        # 초기화 대상 결정
        if args.device:
            # 단일 디바이스
            reset_single_device(args.device)

        elif args.devices:
            # 지정된 여러 디바이스
            reset_multiple_devices(args.devices)

        elif args.all:
            # 모든 디바이스
            print(f"\n[WARNING] 전체 {len(online_devices)}대 YouTube 초기화 중...")
            response = input(f"계속하시겠습니까? (y/n): ").strip().lower()

            if response == 'y':
                reset_multiple_devices(online_devices)
            else:
                print("[CANCEL] 사용자가 취소했습니다")

        else:
            # 기본: 첫 번째 디바이스
            print(f"\n[INFO] 첫 번째 디바이스 초기화 (전체는 --all 사용)")
            reset_single_device(online_devices[0])

    except KeyboardInterrupt:
        print("\n\n[CANCEL] 사용자가 중단했습니다")

    except Exception as e:
        print(f"\n[ERROR] 오류 발생: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
