"""
NekoBox 프로필 자동 구성 관리 시스템 v2
UI 버전 감지 및 Strategy 패턴 기반 자동화
"""

import subprocess
import time
from pathlib import Path
from typing import List, Dict, Optional

from adapters.app_logger import AppLogger
from nekobox.ui_version_detector import UIVersion, UIVersionDetector, get_ui_version_cache
from nekobox.ui_strategies import ProxyProfile, UIAutomationStrategy, create_strategy


class NekoBoxProfileManagerV2:
    """NekoBox 프로필 자동 구성 및 관리 (다중 UI 버전 지원)"""

    def __init__(self, logger: AppLogger):
        self.logger = logger
        self.package_name = "moe.nb4a"
        self.main_activity = "io.nekohasekai.sagernet.ui.MainActivity"
        self.version_detector = UIVersionDetector()
        self.version_cache = get_ui_version_cache()

    def configure_proxy_profile(
        self,
        device_id: str,
        profile: ProxyProfile,
        method: str = "ui_automator"
    ) -> bool:
        """프록시 프로필 자동 구성"""
        try:
            self.logger.info(f"[CONFIG] {device_id} NekoBox 프로필 구성 시작: {profile.name}")

            if method == "ui_automator":
                return self._configure_via_ui_automator(device_id, profile)
            else:
                self.logger.error(f"[ERROR] 지원하지 않는 구성 방법: {method}")
                return False

        except Exception as e:
            self.logger.error(f"[ERROR] {device_id} 프로필 구성 실패: {e}")
            return False

    def _configure_via_ui_automator(self, device_id: str, profile: ProxyProfile) -> bool:
        """UI Automator를 통한 프로필 구성 (버전 자동 감지)"""
        try:
            self.logger.info(f"[UI] {device_id} UI Automator 방식 프로필 구성")

            # 1단계: NekoBox 실행
            if not self._launch_nekobox(device_id):
                self.logger.error(f"[ERROR] {device_id} NekoBox 실행 실패")
                return False

            time.sleep(3)  # UI 로딩 대기

            # 2단계: UI 버전 감지
            ui_version = self._detect_ui_version(device_id)
            self.logger.info(f"[VERSION] {device_id} UI 버전: {ui_version.value}")

            # 3단계: 버전에 맞는 전략 생성
            strategy = create_strategy(ui_version, device_id, self.logger)

            # 4단계: 전략 기반 프로필 구성
            return self._execute_strategy(strategy, profile)

        except Exception as e:
            self.logger.error(f"[ERROR] {device_id} UI 자동화 실패: {e}")
            return False

    def _launch_nekobox(self, device_id: str) -> bool:
        """NekoBox 앱 실행"""
        try:
            cmd = [
                "adb", "-s", device_id, "shell", "am", "start", "-n",
                f"{self.package_name}/{self.main_activity}"
            ]

            result = subprocess.run(cmd, capture_output=True, text=True, timeout=10)

            if result.returncode == 0:
                self.logger.debug(f"[OK] {device_id} NekoBox 실행")
                return True
            else:
                self.logger.error(f"[ERROR] {device_id} NekoBox 실행 실패: {result.stderr}")
                return False

        except Exception as e:
            self.logger.error(f"[ERROR] {device_id} NekoBox 실행 예외: {e}")
            return False

    def _detect_ui_version(self, device_id: str) -> UIVersion:
        """UI 버전 감지 (캐시 활용)"""
        # 캐시 확인
        if self.version_cache.has(device_id):
            cached_version = self.version_cache.get(device_id)
            self.logger.debug(f"[CACHE] {device_id} 캐시된 버전 사용: {cached_version.value}")
            return cached_version

        # 새로 감지
        try:
            self.logger.debug(f"[DETECT] {device_id} UI 버전 감지 중...")

            # UI 덤프 생성
            result = subprocess.run(
                ["adb", "-s", device_id, "shell", "uiautomator", "dump", "/sdcard/window_dump.xml"],
                capture_output=True,
                text=True,
                timeout=15
            )

            if result.returncode != 0:
                self.logger.warning(f"[WARNING] {device_id} UI 덤프 실패, 기본 버전 사용")
                return UIVersion.VERSION_1

            # XML 내용 가져오기
            result = subprocess.run(
                ["adb", "-s", device_id, "shell", "cat", "/sdcard/window_dump.xml"],
                capture_output=True,
                text=True,
                timeout=10
            )

            if result.returncode == 0 and result.stdout:
                version = self.version_detector.detect_from_xml_string(result.stdout)

                # 캐시에 저장
                self.version_cache.set(device_id, version)

                version_info = self.version_detector.get_version_info(version)
                self.logger.info(f"[DETECTED] {device_id} {version_info['name']}")

                return version

        except Exception as e:
            self.logger.warning(f"[WARNING] {device_id} 버전 감지 실패: {e}")

        # 실패 시 기본 버전
        return UIVersion.VERSION_1

    def _execute_strategy(self, strategy: UIAutomationStrategy, profile: ProxyProfile) -> bool:
        """전략 기반 프로필 구성 실행"""
        try:
            # 2단계: 프로필 추가 메뉴 열기
            if not strategy.open_add_profile_menu():
                self.logger.error(f"[ERROR] 추가 메뉴 열기 실패")
                return False

            time.sleep(2)

            # 3단계: Manual Input 선택
            if not strategy.select_manual_input():
                self.logger.error(f"[ERROR] Manual Input 선택 실패")
                return False

            time.sleep(2)

            # 4단계: 프록시 타입 선택
            if not strategy.select_proxy_type(profile.proxy_type):
                self.logger.error(f"[ERROR] 프록시 타입 선택 실패")
                return False

            time.sleep(2)

            # 5단계: 서버 정보 입력
            if not strategy.input_server_details(profile):
                self.logger.error(f"[ERROR] 서버 정보 입력 실패")
                return False

            time.sleep(2)

            # 6단계: 저장
            if not strategy.save_profile():
                self.logger.error(f"[ERROR] 프로필 저장 실패")
                return False

            self.logger.info(f"[OK] 프로필 구성 완료: {profile.name}")
            return True

        except Exception as e:
            self.logger.error(f"[ERROR] 전략 실행 실패: {e}")
            return False

    def configure_all_devices(
        self,
        device_ids: List[str],
        profile: ProxyProfile
    ) -> Dict[str, bool]:
        """모든 디바이스에 프로필 일괄 구성"""
        try:
            self.logger.info(f"[BATCH] {len(device_ids)}대 디바이스 프로필 일괄 구성")
            self.logger.info("=" * 60)

            results = {}

            for i, device_id in enumerate(device_ids, 1):
                self.logger.info(f"[{i}/{len(device_ids)}] {device_id} 프로필 구성 중...")

                try:
                    success = self.configure_proxy_profile(device_id, profile)
                    results[device_id] = success

                    if success:
                        self.logger.info(f"[OK] [{i}/{len(device_ids)}] {device_id} 성공")
                    else:
                        self.logger.error(f"[FAIL] [{i}/{len(device_ids)}] {device_id} 실패")

                except Exception as e:
                    self.logger.error(f"[ERROR] [{i}/{len(device_ids)}] {device_id} 예외: {e}")
                    results[device_id] = False

                time.sleep(2)  # 디바이스 간 구성 간격

            # 결과 요약
            success_count = sum(results.values())
            self.logger.info(f"\n[STATS] 프로필 구성 완료: {success_count}/{len(device_ids)}대 성공")

            return results

        except Exception as e:
            self.logger.error(f"[ERROR] 일괄 구성 실패: {e}")
            return {}

    def verify_profile_exists(self, device_id: str, profile_name: str) -> bool:
        """프로필이 존재하는지 확인"""
        try:
            # NekoBox 실행
            self._launch_nekobox(device_id)
            time.sleep(3)

            # UI 덤프 및 검색
            result = subprocess.run(
                ["adb", "-s", device_id, "shell", "uiautomator", "dump", "/sdcard/window_dump.xml"],
                capture_output=True,
                text=True,
                timeout=15
            )

            if result.returncode != 0:
                return False

            # XML 내용에서 프로필 이름 검색
            result = subprocess.run(
                ["adb", "-s", device_id, "shell", "cat", "/sdcard/window_dump.xml"],
                capture_output=True,
                text=True,
                timeout=10
            )

            if result.returncode == 0 and profile_name in result.stdout:
                self.logger.debug(f"[OK] {device_id} 프로필 '{profile_name}' 존재 확인")
                return True

            self.logger.debug(f"[NOT FOUND] {device_id} 프로필 '{profile_name}' 없음")
            return False

        except Exception as e:
            self.logger.error(f"[ERROR] {device_id} 프로필 확인 예외: {e}")
            return False

    def clear_version_cache(self, device_id: Optional[str] = None):
        """버전 캐시 초기화"""
        if device_id:
            self.version_cache.clear(device_id)
            self.logger.debug(f"[CACHE] {device_id} 버전 캐시 초기화")
        else:
            self.version_cache.clear()
            self.logger.debug(f"[CACHE] 모든 버전 캐시 초기화")


def main():
    """메인 실행 함수"""
    from adapters.app_logger import AppLogger
    import subprocess

    logger = AppLogger()
    profile_manager = NekoBoxProfileManagerV2(logger)

    print("[CONFIG] NekoBox 프로필 자동 구성 시스템 v2")
    print("=" * 60)

    # 연결된 디바이스 확인
    result = subprocess.run(
        ["adb", "devices"],
        capture_output=True,
        text=True
    )

    lines = result.stdout.strip().split('\n')[1:]
    device_ids = []

    for line in lines:
        if '\tdevice' in line:
            device_id = line.split('\t')[0]
            device_ids.append(device_id)

    if not device_ids:
        print("[ERROR] 연결된 디바이스가 없습니다!")
        return

    print(f"[DEVICE] {len(device_ids)}대 디바이스 발견")

    # 프록시 프로필 정보 입력
    print("\n[INPUT] 프록시 프로필 정보를 입력하세요:")
    profile_name = input("프로필 이름 (기본: PhoneBoard_Proxy): ").strip() or "PhoneBoard_Proxy"
    proxy_type = input("프록시 타입 (socks/http, 기본: socks): ").strip().lower() or "socks"
    server = input("프록시 서버 IP: ").strip()
    port = input("프록시 포트 (기본: 1080): ").strip() or "1080"
    username = input("사용자명 (선택, 엔터로 건너뛰기): ").strip() or None
    password = input("비밀번호 (선택, 엔터로 건너뛰기): ").strip() or None

    if not server:
        print("[ERROR] 프록시 서버 IP는 필수입니다!")
        return

    # ProxyProfile 객체 생성
    profile = ProxyProfile(
        name=profile_name,
        proxy_type=proxy_type,
        server=server,
        port=int(port),
        username=username,
        password=password
    )

    print(f"\n[PROFILE] 프로필 정보:")
    print(f"  이름: {profile.name}")
    print(f"  타입: {profile.proxy_type}")
    print(f"  서버: {profile.server}:{profile.port}")
    if profile.username:
        print(f"  인증: {profile.username}:****")

    # 구성 방식 선택
    print("\n[SELECT] 구성 방식:")
    print("  [1] 모든 디바이스 일괄 구성")
    print("  [2] 특정 디바이스만 구성")

    choice = input("\n선택하세요 (1-2): ").strip()

    if choice == "1":
        # 모든 디바이스 일괄 구성
        results = profile_manager.configure_all_devices(device_ids, profile)

        success_count = sum(results.values())
        if success_count == len(device_ids):
            print("\n[OK] 모든 디바이스 프로필 구성 완료!")
        else:
            print(f"\n[WARNING] 일부 실패: {success_count}/{len(device_ids)}대 성공")

    elif choice == "2":
        # 특정 디바이스만
        print("\n[DEVICE] 디바이스 목록:")
        for i, device_id in enumerate(device_ids, 1):
            print(f"  [{i}] {device_id}")

        try:
            idx = int(input(f"\n디바이스 선택 (1-{len(device_ids)}): ").strip()) - 1
            if 0 <= idx < len(device_ids):
                selected_device = device_ids[idx]
                print(f"\n[CONFIG] {selected_device} 프로필 구성 중...")

                if profile_manager.configure_proxy_profile(selected_device, profile):
                    print("[OK] 프로필 구성 성공!")
                else:
                    print("[ERROR] 프로필 구성 실패")
            else:
                print("[ERROR] 잘못된 선택입니다")
        except ValueError:
            print("[ERROR] 숫자를 입력하세요")

    else:
        print("[ERROR] 잘못된 선택입니다")


if __name__ == "__main__":
    main()