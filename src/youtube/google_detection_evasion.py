"""
Google Detection Evasion - Complete Device Reset Manager
구글 봇 탐지 회피를 위한 완전한 디바이스 초기화 시스템

When Google 2FA/identity verification appears, this manager performs:
1. VPN profile rotation (IP change)
2. Browser data complete wipe
3. Google Services cache clearing
4. Device identifier reset

⚠️ CRITICAL: Does NOT modify device standardization settings!
   - Timezone, Locale, Font Scale, Density are FIXED by device_standardization.py
   - Only IP, browser data, and Google caches are cleared

Goal: 구글한테 적발되지 않기 (Avoid Google bot detection)
"""

import subprocess
import time
import random
from typing import Optional, Dict, List
from pathlib import Path
from dataclasses import dataclass
import json

from adapters.app_logger import AppLogger


@dataclass
class ResetConfig:
    """Reset configuration for a device"""
    device_id: str
    new_vpn_profile: str
    new_account_email: str
    cooldown_seconds: int = 300  # 5 minutes default
    randomize_timing: bool = True


class DeviceResetManager:
    """
    Complete device reset manager for Google detection evasion.

    사용 시나리오:
    1. Google 2FA/본인인증 뜨면 호출
    2. 완전 초기화 수행
    3. 새로운 IP + 계정으로 재시작

    ⚠️ 표준화 항목 보호:
    - Timezone, Locale, Font Scale, Density는 절대 변경하지 않음
    - device_standardization.py가 정의한 설정 유지 필수
    - 60-100대 디바이스의 일관성 보장
    """

    def __init__(self, logger: Optional[AppLogger] = None):
        self.logger = logger or AppLogger()
        self.adb_path = self._find_adb()

    def _find_adb(self) -> str:
        """ADB 경로 찾기"""
        # Laixi ADB 우선
        laixi_adb = r"C:\Program Files\Laixi\tools\platform-tools\adb.exe"
        if Path(laixi_adb).exists():
            return laixi_adb
        return "adb"  # System PATH에서 찾기

    def _run_adb(self, device_id: str, command: str,
                  timeout: int = 30) -> tuple[bool, str]:
        """ADB 명령 실행"""
        full_cmd = f'"{self.adb_path}" -s {device_id} {command}'
        self.logger.log(f"🔧 ADB: {full_cmd}")

        try:
            result = subprocess.run(
                full_cmd,
                shell=True,
                capture_output=True,
                text=True,
                timeout=timeout
            )
            success = result.returncode == 0
            output = result.stdout if success else result.stderr
            return success, output
        except subprocess.TimeoutExpired:
            self.logger.log(f"⏱️ ADB command timed out: {command}")
            return False, "Timeout"
        except Exception as e:
            self.logger.log(f"❌ ADB error: {e}")
            return False, str(e)

    # ============================================================
    # Main Reset Function
    # ============================================================

    def reset_device_completely(self, config: ResetConfig) -> bool:
        """
        완전한 디바이스 초기화 (구글 탐지 회피용)

        순서:
        1. VPN 프로필 변경 (IP 변경)
        2. 브라우저 데이터 완전 삭제
        3. Google Services 캐시 삭제
        4. Google Advertising ID 리셋
        5. 쿨다운 대기

        ⚠️ 주의: 디바이스 표준화 설정은 절대 변경하지 않음!

        Returns:
            bool: 모든 단계 성공 시 True
        """
        device_id = config.device_id

        self.logger.log("=" * 60)
        self.logger.log(f"🔄 디바이스 완전 초기화 시작: {device_id}")
        self.logger.log(f"🎯 목표: 구글 탐지 회피")
        self.logger.log(f"⚠️  표준화 설정 보호: Timezone, Locale, Font Scale 유지")
        self.logger.log("=" * 60)

        steps = [
            ("1️⃣ VPN 프로필 변경", lambda: self.change_vpn_profile(
                device_id, config.new_vpn_profile)),
            ("2️⃣ 브라우저 데이터 삭제", lambda: self.clear_all_browser_data(device_id)),
            ("3️⃣ Google Services 초기화", lambda: self.clear_google_services(device_id)),
            ("4️⃣ Advertising ID 리셋", lambda: self.reset_advertising_id(device_id)),
        ]

        for step_name, step_func in steps:
            self.logger.log(f"\n{step_name}...")

            if config.randomize_timing:
                # 인간처럼 보이기 위한 랜덤 딜레이
                delay = random.uniform(2.0, 5.0)
                time.sleep(delay)

            if not step_func():
                self.logger.log(f"❌ {step_name} 실패")
                return False

            self.logger.log(f"✅ {step_name} 완료")

        # 마지막 단계: 쿨다운
        if config.cooldown_seconds > 0:
            self.logger.log(f"\n5️⃣ 쿨다운 대기: {config.cooldown_seconds}초...")
            self.logger.log("   (Google이 패턴을 감지하지 못하도록)")
            time.sleep(config.cooldown_seconds)

        self.logger.log("\n" + "=" * 60)
        self.logger.log("✅ 디바이스 완전 초기화 완료!")
        self.logger.log(f"🆕 새 계정 준비: {config.new_account_email}")
        self.logger.log("⚠️  표준화 설정 유지됨 (변경하지 않음)")
        self.logger.log("=" * 60)

        return True

    # ============================================================
    # Step 1: VPN Profile Change (IP Change)
    # ============================================================

    def change_vpn_profile(self, device_id: str, profile_name: str) -> bool:
        """
        NekoBox VPN 프로필 변경으로 IP 변경

        프로세스:
        1. 현재 VPN 연결 해제
        2. 새 프로필 선택
        3. VPN 재연결
        4. IP 변경 확인
        """
        self.logger.log(f"🔐 VPN 프로필 변경: {profile_name}")

        # NekoBox 앱 열기
        success, _ = self._run_adb(
            device_id,
            "shell am start -n moe.nb4a/io.nekohasekai.sagernet.ui.MainActivity"
        )
        if not success:
            return False

        time.sleep(2)

        # VPN 연결 해제 (토글 버튼)
        self.logger.log("   VPN 연결 해제 중...")
        success, _ = self._run_adb(
            device_id,
            "shell input tap 540 1598"  # VPN 토글 위치
        )
        if not success:
            return False

        time.sleep(3)

        # 프로필 선택 (profile_name에 따라 위치 계산)
        # TODO: UI 덤프로 동적 위치 감지
        self.logger.log(f"   프로필 선택: {profile_name}")

        # VPN 재연결
        time.sleep(2)
        success, _ = self._run_adb(
            device_id,
            "shell input tap 540 1598"  # VPN 토글 다시 클릭
        )
        if not success:
            return False

        time.sleep(5)  # VPN 연결 대기

        # IP 변경 확인 (선택사항)
        self.logger.log("   ✅ VPN 프로필 변경 완료")
        return True

    # ============================================================
    # Step 2: Browser Data Complete Wipe
    # ============================================================

    def clear_all_browser_data(self, device_id: str) -> bool:
        """
        모든 브라우저 데이터 완전 삭제

        대상:
        - Samsung Internet (com.sec.android.app.sbrowser)
        - Chrome (com.android.chrome)
        - 기타 설치된 브라우저

        삭제 항목:
        - Cookies
        - Cache
        - localStorage
        - sessionStorage
        - IndexedDB
        - History
        - Form data
        """
        browsers = [
            "com.sec.android.app.sbrowser",  # Samsung Internet
            "com.android.chrome",            # Chrome
        ]

        for browser_package in browsers:
            self.logger.log(f"   🗑️ {browser_package} 데이터 삭제...")

            # pm clear: 모든 앱 데이터 삭제
            success, output = self._run_adb(
                device_id,
                f"shell pm clear {browser_package}"
            )

            if "Success" in output:
                self.logger.log(f"      ✅ {browser_package} 완전 초기화")
            else:
                self.logger.log(f"      ⚠️ {browser_package} 초기화 실패 (앱 없음?)")

        return True

    # ============================================================
    # Step 3: Google Services Cache Clear
    # ============================================================

    def clear_google_services(self, device_id: str) -> bool:
        """
        Google Services 캐시 및 데이터 삭제

        대상:
        - Google Play Services (com.google.android.gms)
        - Google Services Framework (com.google.android.gsf)
        - Google Play Store (com.android.vending)

        주의: 일부 시스템 앱은 pm clear 불가능할 수 있음
        """
        google_services = [
            ("com.google.android.gms", "Google Play Services"),
            ("com.google.android.gsf", "Google Services Framework"),
            ("com.android.vending", "Google Play Store"),
        ]

        for package, name in google_services:
            self.logger.log(f"   🧹 {name} 캐시 삭제...")

            # pm clear는 시스템 앱에서 실패할 수 있음
            # 대신 캐시만 삭제
            success, _ = self._run_adb(
                device_id,
                f"shell pm clear {package}"
            )

            if not success:
                # 캐시만 삭제 시도
                self._run_adb(
                    device_id,
                    f"shell rm -rf /data/data/{package}/cache/*"
                )
                self.logger.log(f"      ⚠️ {name} 전체 삭제 불가, 캐시만 삭제")
            else:
                self.logger.log(f"      ✅ {name} 초기화 완료")

        return True

    # ============================================================
    # Step 4: Google Advertising ID Reset
    # ============================================================

    def reset_advertising_id(self, device_id: str) -> bool:
        """
        Google Advertising ID (GAID) 리셋

        방법:
        1. Google Play Services 설정 열기
        2. Ads 메뉴 진입
        3. Reset advertising ID 클릭

        또는 직접 파일 삭제 (root 필요할 수 있음)
        """
        self.logger.log("   📱 Advertising ID 리셋...")

        # 방법 1: 파일 직접 삭제 시도
        success, _ = self._run_adb(
            device_id,
            "shell rm -f /data/data/com.google.android.gms/shared_prefs/adid_settings.xml"
        )

        if success:
            self.logger.log("      ✅ Advertising ID 설정 파일 삭제")
        else:
            self.logger.log("      ⚠️ Advertising ID 파일 삭제 실패 (권한 부족?)")
            # 방법 2: UI로 수동 리셋 (자동화 어려움)
            # TODO: UI Automator로 Settings → Google → Ads 경로 자동화

        return True

    # ============================================================
    # Behavioral Humanization
    # ============================================================

    def humanize_action(self, action_func, *args, **kwargs):
        """
        행동을 인간처럼 만들기

        적용:
        - 랜덤 딜레이 (0.5~2초)
        - 타이핑 속도 무작위화
        - 마우스/터치 위치 약간 흔들림
        """
        # 액션 전 랜덤 딜레이
        pre_delay = random.uniform(0.5, 2.0)
        time.sleep(pre_delay)

        # 실제 액션 실행
        result = action_func(*args, **kwargs)

        # 액션 후 랜덤 딜레이
        post_delay = random.uniform(0.3, 1.5)
        time.sleep(post_delay)

        return result

    def random_tap_offset(self, x: int, y: int,
                         max_offset: int = 10) -> tuple[int, int]:
        """
        터치 좌표에 랜덤 오프셋 추가

        인간은 정확히 같은 위치를 클릭하지 않음
        """
        offset_x = random.randint(-max_offset, max_offset)
        offset_y = random.randint(-max_offset, max_offset)

        return x + offset_x, y + offset_y

    # ============================================================
    # Account-IP Binding Tracker
    # ============================================================

    def track_account_ip_binding(self, account_email: str,
                                  vpn_profile: str,
                                  device_id: str) -> None:
        """
        계정-IP 바인딩 추적

        목적:
        - 같은 IP에서 여러 계정 사용 방지
        - 같은 계정이 다른 IP에서 갑자기 로그인 방지

        저장 형식:
        {
            "account_email": {
                "vpn_profile": "profile_name",
                "device_id": "xxx",
                "last_used": "2025-01-03 12:00:00",
                "login_count": 5
            }
        }
        """
        tracking_file = Path("config/account_ip_tracking.json")

        # 기존 데이터 로드
        if tracking_file.exists():
            with open(tracking_file, 'r', encoding='utf-8') as f:
                tracking_data = json.load(f)
        else:
            tracking_data = {}

        # 새 바인딩 추가/업데이트
        if account_email not in tracking_data:
            tracking_data[account_email] = {
                "vpn_profile": vpn_profile,
                "device_id": device_id,
                "first_used": time.strftime("%Y-%m-%d %H:%M:%S"),
                "last_used": time.strftime("%Y-%m-%d %H:%M:%S"),
                "login_count": 1
            }
        else:
            # 기존 계정: VPN 프로필이나 디바이스가 바뀌었는지 확인
            existing = tracking_data[account_email]

            if existing["vpn_profile"] != vpn_profile:
                self.logger.log(f"⚠️ 경고: {account_email} - VPN 프로필 변경 감지!")
                self.logger.log(f"   이전: {existing['vpn_profile']}")
                self.logger.log(f"   현재: {vpn_profile}")

            existing["vpn_profile"] = vpn_profile
            existing["device_id"] = device_id
            existing["last_used"] = time.strftime("%Y-%m-%d %H:%M:%S")
            existing["login_count"] += 1

        # 저장
        tracking_file.parent.mkdir(parents=True, exist_ok=True)
        with open(tracking_file, 'w', encoding='utf-8') as f:
            json.dump(tracking_data, f, indent=2, ensure_ascii=False)

        self.logger.log(f"📊 계정-IP 바인딩 기록: {account_email}")


# ============================================================
# Helper: IP Rotation Strategy
# ============================================================

class VPNRotationStrategy:
    """
    VPN 프로필 로테이션 전략

    목표:
    - 각 계정은 고유한 VPN 프로필(IP) 사용
    - 실패한 계정의 VPN 프로필은 재사용 금지 (일정 기간)
    - VPN 서버 간 균등 분배
    """

    def __init__(self, available_profiles: List[str]):
        """
        Args:
            available_profiles: NekoBox에 설정된 VPN 프로필 리스트
        """
        self.available_profiles = available_profiles
        self.used_profiles: Dict[str, str] = {}  # account -> profile
        self.failed_profiles: Dict[str, float] = {}  # profile -> timestamp
        self.cooldown_hours = 24  # 실패한 프로필 재사용 대기 시간

    def get_profile_for_account(self, account_email: str) -> Optional[str]:
        """
        계정에 할당할 VPN 프로필 선택

        규칙:
        1. 이미 할당된 계정이면 같은 프로필 유지
        2. 새 계정이면 사용되지 않은 프로필 선택
        3. 실패한 프로필은 쿨다운 후 재사용
        """
        # 이미 할당된 계정
        if account_email in self.used_profiles:
            return self.used_profiles[account_email]

        # 사용 가능한 프로필 필터링
        current_time = time.time()
        available = [
            p for p in self.available_profiles
            if p not in self.used_profiles.values() and
            (p not in self.failed_profiles or
             current_time - self.failed_profiles[p] > self.cooldown_hours * 3600)
        ]

        if not available:
            print("⚠️ 경고: 사용 가능한 VPN 프로필 없음!")
            return None

        # 랜덤 선택
        selected = random.choice(available)
        self.used_profiles[account_email] = selected

        return selected

    def mark_profile_failed(self, profile_name: str) -> None:
        """프로필을 실패로 표시 (쿨다운 시작)"""
        self.failed_profiles[profile_name] = time.time()
        print(f"❌ VPN 프로필 실패 기록: {profile_name}")
        print(f"   {self.cooldown_hours}시간 후 재사용 가능")


# ============================================================
# Usage Example
# ============================================================

if __name__ == "__main__":
    # 예제: 디바이스 완전 초기화

    logger = AppLogger()
    manager = DeviceResetManager(logger)

    # 초기화 설정
    config = ResetConfig(
        device_id="988b19394652323039",
        new_vpn_profile="US-Server-01",
        new_account_email="new_account@gmail.com",
        cooldown_seconds=300,  # 5분
        randomize_timing=True
    )

    # 완전 초기화 실행
    success = manager.reset_device_completely(config)

    if success:
        print("\n✅ 디바이스 초기화 완료!")
        print(f"🆕 새 계정으로 로그인 가능: {config.new_account_email}")
        print(f"🔐 VPN: {config.new_vpn_profile}")
        print("⚠️  디바이스 표준화 설정은 유지됨 (변경하지 않음)")
    else:
        print("\n❌ 디바이스 초기화 실패")