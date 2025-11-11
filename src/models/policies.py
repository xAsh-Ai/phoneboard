from __future__ import annotations
import time
from ports import RetryPolicyPort, NetworkPolicyPort, ResultClassifierPort
from domain_models import ExecResult, ReasonCode


class ExponentialRetryPolicy(RetryPolicyPort):
    def __init__(self, base_seconds: int = 2, factor: int = 2, max_attempts: int = 5):
        self._base = base_seconds
        self._factor = factor
        self._max = max_attempts

    def should_retry(self, result: ExecResult) -> bool:
        return (not result.success) and (not result.fatal) and result.attempts < self._max

    def backoff_seconds(self, attempt: int) -> int:
        return self._base * (self._factor ** max(0, attempt - 1))

    @property
    def max_attempts(self) -> int:
        return self._max


class DefaultNetworkPolicy(NetworkPolicyPort):
    def __init__(self, cooldown_seconds: int = 60, enable_vpn: bool = False):
        self.cooldown_seconds = cooldown_seconds
        self.enable_vpn = enable_vpn
        self._account_timestamps: dict[str, float] = {}
        self._device_vpn_status: dict[str, bool] = {}

    def rotate_ip(self, device_id: str) -> None:
        """IP 로테이션 (VPN/프록시 전환)"""
        try:
            if not self.enable_vpn:
                return

            # ADB 명령으로 VPN 앱 재시작
            import subprocess
            subprocess.run([
                'adb', '-s', device_id, 'shell', 'am', 'force-stop', 'com.vpn.app'
            ], capture_output=True, timeout=5)
            time.sleep(1)
            subprocess.run([
                'adb', '-s', device_id, 'shell', 'am', 'start', 'com.vpn.app/.MainActivity'
            ], capture_output=True, timeout=5)
            time.sleep(3)

            self._device_vpn_status[device_id] = True

        except Exception as e:
            print(f"[NETWORK] IP rotation failed for {device_id}: {e}")
            self._device_vpn_status[device_id] = False

    def apply_vpn(self, device_id: str) -> None:
        """VPN 연결 확인 및 적용"""
        try:
            if not self.enable_vpn:
                return

            # VPN 상태 확인
            if self._device_vpn_status.get(device_id, False):
                return  # Already connected

            # VPN 앱 실행
            import subprocess
            subprocess.run([
                'adb', '-s', device_id, 'shell', 'am', 'start', 'com.vpn.app/.MainActivity'
            ], capture_output=True, timeout=10)
            time.sleep(5)

            self._device_vpn_status[device_id] = True

        except Exception as e:
            print(f"[NETWORK] VPN application failed for {device_id}: {e}")
            self._device_vpn_status[device_id] = False

    def enforce_cooldown(self, account_id: str) -> None:
        """계정별 쿨다운 적용 (속도 제한)"""
        try:
            last_action = self._account_timestamps.get(account_id)

            if last_action is not None:
                elapsed = time.time() - last_action
                if elapsed < self.cooldown_seconds:
                    wait_time = self.cooldown_seconds - elapsed
                    print(f"[COOLDOWN] Account {account_id[:8]}: waiting {wait_time:.1f}s")
                    time.sleep(wait_time)

            # 현재 시간 기록
            self._account_timestamps[account_id] = time.time()

        except Exception as e:
            print(f"[NETWORK] Cooldown enforcement failed for {account_id}: {e}")


class NekoBoxNetworkPolicy(NetworkPolicyPort):
    """NekoBox VPN 기반 네트워크 정책"""

    def __init__(
        self,
        cooldown_seconds: int = 60,
        vpn_controller=None,
        enable_profile_rotation: bool = False
    ):
        self.cooldown_seconds = cooldown_seconds
        self.vpn_controller = vpn_controller
        self.enable_profile_rotation = enable_profile_rotation
        self._account_timestamps: dict[str, float] = {}
        self._device_current_profile: dict[str, int] = {}

    def rotate_ip(self, device_id: str) -> None:
        """NekoBox VPN 프로필 로테이션을 통한 IP 로테이션"""
        try:
            if not self.vpn_controller or not self.enable_profile_rotation:
                print(f"[NEKOBOX] IP rotation disabled for {device_id}")
                return

            print(f"[NEKOBOX] {device_id} IP rotation via profile switch...")

            # 현재 프로필 인덱스 가져오기
            current_profile = self._device_current_profile.get(device_id, 0)
            next_profile = current_profile + 1

            # 최대 프로필 수 (가정: 3개)
            max_profiles = 3
            if next_profile >= max_profiles:
                next_profile = 0

            # VPN 비활성화
            self.vpn_controller.deactivate_vpn(device_id)
            time.sleep(2)

            # 새 프로필로 VPN 활성화
            if self.vpn_controller.activate_vpn(device_id, profile_index=next_profile):
                self._device_current_profile[device_id] = next_profile
                print(f"[NEKOBOX] [OK] {device_id} switched to profile {next_profile}")
            else:
                print(f"[NEKOBOX] [ERROR] {device_id} profile switch failed")

        except Exception as e:
            print(f"[NEKOBOX] IP rotation failed for {device_id}: {e}")

    def apply_vpn(self, device_id: str) -> None:
        """NekoBox VPN 연결 확인 및 적용"""
        try:
            if not self.vpn_controller:
                print(f"[NEKOBOX] VPN controller not initialized for {device_id}")
                return

            # VPN 상태 확인
            from nekobox_vpn_controller import VPNStatus
            vpn_status = self.vpn_controller.get_vpn_status(device_id)

            if vpn_status == VPNStatus.CONNECTED:
                print(f"[NEKOBOX] {device_id} VPN already connected")
                return

            # VPN 활성화
            print(f"[NEKOBOX] {device_id} activating VPN...")
            profile_index = self._device_current_profile.get(device_id, 0)

            if self.vpn_controller.activate_vpn(device_id, profile_index):
                print(f"[NEKOBOX] [OK] {device_id} VPN connected")
            else:
                print(f"[NEKOBOX] [ERROR] {device_id} VPN connection failed")

        except Exception as e:
            print(f"[NEKOBOX] VPN application failed for {device_id}: {e}")

    def enforce_cooldown(self, account_id: str) -> None:
        """계정별 쿨다운 적용 (속도 제한)"""
        try:
            last_action = self._account_timestamps.get(account_id)

            if last_action is not None:
                elapsed = time.time() - last_action
                if elapsed < self.cooldown_seconds:
                    wait_time = self.cooldown_seconds - elapsed
                    print(f"[COOLDOWN] Account {account_id[:8]}: waiting {wait_time:.1f}s")
                    time.sleep(wait_time)

            # 현재 시간 기록
            self._account_timestamps[account_id] = time.time()

        except Exception as e:
            print(f"[NETWORK] Cooldown enforcement failed for {account_id}: {e}")


class DefaultResultClassifier(ResultClassifierPort):
    def classify(self, raw: ExecResult) -> ExecResult:
        # TODO: inspect raw.extra / exceptions → map to reason/fatal
        if raw.reason == ReasonCode.NETWORK_429:
            raw.fatal = False
        return raw
