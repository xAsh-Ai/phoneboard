"""
구글 계정 플래그 자동 복구 시스템 (완전 자동화)
YouTube 인증 요청 발생 시 자동으로:
1. 기존 NekoBox 프로필 삭제
2. 새 NekoBox 프로필 생성 (새 IP)
3. VPN 재연결
4. YouTube 앱 데이터 완전 초기화 (pm clear)
5. YouTube 재실행

소요 시간: 30-40초 (프로필 생성 포함)
공장초기화: 필요 없음

사용법:
    python google_ban_recovery.py --device DEVICE_ID
    python google_ban_recovery.py --all
"""

from __future__ import annotations
import time
import subprocess
from pathlib import Path
from typing import List, Dict, Optional
from dataclasses import dataclass
import argparse

from adapters.app_logger import AppLogger
from phoneboard_manager import PhoneBoardManager
from nekobox_profile_manager import NekoBoxProfileManager, ProxyProfile


@dataclass
class RecoveryResult:
    """복구 결과"""
    success: bool
    device_id: str
    total_time: float
    old_ip: Optional[str] = None
    new_ip: Optional[str] = None
    old_profile: Optional[str] = None
    new_profile: Optional[str] = None
    steps_completed: List[str] = None
    error_message: Optional[str] = None


class GoogleBanRecovery:
    """구글 플래그 자동 복구 (완전 자동화)"""

    # 프록시 풀 (순환 사용)
    PROXY_POOL = [
        {"server": "211.254.26.175", "port": 5075, "username": "nicegolf", "password": "1234"},
        {"server": "211.254.24.120", "port": 4020, "username": "nicegolf", "password": "1234"},
    ]

    def __init__(self, device_id: str):
        self.device_id = device_id
        self.logger = AppLogger()
        self.profile_manager = NekoBoxProfileManager(self.logger)
        self.steps_completed = []
        self.current_proxy_index = 0

    def recover_from_ban(self) -> RecoveryResult:
        """구글 플래그 완전 자동 복구"""
        try:
            self.logger.info("=" * 80)
            self.logger.info(f"[RECOVERY] 구글 플래그 완전 자동 복구 시작")
            self.logger.info(f"[DEVICE] {self.device_id}")
            self.logger.info("=" * 80)

            start_time = time.time()

            # Step 1: 현재 IP 확인
            self.logger.info(f"\n[STEP 1/6] 현재 IP 확인...")
            old_ip = self._get_current_ip()
            self.steps_completed.append("현재 IP 확인")

            # Step 2: 기존 프로필 확인 및 삭제
            self.logger.info(f"\n[STEP 2/6] 기존 NekoBox 프로필 삭제...")
            old_profile_name = self._delete_old_profiles()
            self.steps_completed.append("기존 프로필 삭제")

            # Step 3: 새 프로필 생성 (새 프록시)
            self.logger.info(f"\n[STEP 3/6] 새 NekoBox 프로필 생성...")
            new_profile = self._create_new_profile()
            if not new_profile:
                raise Exception("새 프로필 생성 실패")
            self.steps_completed.append("새 프로필 생성")

            # Step 4: VPN 재연결
            self.logger.info(f"\n[STEP 4/6] VPN 재연결...")
            self._reconnect_vpn()
            self.steps_completed.append("VPN 재연결")

            # Step 5: YouTube 앱 데이터 완전 초기화
            self.logger.info(f"\n[STEP 5/6] YouTube 앱 데이터 완전 초기화...")
            self._clear_youtube_data()
            self.steps_completed.append("YouTube 데이터 삭제")

            # Step 6: YouTube 재실행
            self.logger.info(f"\n[STEP 6/6] YouTube 재실행...")
            self._restart_youtube()
            self.steps_completed.append("YouTube 재실행")

            # Step 7: 새 IP 확인
            time.sleep(3)
            new_ip = self._get_current_ip()

            total_time = time.time() - start_time

            self.logger.info("=" * 80)
            self.logger.info(f"[SUCCESS] 복구 완료! (소요 시간: {total_time:.1f}초)")
            self.logger.info(f"[IP] {old_ip} -> {new_ip}")
            self.logger.info(f"[PROFILE] {old_profile_name} -> {new_profile['name']}")
            self.logger.info("=" * 80)

            return RecoveryResult(
                success=True,
                device_id=self.device_id,
                total_time=total_time,
                old_ip=old_ip,
                new_ip=new_ip,
                old_profile=old_profile_name,
                new_profile=new_profile['name'],
                steps_completed=self.steps_completed
            )

        except Exception as e:
            total_time = time.time() - start_time
            error_msg = str(e)

            self.logger.error("=" * 80)
            self.logger.error(f"[FAIL] 복구 실패: {error_msg}")
            self.logger.error(f"[TIME] 소요 시간: {total_time:.1f}초")
            self.logger.error("=" * 80)

            return RecoveryResult(
                success=False,
                device_id=self.device_id,
                total_time=total_time,
                steps_completed=self.steps_completed,
                error_message=error_msg
            )

    # ========== 복구 단계 메서드 ==========

    def _get_current_ip(self) -> str:
        """현재 IP 확인"""
        try:
            # 방법 1: NekoBox를 통한 IP 확인
            result = self._adb_command(
                "shell curl --connect-timeout 5 -x socks5://127.0.0.1:2080 http://ipinfo.io/ip"
            )

            if result.returncode == 0 and result.stdout.strip():
                ip = result.stdout.strip()
                self.logger.info(f"  [OK] 현재 IP: {ip}")
                return ip

            # 방법 2: 직접 확인 (NekoBox 없이)
            result = self._adb_command("shell curl --connect-timeout 5 http://ipinfo.io/ip")

            if result.returncode == 0 and result.stdout.strip():
                ip = result.stdout.strip()
                self.logger.info(f"  [OK] 현재 IP: {ip}")
                return ip

            self.logger.warning(f"  [WARNING] IP 확인 실패")
            return "Unknown"

        except Exception as e:
            self.logger.warning(f"  [WARNING] IP 확인 오류: {e}")
            return "Unknown"

    def _delete_old_profiles(self) -> str:
        """기존 프로필 삭제 (UI Automator 기반)"""
        try:
            self.logger.info(f"  [INFO] NekoBox 실행 중...")

            # NekoBox 앱 실행
            self.profile_manager._launch_nekobox(self.device_id)
            time.sleep(3)

            # UI 덤프
            ui_xml = self.profile_manager._dump_ui_hierarchy(self.device_id)
            if not ui_xml:
                self.logger.warning(f"  [WARNING] UI 덤프 실패, NekoBox 재시작으로 우회")
                # NekoBox 데이터 삭제 (모든 프로필 삭제)
                self._adb_command("shell pm clear moe.nb4a")
                time.sleep(2)
                self.logger.info(f"  [OK] NekoBox 앱 데이터 삭제 (모든 프로필 초기화)")
                return "All_Profiles_Cleared"

            # 기존 프로필 목록 찾기 (간단하게 처리)
            # 실제로는 프로필 항목을 찾아서 길게 누르기 + 삭제 버튼 클릭
            # 현재는 NekoBox 앱 데이터를 삭제하여 모든 프로필 초기화
            self.logger.info(f"  [INFO] 모든 기존 프로필 삭제 (pm clear)")
            self._adb_command("shell pm clear moe.nb4a")
            time.sleep(2)
            self.logger.info(f"  [OK] 기존 프로필 삭제 완료")

            return "Old_Profiles_Deleted"

        except Exception as e:
            self.logger.warning(f"  [WARNING] 프로필 삭제 실패: {e}")
            # 실패해도 계속 진행
            return "Unknown"

    def _create_new_profile(self) -> Dict:
        """새 프록시 프로필 생성"""
        try:
            # 다음 프록시 선택 (순환)
            proxy_info = self.PROXY_POOL[self.current_proxy_index % len(self.PROXY_POOL)]
            self.current_proxy_index += 1

            # 프로필 이름에 타임스탬프 추가
            profile_name = f"PhoneBoard_{int(time.time() % 10000)}"

            # ProxyProfile 객체 생성
            profile = ProxyProfile(
                name=profile_name,
                proxy_type="socks",
                server=proxy_info["server"],
                port=proxy_info["port"],
                username=proxy_info.get("username"),
                password=proxy_info.get("password")
            )

            self.logger.info(f"  [INFO] 새 프로필: {profile.name}")
            self.logger.info(f"        {profile.server}:{profile.port}")

            # NekoBox 실행 (pm clear 후 재실행)
            self.profile_manager._launch_nekobox(self.device_id)
            time.sleep(3)

            # UI Automator를 통한 프로필 구성
            success = self.profile_manager.configure_proxy_profile(
                self.device_id,
                profile,
                method="ui_automator"
            )

            if success:
                self.logger.info(f"  [OK] 새 프로필 생성 성공: {profile.name}")
                return {
                    "name": profile.name,
                    "server": profile.server,
                    "port": profile.port
                }
            else:
                raise Exception("프로필 구성 실패")

        except Exception as e:
            self.logger.error(f"  [ERROR] 새 프로필 생성 실패: {e}")
            return None

    def _reconnect_vpn(self):
        """VPN 재연결"""
        try:
            self.logger.info(f"  [INFO] VPN 연결 중...")

            # NekoBox 실행 (VPN 연결 유도)
            self.profile_manager._launch_nekobox(self.device_id)
            time.sleep(2)

            # VPN 연결 시작 (NekoBox 앱 내에서 연결 버튼 클릭)
            # 간단하게 NekoBox 화면 중앙을 터치 (연결 버튼 위치)
            self._adb_command("shell input tap 540 960")
            time.sleep(1)

            self.logger.info(f"  [WAIT] VPN 연결 대기 중...")
            time.sleep(8)  # VPN 연결 대기

            # VPN 연결 확인
            result = self._adb_command("shell ifconfig tun0")

            if "inet" in result.stdout or "UP" in result.stdout:
                self.logger.info(f"  [OK] VPN 연결 성공")
            else:
                self.logger.warning(f"  [WARNING] VPN 상태 확인 실패 (무시 가능)")

        except Exception as e:
            self.logger.warning(f"  [WARNING] VPN 재연결 실패: {e}")
            # 실패해도 계속 진행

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
            self.logger.info("  [OK] YouTube 앱 데이터 완전 삭제!")
            self.logger.info("  [INFO] 구글 계정 로그인 정보, 캐시, 플래그 모두 삭제됨")
        else:
            self.logger.error(f"  [ERROR] 앱 데이터 삭제 실패")
            raise Exception("YouTube 앱 데이터 삭제 실패")

        time.sleep(1)

    def _restart_youtube(self):
        """YouTube 재실행"""
        time.sleep(2)

        # YouTube 실행
        result = self._adb_command(
            "shell am start -n com.google.android.youtube/.HomeActivity"
        )

        if result.returncode == 0:
            self.logger.info("  [OK] YouTube 재실행 성공")
            self.logger.info("  [INFO] 이제 새로운 계정으로 로그인하세요")
        else:
            self.logger.warning("  [WARNING] YouTube 재실행 실패 (수동 실행 가능)")

        time.sleep(3)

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


def recover_single_device(device_id: str) -> RecoveryResult:
    """단일 디바이스 복구"""
    recovery = GoogleBanRecovery(device_id)
    result = recovery.recover_from_ban()

    print("\n" + "=" * 80)
    if result.success:
        print(f"[OK] [{result.device_id}] 복구 성공!")
        print(f"[IP] {result.old_ip} -> {result.new_ip}")
        print(f"[PROFILE] {result.old_profile} -> {result.new_profile}")
    else:
        print(f"[FAIL] [{result.device_id}] 복구 실패!")
        print(f"[ERROR] {result.error_message}")

    print(f"[TIME] 소요 시간: {result.total_time:.1f}초")
    print(f"[STEPS] 완료 단계: {', '.join(result.steps_completed)}")
    print("=" * 80)

    return result


def recover_multiple_devices(device_ids: List[str]) -> Dict[str, RecoveryResult]:
    """여러 디바이스 일괄 복구"""
    print("\n" + "=" * 80)
    print(f"[BATCH] {len(device_ids)}대 디바이스 일괄 복구")
    print("=" * 80)

    results = {}

    for i, device_id in enumerate(device_ids, 1):
        print(f"\n[{i}/{len(device_ids)}] {device_id} 복구 중...")

        recovery = GoogleBanRecovery(device_id)
        result = recovery.recover_from_ban()
        results[device_id] = result

        if i < len(device_ids):
            time.sleep(2)  # 디바이스 간 간격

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
        ip_change = f"{result.old_ip} -> {result.new_ip}" if result.new_ip else "Unknown"
        print(f"  {status} {device_id[:16]} - {result.total_time:.1f}초 - {ip_change}")

    return results


def main():
    """메인"""
    parser = argparse.ArgumentParser(description="구글 플래그 자동 복구 (완전 자동화)")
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

        # 복구 대상 결정
        if args.device:
            # 단일 디바이스
            recover_single_device(args.device)

        elif args.devices:
            # 지정된 여러 디바이스
            recover_multiple_devices(args.devices)

        elif args.all:
            # 모든 디바이스
            print(f"\n[WARNING] 전체 {len(online_devices)}대 복구 중...")
            response = input(f"계속하시겠습니까? (y/n): ").strip().lower()

            if response == 'y':
                recover_multiple_devices(online_devices)
            else:
                print("[CANCEL] 사용자가 취소했습니다")

        else:
            # 기본: 첫 번째 디바이스
            print(f"\n[INFO] 첫 번째 디바이스 복구 (전체는 --all 사용)")
            recover_single_device(online_devices[0])

        # 다음 단계 안내
        print("\n[NEXT STEPS]")
        print("  1. YouTube 앱에서 새 계정으로 로그인")
        print("  2. 작업 재개")
        print("  3. 다시 인증 알림 발생 시 본 스크립트 재실행")

    except KeyboardInterrupt:
        print("\n\n[CANCEL] 사용자가 중단했습니다")

    except Exception as e:
        print(f"\n[ERROR] 오류 발생: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()