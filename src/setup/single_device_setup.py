"""
단일 디바이스 완전 자동 설정 시스템
공장초기화 후 USB 디버깅이 활성화된 디바이스를 완전 자동으로 설정

사용법:
    python single_device_setup.py --device DEVICE_ID
    python single_device_setup.py --config config/single_device_config.json
"""

from __future__ import annotations
import time
import json
import subprocess
from pathlib import Path
from typing import Dict, Optional, List
from dataclasses import dataclass
import argparse

from adapters.app_logger import AppLogger
from phoneboard_manager import PhoneBoardManager
from wifi_auto_connector import WiFiAutoConnector
from nekobox_downloader import download_nekobox_apk, install_nekobox_to_device
from nekobox_profile_manager import NekoBoxProfileManager, ProxyProfile
from nekobox_vpn_controller import NekoBoxVPNController, VPNStatus
from youtube_apk_auto_installer import YouTubeAPKAutoInstaller


@dataclass
class SetupResult:
    """설정 결과 데이터 클래스"""
    success: bool
    device_id: str
    total_time: float
    steps_completed: List[str]
    steps_failed: List[str]
    error_message: Optional[str] = None


class SingleDeviceSetup:
    """단일 디바이스 완전 자동 설정 시스템"""

    def __init__(self, device_id: str, config: Dict):
        self.device_id = device_id
        self.config = config
        self.logger = AppLogger()

        # 스크린샷 디렉토리 생성
        screenshot_dir = Path(config.get("logging", {}).get("screenshot_dir", "./screenshots/single_device_setup"))
        screenshot_dir.mkdir(parents=True, exist_ok=True)
        self.screenshot_dir = screenshot_dir

        # 기존 컴포넌트 초기화
        self.phoneboard = PhoneBoardManager(self.logger)
        self.wifi_connector = WiFiAutoConnector(self.logger)
        self.nekobox_profile_manager = NekoBoxProfileManager(self.logger)
        self.nekobox_vpn_controller = NekoBoxVPNController(self.logger)
        self.youtube_installer = YouTubeAPKAutoInstaller(self.logger)

        # 설정값 추출
        self.timeouts = config.get("timeouts", {})
        self.retry_config = config.get("retry", {})
        self.proxy_config = config.get("proxy_profile", {})
        self.wifi_config = config.get("wifi_settings", {})
        self.nekobox_config = config.get("nekobox_settings", {})
        self.youtube_config = config.get("youtube_settings", {})

        # 진행 상황 추적
        self.steps_completed = []
        self.steps_failed = []

    def run_complete_setup(self) -> SetupResult:
        """전체 자동 설정 실행"""
        try:
            self.logger.info("=" * 80)
            self.logger.info(f"[START] 단일 디바이스 완전 자동 설정 시작")
            self.logger.info(f"[DEVICE] {self.device_id}")
            self.logger.info("=" * 80)

            start_time = time.time()

            # Step 0: 사전 검증
            self._execute_step("사전 검증", self.verify_device_ready)

            # Step 1: 디바이스 초기화
            self._execute_step("디바이스 초기화", self.initialize_device)

            # Step 2: WiFi 연결
            self._execute_step("WiFi 연결", self.setup_wifi)

            # Step 3: NekoBox 설치
            self._execute_step("NekoBox 설치", self.install_nekobox)

            # Step 4: NekoBox 프로필 구성
            self._execute_step("NekoBox 프로필 구성", self.configure_nekobox_profile)

            # Step 5: NekoBox VPN 활성화
            self._execute_step("NekoBox VPN 활성화", self.activate_nekobox_vpn)

            # Step 6: YouTube 설치
            self._execute_step("YouTube 설치", self.install_youtube)

            # Step 7: YouTube 초기 설정
            self._execute_step("YouTube 초기 설정", self.configure_youtube)

            # Step 8: 최종 검증
            self._execute_step("최종 검증", self.verify_complete_setup)

            total_time = time.time() - start_time

            self.logger.info("=" * 80)
            self.logger.info(f"[SUCCESS] 전체 설정 완료!")
            self.logger.info(f"[TIME] 총 소요 시간: {total_time:.2f}초")
            self.logger.info(f"[STEPS] 완료: {len(self.steps_completed)}, 실패: {len(self.steps_failed)}")
            self.logger.info("=" * 80)

            return SetupResult(
                success=True,
                device_id=self.device_id,
                total_time=total_time,
                steps_completed=self.steps_completed,
                steps_failed=self.steps_failed
            )

        except Exception as e:
            total_time = time.time() - start_time
            error_msg = str(e)

            self.logger.error("=" * 80)
            self.logger.error(f"[FAIL] 설정 실패: {error_msg}")
            self.logger.error(f"[TIME] 소요 시간: {total_time:.2f}초")
            self.logger.error(f"[STEPS] 완료: {len(self.steps_completed)}, 실패: {len(self.steps_failed)}")
            self.logger.error("=" * 80)

            return SetupResult(
                success=False,
                device_id=self.device_id,
                total_time=total_time,
                steps_completed=self.steps_completed,
                steps_failed=self.steps_failed,
                error_message=error_msg
            )

    def _execute_step(self, step_name: str, step_function):
        """단계별 실행 및 에러 핸들링"""
        try:
            self.logger.info(f"\n[STEP] {step_name} 시작...")
            step_function()
            self.steps_completed.append(step_name)
            self.logger.info(f"[OK] {step_name} 완료")

            # 스크린샷 저장 (옵션)
            if self.config.get("logging", {}).get("save_screenshots", False):
                self._take_screenshot(step_name)

        except Exception as e:
            self.steps_failed.append(step_name)
            self.logger.error(f"[ERROR] {step_name} 실패: {e}")

            # 재시도 로직
            max_attempts = self.retry_config.get("max_attempts", 3)
            backoff = self.retry_config.get("backoff_seconds", 5)

            for attempt in range(1, max_attempts):
                self.logger.warning(f"[RETRY] {step_name} 재시도 {attempt}/{max_attempts-1}...")
                time.sleep(backoff * attempt)

                try:
                    step_function()
                    self.steps_completed.append(f"{step_name} (재시도 {attempt})")
                    self.logger.info(f"[OK] {step_name} 재시도 성공")
                    return
                except Exception as retry_error:
                    self.logger.error(f"[ERROR] 재시도 {attempt} 실패: {retry_error}")

            # 최종 실패
            raise Exception(f"{step_name} 실패 (최대 재시도 횟수 초과)")

    def _take_screenshot(self, step_name: str):
        """스크린샷 촬영"""
        try:
            timestamp = time.strftime("%Y%m%d_%H%M%S")
            safe_step_name = step_name.replace(" ", "_").replace("/", "_")
            screenshot_path = self.screenshot_dir / f"{self.device_id[:8]}_{safe_step_name}_{timestamp}.png"

            # ADB로 스크린샷 촬영
            self._adb_command(f"shell screencap -p /sdcard/screenshot.png")
            self._adb_command(f"pull /sdcard/screenshot.png {screenshot_path}")
            self._adb_command(f"shell rm /sdcard/screenshot.png")

            self.logger.debug(f"[SCREENSHOT] {screenshot_path}")

        except Exception as e:
            self.logger.debug(f"[WARNING] 스크린샷 실패: {e}")

    # ========== 단계별 실행 메서드 ==========

    def verify_device_ready(self):
        """사전 검증: 디바이스 준비 상태 확인"""
        self.logger.info(f"[CHECK] 디바이스 {self.device_id} 준비 상태 확인 중...")

        # ADB 연결 확인
        result = self._adb_command("get-state")
        if result.returncode != 0 or "device" not in result.stdout:
            raise Exception("ADB 연결 실패 또는 디바이스가 준비되지 않음")

        self.logger.info("[OK] ADB 연결 확인")

        # USB 디버깅 활성화 확인 (간접 확인)
        result = self._adb_command("shell getprop ro.debuggable")
        self.logger.debug(f"[DEBUG] ro.debuggable: {result.stdout.strip()}")

        # 디바이스 정보 확인
        model = self._adb_command("shell getprop ro.product.model").stdout.strip()
        android_version = self._adb_command("shell getprop ro.build.version.release").stdout.strip()

        self.logger.info(f"[INFO] 모델: {model}")
        self.logger.info(f"[INFO] Android 버전: {android_version}")

        # 초기 설정 완료 확인
        result = self._adb_command("shell settings get global device_provisioned")
        if result.returncode != 0 or result.stdout.strip() != "1":
            self.logger.warning("[WARNING] 초기 설정이 완료되지 않았을 수 있습니다")

        self.logger.info("[OK] 디바이스 준비 상태 확인 완료")

    def initialize_device(self):
        """디바이스 기본 초기화"""
        self.logger.info(f"[INIT] 디바이스 {self.device_id} 초기화 중...")

        # 화면 켜기
        self._adb_command("shell input keyevent KEYCODE_WAKEUP")
        time.sleep(1)

        # 잠금 해제 (스와이프 업)
        self._adb_command("shell input swipe 540 1800 540 500")
        time.sleep(1)

        # Home 화면으로 이동
        self._adb_command("shell input keyevent KEYCODE_HOME")
        time.sleep(1)

        # 불필요한 앱 강제 종료
        self._adb_command("shell am force-stop com.android.vending")  # Google Play
        self._adb_command("shell am force-stop com.google.android.gms")  # Google Play Services

        self.logger.info("[OK] 디바이스 초기화 완료")

    def setup_wifi(self):
        """WiFi 자동 연결"""
        self.logger.info(f"[WIFI] WiFi 연결 중...")

        success = self.wifi_connector.setup_device_network(self.device_id)

        if not success:
            raise Exception("WiFi 연결 실패")

        self.logger.info("[OK] WiFi 연결 완료")

    def install_nekobox(self):
        """NekoBox APK 설치"""
        self.logger.info(f"[NEKOBOX] NekoBox 설치 중...")

        # NekoBox가 이미 설치되어 있는지 확인
        result = self._adb_command(f"shell pm list packages {self.nekobox_config['package_name']}")
        if self.nekobox_config['package_name'] in result.stdout:
            self.logger.info("[SKIP] NekoBox가 이미 설치되어 있습니다")
            return

        # APK 다운로드
        apk_path = download_nekobox_apk()
        if not apk_path:
            raise Exception("NekoBox APK 다운로드 실패")

        # APK 설치
        success = install_nekobox_to_device(self.device_id, apk_path)
        if not success:
            raise Exception("NekoBox APK 설치 실패")

        time.sleep(3)  # 설치 후 대기

        self.logger.info("[OK] NekoBox 설치 완료")

    def configure_nekobox_profile(self):
        """NekoBox 프로필 구성"""
        self.logger.info(f"[NEKOBOX] NekoBox 프로필 구성 중...")

        # ProxyProfile 객체 생성
        profile = ProxyProfile(
            name=self.proxy_config['name'],
            proxy_type=self.proxy_config['proxy_type'],
            server=self.proxy_config['server'],
            port=self.proxy_config['port'],
            username=self.proxy_config.get('username'),
            password=self.proxy_config.get('password')
        )

        # 프로필 구성
        success = self.nekobox_profile_manager.configure_proxy_profile(
            self.device_id,
            profile,
            method="ui_automator"
        )

        if not success:
            raise Exception("NekoBox 프로필 구성 실패")

        time.sleep(2)

        self.logger.info("[OK] NekoBox 프로필 구성 완료")

    def activate_nekobox_vpn(self):
        """NekoBox VPN 활성화"""
        self.logger.info(f"[VPN] NekoBox VPN 활성화 중...")

        timeout = self.timeouts.get('nekobox_vpn_connect', 30)

        success = self.nekobox_vpn_controller.activate_vpn(
            self.device_id,
            profile_index=0,
            timeout=timeout
        )

        if not success:
            raise Exception("NekoBox VPN 활성화 실패")

        # VPN 연결 상태 재확인
        status = self.nekobox_vpn_controller.get_vpn_status(self.device_id)
        if status != VPNStatus.CONNECTED:
            raise Exception(f"VPN 연결 상태 이상: {status.value}")

        self.logger.info("[OK] NekoBox VPN 활성화 완료")

    def install_youtube(self):
        """YouTube APK 설치"""
        self.logger.info(f"[YOUTUBE] YouTube 설치 중...")

        # YouTube가 이미 설치되어 있는지 확인
        result = self._adb_command(f"shell pm list packages {self.youtube_config['package_name']}")
        if self.youtube_config['package_name'] in result.stdout:
            self.logger.info("[SKIP] YouTube가 이미 설치되어 있습니다")
            return

        # YouTube 자동 설치
        success = self.youtube_installer.ensure_youtube_ready([self.device_id])

        if not success:
            raise Exception("YouTube 설치 실패")

        time.sleep(3)  # 설치 후 대기

        self.logger.info("[OK] YouTube 설치 완료")

    def configure_youtube(self):
        """YouTube 초기 설정"""
        self.logger.info(f"[YOUTUBE] YouTube 초기 설정 중...")

        # YouTube 실행
        self._adb_command(f"shell am start -n {self.youtube_config['package_name']}/.HomeActivity")
        time.sleep(5)  # 앱 로딩 대기

        # 권한 허용 다이얼로그 처리 (있을 경우)
        if self.youtube_config.get('allow_permissions', True):
            self._handle_permission_dialogs()

        # 로그인 스킵 (있을 경우)
        if self.youtube_config.get('skip_login', True):
            self._skip_youtube_login()

        self.logger.info("[OK] YouTube 초기 설정 완료")

    def _handle_permission_dialogs(self):
        """권한 허용 다이얼로그 자동 처리"""
        try:
            # "허용" 버튼 찾기 및 클릭 (최대 3회 시도)
            for _ in range(3):
                result = self._adb_command("shell uiautomator dump /sdcard/window_dump.xml")
                if result.returncode == 0:
                    # 임시로 ALLOW 버튼 클릭 시도
                    self._adb_command("shell input tap 850 1400")  # 일반적인 허용 버튼 위치
                    time.sleep(1)
                else:
                    break

        except Exception as e:
            self.logger.debug(f"[DEBUG] 권한 다이얼로그 처리 실패 (무시 가능): {e}")

    def _skip_youtube_login(self):
        """YouTube 로그인 스킵"""
        try:
            # "건너뛰기" 또는 "나중에" 버튼 찾기
            time.sleep(2)
            self._adb_command("shell input keyevent KEYCODE_BACK")  # 뒤로가기로 스킵
            time.sleep(1)

        except Exception as e:
            self.logger.debug(f"[DEBUG] 로그인 스킵 실패 (무시 가능): {e}")

    def verify_complete_setup(self):
        """최종 검증"""
        self.logger.info(f"[VERIFY] 최종 검증 중...")

        # 1. NekoBox 설치 확인
        result = self._adb_command(f"shell pm list packages {self.nekobox_config['package_name']}")
        if self.nekobox_config['package_name'] not in result.stdout:
            raise Exception("NekoBox가 설치되지 않음")
        self.logger.info("[OK] NekoBox 설치 확인")

        # 2. YouTube 설치 확인
        result = self._adb_command(f"shell pm list packages {self.youtube_config['package_name']}")
        if self.youtube_config['package_name'] not in result.stdout:
            raise Exception("YouTube가 설치되지 않음")
        self.logger.info("[OK] YouTube 설치 확인")

        # 3. VPN 연결 상태 확인
        status = self.nekobox_vpn_controller.get_vpn_status(self.device_id)
        if status != VPNStatus.CONNECTED:
            raise Exception(f"VPN 연결 상태 이상: {status.value}")
        self.logger.info("[OK] VPN 연결 확인")

        # 4. 프록시를 통한 인터넷 접근 확인 (간접)
        result = self._adb_command("shell ping -c 3 -W 5 8.8.8.8")
        if result.returncode != 0:
            self.logger.warning("[WARNING] 인터넷 연결 확인 실패 (VPN 사용 중일 수 있음)")
        else:
            self.logger.info("[OK] 인터넷 연결 확인")

        self.logger.info("[OK] 최종 검증 완료")

    # ========== 유틸리티 메서드 ==========

    def _adb_command(self, command: str) -> subprocess.CompletedProcess:
        """ADB 명령어 실행"""
        try:
            adb_path = self._get_adb_path()

            # command가 리스트인 경우 그대로 사용
            if isinstance(command, list):
                full_command = [adb_path, '-s', self.device_id] + command
            else:
                # 문자열인 경우 공백으로 분리
                full_command = [adb_path, '-s', self.device_id] + command.split()

            result = subprocess.run(
                full_command,
                capture_output=True,
                text=True,
                timeout=30
            )

            return result

        except Exception as e:
            self.logger.debug(f"[DEBUG] ADB 명령어 실행 실패: {e}")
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
    parser = argparse.ArgumentParser(description="단일 디바이스 완전 자동 설정")
    parser.add_argument("--device", type=str, help="디바이스 ID")
    parser.add_argument("--config", type=str, default="config/single_device_config.json", help="설정 파일 경로")

    args = parser.parse_args()

    # 설정 파일 로드
    config_path = Path(args.config)
    if not config_path.exists():
        print(f"[ERROR] 설정 파일을 찾을 수 없습니다: {config_path}")
        return

    with open(config_path, 'r', encoding='utf-8') as f:
        config = json.load(f)

    # 디바이스 ID 결정
    device_id = args.device or config.get("test_device_id")

    if not device_id:
        print("[ERROR] 디바이스 ID를 지정해주세요 (--device 또는 설정 파일)")
        return

    print(f"\n{'='*80}")
    print(f"단일 디바이스 완전 자동 설정 시스템")
    print(f"{'='*80}")
    print(f"디바이스: {device_id}")
    print(f"설정 파일: {config_path}")
    print(f"{'='*80}\n")

    # 설정 실행
    setup = SingleDeviceSetup(device_id, config)
    result = setup.run_complete_setup()

    # 결과 출력
    print(f"\n{'='*80}")
    if result.success:
        print(f"✅ 설정 성공!")
    else:
        print(f"❌ 설정 실패!")
        print(f"오류: {result.error_message}")

    print(f"\n디바이스: {result.device_id}")
    print(f"총 소요 시간: {result.total_time:.2f}초")
    print(f"완료된 단계: {len(result.steps_completed)}")
    print(f"실패한 단계: {len(result.steps_failed)}")

    if result.steps_completed:
        print(f"\n완료 단계:")
        for step in result.steps_completed:
            print(f"  ✅ {step}")

    if result.steps_failed:
        print(f"\n실패 단계:")
        for step in result.steps_failed:
            print(f"  ❌ {step}")

    print(f"{'='*80}\n")


if __name__ == "__main__":
    main()
