"""
WiFi 자동 연결 및 네트워크 설정 시스템 (개선 버전)
16대 디바이스 일괄 WiFi 연결 및 인터넷 접근 설정

개선 사항:
- 환경 변수 기반 설정 (보안 강화)
- 재시도 로직 (지수 백오프)
- 배터리 최적화 제외 (VPN 안정성)
- 구체적인 예외 처리
- 네트워크 품질 모니터링
- 설정 가능한 타임아웃
"""

from __future__ import annotations
import subprocess
import time
import re
import shlex
import os
from typing import List, Dict, Optional, Tuple
from pathlib import Path
from dataclasses import dataclass
from enum import Enum

from adapters.app_logger import AppLogger


class NetworkType(Enum):
    """네트워크 타입"""
    WIFI = "wifi"
    MOBILE_DATA = "mobile_data"
    VPN = "vpn"
    NONE = "none"


class ConnectionQuality(Enum):
    """연결 품질"""
    EXCELLENT = "excellent"  # 지연 < 50ms, 패킷 손실 0%
    GOOD = "good"           # 지연 < 100ms, 패킷 손실 < 5%
    FAIR = "fair"           # 지연 < 200ms, 패킷 손실 < 10%
    POOR = "poor"           # 지연 < 500ms, 패킷 손실 < 20%
    UNUSABLE = "unusable"   # 그 외


@dataclass
class NetworkConfig:
    """네트워크 설정"""
    # 재시도 설정
    max_retries: int = 3
    retry_delay_base: int = 2  # 초 (지수 백오프)

    # 타임아웃 설정
    wifi_enable_timeout: int = 5
    wifi_scan_timeout: int = 15
    wifi_connect_timeout: int = 15
    connection_verify_timeout: int = 10

    # 연결 확인 설정
    ping_count: int = 3
    ping_timeout: int = 5

    # 배터리 최적화 제외 대상
    battery_optimize_exclude_apps: List[str] = None

    def __post_init__(self):
        if self.battery_optimize_exclude_apps is None:
            self.battery_optimize_exclude_apps = [
                "moe.nb4a",  # NekoBox
                "com.google.android.youtube",
                "com.android.chrome"
            ]


@dataclass
class NetworkStatus:
    """네트워크 상태 정보"""
    device_id: str
    connected: bool
    network_type: NetworkType
    ssid: Optional[str] = None
    signal_strength: Optional[int] = None
    ip_address: Optional[str] = None
    quality: Optional[ConnectionQuality] = None
    latency_ms: Optional[float] = None
    packet_loss_percent: Optional[float] = None


class WiFiAutoConnectorImproved:
    """WiFi 자동 연결 및 네트워크 관리 (개선 버전)"""

    def __init__(self, logger: AppLogger, config: Optional[NetworkConfig] = None):
        self.logger = logger
        self.config = config or NetworkConfig()

        # 환경 변수에서 WiFi 설정 로드
        self.wifi_configs = self._load_wifi_configs_from_env()

        # 일반적인 WiFi 설정들 (환경 변수가 없을 경우 폴백)
        self.common_wifi_configs = [
            {"ssid": "AndroidAP", "password": ""},  # 개방형
            {"ssid": "WIFI", "password": ""},
            {"ssid": "WiFi", "password": ""},
            {"ssid": "Guest", "password": ""},
            {"ssid": "Public", "password": ""},
            {"ssid": "Free", "password": ""},
            {"ssid": "Internet", "password": ""},
        ]

    def _load_wifi_configs_from_env(self) -> List[Dict[str, str]]:
        """환경 변수에서 WiFi 설정 로드

        환경 변수 형식:
        WIFI_CONFIG_1=SSID:PASSWORD
        WIFI_CONFIG_2=SSID:PASSWORD
        ...
        """
        configs = []
        i = 1
        while True:
            env_key = f"WIFI_CONFIG_{i}"
            wifi_config = os.environ.get(env_key)

            if not wifi_config:
                break

            try:
                if ':' in wifi_config:
                    ssid, password = wifi_config.split(':', 1)
                    configs.append({"ssid": ssid.strip(), "password": password.strip()})
                else:
                    # 비밀번호 없는 개방형
                    configs.append({"ssid": wifi_config.strip(), "password": ""})
            except Exception as e:
                self.logger.warning(f"Invalid WiFi config in {env_key}: {e}")

            i += 1

        if configs:
            self.logger.info(f"Loaded {len(configs)} WiFi configs from environment variables")

        return configs

    def setup_network_for_all_devices(self, device_ids: List[str]) -> Dict[str, NetworkStatus]:
        """모든 디바이스 네트워크 설정"""
        try:
            self.logger.info(f"[NETWORK] {len(device_ids)}대 디바이스 네트워크 설정 시작...")

            results = {}
            success_count = 0

            # 배터리 최적화 제외 먼저 실행
            self._disable_battery_optimization_for_all(device_ids)

            for i, device_id in enumerate(device_ids, 1):
                self.logger.info(f"📶 [{i}/{len(device_ids)}] {device_id} 네트워크 설정 중...")

                status = self.setup_device_network(device_id)
                results[device_id] = status

                if status.connected:
                    success_count += 1
                    quality_str = status.quality.value if status.quality else "unknown"
                    self.logger.info(
                        f"[OK] [{i}/{len(device_ids)}] {device_id} "
                        f"네트워크 연결 성공 (타입: {status.network_type.value}, "
                        f"품질: {quality_str}, 지연: {status.latency_ms}ms)"
                    )
                else:
                    self.logger.warning(
                        f"[WARNING] [{i}/{len(device_ids)}] {device_id} 네트워크 연결 실패"
                    )

            self.logger.info(f"[STATS] 네트워크 설정 결과: {success_count}/{len(device_ids)}대 성공")
            return results

        except Exception as e:
            self.logger.error(f"[FAIL] 전체 네트워크 설정 실패: {e}", exc_info=True)
            return {}

    def setup_device_network(self, device_id: str) -> NetworkStatus:
        """개별 디바이스 네트워크 설정 (재시도 포함)"""
        last_exception = None

        for attempt in range(1, self.config.max_retries + 1):
            try:
                self.logger.debug(f"네트워크 설정 시도 {attempt}/{self.config.max_retries}: {device_id}")

                # 1단계: WiFi 활성화
                if not self._enable_wifi_with_retry(device_id):
                    self.logger.warning(f"[WARNING] {device_id} WiFi 활성화 실패, 모바일 데이터 시도")
                    return self._try_mobile_data_with_status(device_id)

                # 2단계: 사용 가능한 WiFi 스캔
                available_networks = self._scan_wifi_networks_with_retry(device_id)
                if not available_networks:
                    self.logger.warning(f"[WARNING] {device_id} 사용 가능한 WiFi 없음, 모바일 데이터 시도")
                    return self._try_mobile_data_with_status(device_id)

                # 3단계: WiFi 연결 시도
                if self._connect_to_best_wifi(device_id, available_networks):
                    # 연결 성공, 상태 확인 및 반환
                    status = self._get_network_status(device_id)
                    if status.connected and status.quality != ConnectionQuality.UNUSABLE:
                        return status

                # 4단계: WiFi 실패 시 모바일 데이터 시도
                return self._try_mobile_data_with_status(device_id)

            except subprocess.TimeoutExpired as e:
                last_exception = e
                self.logger.warning(f"네트워크 설정 타임아웃 (시도 {attempt}/{self.config.max_retries}): {device_id}")
                if attempt < self.config.max_retries:
                    delay = self.config.retry_delay_base ** attempt
                    self.logger.debug(f"{delay}초 후 재시도...")
                    time.sleep(delay)

            except Exception as e:
                last_exception = e
                self.logger.error(f"네트워크 설정 오류 (시도 {attempt}/{self.config.max_retries}): {e}", exc_info=True)
                if attempt < self.config.max_retries:
                    delay = self.config.retry_delay_base ** attempt
                    time.sleep(delay)

        # 모든 재시도 실패
        self.logger.error(f"[FAIL] {device_id} 네트워크 설정 실패 (모든 재시도 소진)")
        return NetworkStatus(
            device_id=device_id,
            connected=False,
            network_type=NetworkType.NONE
        )

    def _disable_battery_optimization_for_all(self, device_ids: List[str]):
        """모든 디바이스에서 특정 앱 배터리 최적화 제외"""
        try:
            self.logger.info(f"[BATTERY] 배터리 최적화 제외 설정 중...")

            for device_id in device_ids:
                for package in self.config.battery_optimize_exclude_apps:
                    try:
                        # 배터리 최적화 제외
                        cmd = [
                            'shell', 'dumpsys', 'deviceidle', 'whitelist',
                            '+' + package
                        ]
                        result = self._adb_command(device_id, cmd)

                        if result.returncode == 0:
                            self.logger.debug(f"배터리 최적화 제외 성공: {device_id} -> {package}")
                        else:
                            self.logger.debug(f"배터리 최적화 제외 실패: {device_id} -> {package}")

                    except Exception as e:
                        self.logger.debug(f"배터리 최적화 설정 오류 {device_id}/{package}: {e}")

            self.logger.info(f"[BATTERY] 배터리 최적화 제외 설정 완료")

        except Exception as e:
            self.logger.warning(f"배터리 최적화 설정 실패: {e}")

    def _enable_wifi_with_retry(self, device_id: str) -> bool:
        """WiFi 활성화 (재시도 포함)"""
        for attempt in range(1, self.config.max_retries + 1):
            try:
                # WiFi 상태 확인
                result = self._adb_command(device_id, ['shell', 'settings', 'get', 'global', 'wifi_on'])
                if result.returncode == 0 and '1' in result.stdout:
                    self.logger.debug(f"{device_id} WiFi 이미 활성화됨")
                    return True

                # WiFi 활성화
                self._adb_command(device_id, ['shell', 'svc', 'wifi', 'enable'])
                time.sleep(self.config.wifi_enable_timeout)

                # 다시 확인
                result = self._adb_command(device_id, ['shell', 'settings', 'get', 'global', 'wifi_on'])
                if result.returncode == 0 and '1' in result.stdout:
                    return True

                if attempt < self.config.max_retries:
                    self.logger.debug(f"WiFi 활성화 재시도 {attempt + 1}/{self.config.max_retries}")
                    time.sleep(2)

            except Exception as e:
                self.logger.debug(f"WiFi 활성화 오류 {device_id}: {e}")
                if attempt < self.config.max_retries:
                    time.sleep(2)

        return False

    def _scan_wifi_networks_with_retry(self, device_id: str) -> List[Dict[str, str]]:
        """WiFi 네트워크 스캔 (재시도 포함)"""
        for attempt in range(1, self.config.max_retries + 1):
            try:
                # WiFi 스캔 시작
                self._adb_command(device_id, ['shell', 'cmd', 'wifi', 'start-scan'])
                time.sleep(self.config.wifi_scan_timeout)

                # 스캔 결과 조회
                result = self._adb_command(device_id, ['shell', 'cmd', 'wifi', 'list-scan-results'])
                if result.returncode != 0:
                    self.logger.warning(f"WiFi 스캔 결과 조회 실패 {device_id}: {result.stderr}")
                    if attempt < self.config.max_retries:
                        time.sleep(2)
                        continue
                    return []

                networks = []
                lines = result.stdout.strip().split('\n')[1:]  # 헤더 제외

                for line in lines:
                    if line.strip():
                        parts = line.split('\t')
                        if len(parts) >= 5:
                            ssid = parts[0].strip()
                            # <unknown ssid> 및 빈 SSID 필터링
                            if ssid and ssid != '<unknown ssid>':
                                networks.append({
                                    'ssid': ssid,
                                    'bssid': parts[1].strip(),
                                    'frequency': parts[2].strip(),
                                    'signal': parts[3].strip(),
                                    'security': parts[4].strip()
                                })

                if networks:
                    self.logger.debug(f"{device_id} 발견된 WiFi: {len(networks)}개")
                    return networks
                elif attempt < self.config.max_retries:
                    self.logger.debug(f"WiFi 스캔 재시도 {attempt + 1}/{self.config.max_retries}")
                    time.sleep(3)

            except Exception as e:
                self.logger.debug(f"WiFi 스캔 오류 {device_id}: {e}")
                if attempt < self.config.max_retries:
                    time.sleep(3)

        return []

    def _connect_to_best_wifi(self, device_id: str, networks: List[Dict[str, str]]) -> bool:
        """최적 WiFi에 연결"""
        try:
            # 환경 변수에서 로드한 WiFi 우선 시도
            if self.wifi_configs:
                for config in self.wifi_configs:
                    ssid = config['ssid']
                    password = config['password']

                    # 스캔 결과에 해당 SSID가 있는지 확인
                    if any(n['ssid'] == ssid for n in networks):
                        self.logger.info(f"📶 {device_id} 설정된 WiFi 연결 시도: {ssid}")

                        if self._connect_wifi_network_with_retry(device_id, ssid, password):
                            return True

            # 개방형 네트워크 시도
            open_networks = [
                n for n in networks
                if 'WPA' not in n.get('security', '') and 'WEP' not in n.get('security', '')
            ]

            # 신호 강도순으로 정렬
            open_networks.sort(key=lambda n: int(n.get('signal', '-100')), reverse=True)

            for network in open_networks[:3]:  # 상위 3개만 시도
                ssid = network['ssid']
                if ssid:
                    self.logger.info(f"📶 {device_id} 개방형 WiFi 연결 시도: {ssid} (신호: {network.get('signal')}dBm)")

                    if self._connect_wifi_network_with_retry(device_id, ssid, ""):
                        return True

            # 일반적인 WiFi 설정들 시도
            for config in self.common_wifi_configs:
                ssid = config['ssid']
                password = config['password']

                # 스캔 결과에 해당 SSID가 있는지 확인
                if any(n['ssid'] == ssid for n in networks):
                    self.logger.info(f"📶 {device_id} 공용 WiFi 연결 시도: {ssid}")

                    if self._connect_wifi_network_with_retry(device_id, ssid, password):
                        return True

            return False

        except Exception as e:
            self.logger.debug(f"WiFi 연결 실패 {device_id}: {e}")
            return False

    def _connect_wifi_network_with_retry(self, device_id: str, ssid: str, password: str) -> bool:
        """특정 WiFi 네트워크에 연결 (재시도 포함)"""
        for attempt in range(1, self.config.max_retries + 1):
            try:
                if password:
                    cmd = ['shell', 'cmd', 'wifi', 'connect-network', ssid, 'wpa2', password]
                else:
                    cmd = ['shell', 'cmd', 'wifi', 'connect-network', ssid, 'open']

                result = self._adb_command(device_id, cmd)
                if result.returncode != 0:
                    self.logger.warning(f"WiFi 연결 실패 {device_id} → {ssid}: {result.stderr}")
                    if attempt < self.config.max_retries:
                        time.sleep(2)
                        continue
                    return False

                # 연결 대기
                time.sleep(self.config.wifi_connect_timeout)

                # 연결 상태 확인
                if self._check_wifi_connected(device_id):
                    return True
                elif attempt < self.config.max_retries:
                    self.logger.debug(f"WiFi 연결 재시도 {attempt + 1}/{self.config.max_retries}")
                    time.sleep(3)

            except Exception as e:
                self.logger.debug(f"WiFi 네트워크 연결 오류 {device_id} {ssid}: {e}")
                if attempt < self.config.max_retries:
                    time.sleep(3)

        return False

    def _check_wifi_connected(self, device_id: str) -> bool:
        """WiFi 연결 상태 확인"""
        try:
            # 방법 1: IP 주소 확인 (가장 확실)
            result = self._adb_command(device_id, ['shell', 'ip', 'addr', 'show', 'wlan0'])
            if result.returncode == 0 and 'inet ' in result.stdout:
                return True

            # 방법 2: dumpsys connectivity
            result = self._adb_command(device_id, ['shell', 'dumpsys', 'connectivity'])
            if result.returncode == 0 and 'CONNECTED/CONNECTED' in result.stdout:
                return True

            return False

        except Exception as e:
            self.logger.debug(f"WiFi 상태 확인 오류 {device_id}: {e}")
            return False

    def _try_mobile_data_with_status(self, device_id: str) -> NetworkStatus:
        """모바일 데이터 활성화 시도 및 상태 반환"""
        try:
            self.logger.info(f"[DEVICE] {device_id} 모바일 데이터 활성화 시도...")

            # 모바일 데이터 활성화
            self._adb_command(device_id, ['shell', 'svc', 'data', 'enable'])
            time.sleep(5)

            # 모바일 데이터 상태 확인
            result = self._adb_command(device_id, ['shell', 'dumpsys', 'telephony.registry'])
            if result.returncode == 0 and ('CONNECTED' in result.stdout or 'mDataConnectionState=2' in result.stdout):
                # 인터넷 연결 확인
                if self._verify_internet_connection(device_id):
                    return self._get_network_status(device_id)

            # 모바일 데이터 실패
            return NetworkStatus(
                device_id=device_id,
                connected=False,
                network_type=NetworkType.NONE
            )

        except Exception as e:
            self.logger.debug(f"모바일 데이터 활성화 오류 {device_id}: {e}")
            return NetworkStatus(
                device_id=device_id,
                connected=False,
                network_type=NetworkType.NONE
            )

    def _verify_internet_connection(self, device_id: str) -> bool:
        """인터넷 연결 확인"""
        try:
            # Google DNS로 ping 테스트
            result = self._adb_command(
                device_id,
                ['shell', 'ping', '-c', str(self.config.ping_count), '-W', str(self.config.ping_timeout), '8.8.8.8']
            )
            if result.returncode == 0:
                self.logger.info(f"[OK] {device_id} 인터넷 연결 확인됨")
                return True

            # Cloudflare DNS로 재시도
            result = self._adb_command(
                device_id,
                ['shell', 'ping', '-c', str(self.config.ping_count), '-W', str(self.config.ping_timeout), '1.1.1.1']
            )
            if result.returncode == 0:
                self.logger.info(f"[OK] {device_id} 인터넷 연결 확인됨 (Cloudflare)")
                return True

            self.logger.warning(f"[WARNING] {device_id} 인터넷 연결 실패")
            return False

        except Exception as e:
            self.logger.debug(f"인터넷 연결 확인 오류 {device_id}: {e}")
            return False

    def _get_network_status(self, device_id: str) -> NetworkStatus:
        """네트워크 상태 정보 수집"""
        try:
            # 기본 상태
            status = NetworkStatus(
                device_id=device_id,
                connected=False,
                network_type=NetworkType.NONE
            )

            # WiFi 연결 확인
            result = self._adb_command(device_id, ['shell', 'dumpsys', 'wifi'])
            if result.returncode == 0 and 'Wi-Fi is enabled' in result.stdout:
                # SSID 추출
                ssid_match = re.search(r'SSID:\s*"([^"]+)"', result.stdout)
                if ssid_match:
                    status.ssid = ssid_match.group(1)
                    status.network_type = NetworkType.WIFI
                    status.connected = True

                # 신호 강도 추출
                signal_match = re.search(r'RSSI:\s*(-?\d+)', result.stdout)
                if signal_match:
                    status.signal_strength = int(signal_match.group(1))

            # IP 주소 확인
            result = self._adb_command(device_id, ['shell', 'ip', 'addr', 'show', 'wlan0'])
            if result.returncode == 0:
                ip_match = re.search(r'inet\s+(\d+\.\d+\.\d+\.\d+)', result.stdout)
                if ip_match:
                    status.ip_address = ip_match.group(1)
                    status.connected = True

            # 모바일 데이터 확인 (WiFi가 없는 경우)
            if not status.connected:
                result = self._adb_command(device_id, ['shell', 'dumpsys', 'telephony.registry'])
                if result.returncode == 0 and 'CONNECTED' in result.stdout:
                    status.network_type = NetworkType.MOBILE_DATA
                    status.connected = True

            # VPN 확인
            result = self._adb_command(device_id, ['shell', 'ip', 'addr', 'show', 'tun0'])
            if result.returncode == 0 and 'inet' in result.stdout:
                status.network_type = NetworkType.VPN
                status.connected = True

            # 연결 품질 확인
            if status.connected:
                quality_info = self._check_connection_quality(device_id)
                status.quality = quality_info['quality']
                status.latency_ms = quality_info['latency_ms']
                status.packet_loss_percent = quality_info['packet_loss_percent']

            return status

        except Exception as e:
            self.logger.debug(f"네트워크 상태 수집 오류 {device_id}: {e}")
            return NetworkStatus(
                device_id=device_id,
                connected=False,
                network_type=NetworkType.NONE
            )

    def _check_connection_quality(self, device_id: str) -> Dict:
        """연결 품질 확인"""
        try:
            # Ping 테스트
            result = self._adb_command(
                device_id,
                ['shell', 'ping', '-c', '10', '-W', '2', '8.8.8.8']
            )

            if result.returncode != 0:
                return {
                    'quality': ConnectionQuality.UNUSABLE,
                    'latency_ms': None,
                    'packet_loss_percent': 100.0
                }

            # 지연 시간 추출
            latency_match = re.search(r'avg\s*=\s*([\d.]+)', result.stdout)
            latency_ms = float(latency_match.group(1)) if latency_match else None

            # 패킷 손실률 추출
            loss_match = re.search(r'(\d+)%\s+packet loss', result.stdout)
            packet_loss = float(loss_match.group(1)) if loss_match else 0.0

            # 품질 판단
            if latency_ms is None:
                quality = ConnectionQuality.POOR
            elif latency_ms < 50 and packet_loss == 0:
                quality = ConnectionQuality.EXCELLENT
            elif latency_ms < 100 and packet_loss < 5:
                quality = ConnectionQuality.GOOD
            elif latency_ms < 200 and packet_loss < 10:
                quality = ConnectionQuality.FAIR
            elif latency_ms < 500 and packet_loss < 20:
                quality = ConnectionQuality.POOR
            else:
                quality = ConnectionQuality.UNUSABLE

            return {
                'quality': quality,
                'latency_ms': latency_ms,
                'packet_loss_percent': packet_loss
            }

        except Exception as e:
            self.logger.debug(f"연결 품질 확인 오류 {device_id}: {e}")
            return {
                'quality': ConnectionQuality.POOR,
                'latency_ms': None,
                'packet_loss_percent': None
            }

    def _adb_command(self, device_id: str, command) -> subprocess.CompletedProcess:
        """ADB 명령어 실행"""
        try:
            adb_path = self._get_adb_path()

            if isinstance(command, list):
                full_command = [adb_path, '-s', device_id] + command
            elif isinstance(command, str):
                full_command = [adb_path, '-s', device_id] + shlex.split(command)
            else:
                raise ValueError(f"command must be list or str, got {type(command)}")

            result = subprocess.run(
                full_command,
                capture_output=True,
                text=True,
                timeout=30,
                encoding='utf-8',
                errors='ignore'  # UTF-8 디코딩 오류 무시
            )

            if result.returncode != 0 and result.stderr:
                self.logger.debug(f"ADB 명령 실행 오류 [{device_id}]: {result.stderr[:200]}")

            return result

        except subprocess.TimeoutExpired as e:
            self.logger.warning(f"ADB 명령어 타임아웃: {e}")
            raise
        except Exception as e:
            self.logger.debug(f"ADB 명령어 실행 오류: {e}")
            return subprocess.CompletedProcess([], 1, "", str(e))

    def _get_adb_path(self) -> str:
        """ADB 경로 반환"""
        possible_paths = [
            r"C:\Program Files\Laixi\tools\platform-tools\adb.exe",
            r"C:\Android\platform-tools\adb.exe",
            r"C:\Users\{}\AppData\Local\Android\Sdk\platform-tools\adb.exe".format(Path.home().name),
            "adb"
        ]

        for path in possible_paths:
            if Path(path).exists() or path == "adb":
                return path

        raise FileNotFoundError("ADB not found")


def setup_network_for_phoneboard_improved(
    device_ids: List[str],
    logger: AppLogger,
    config: Optional[NetworkConfig] = None
) -> Dict[str, NetworkStatus]:
    """폰보드용 네트워크 일괄 설정 (개선 버전)"""
    try:
        connector = WiFiAutoConnectorImproved(logger, config)
        return connector.setup_network_for_all_devices(device_ids)

    except Exception as e:
        logger.error(f"[FAIL] 폰보드 네트워크 설정 실패: {e}", exc_info=True)
        return {}


if __name__ == "__main__":
    # 테스트 실행
    from adapters.app_logger import AppLogger
    from phoneboard_manager import PhoneBoardManager

    logger = AppLogger()

    # 설정 커스터마이징 예시
    config = NetworkConfig(
        max_retries=3,
        wifi_scan_timeout=15,
        wifi_connect_timeout=15
    )

    phoneboard = PhoneBoardManager(logger)

    print("[NETWORK] WiFi 자동 연결 시스템 (개선 버전) 테스트")
    print("=" * 60)

    # 연결된 디바이스 확인
    devices = phoneboard.scan_devices()
    if not devices:
        print("[FAIL] 연결된 디바이스가 없습니다!")
        exit(1)

    print(f"[DEVICE] {len(devices)}대 디바이스 발견")

    # 처음 2대로 테스트
    test_devices = devices[:2]
    print(f"[TEST] 테스트 대상: {test_devices}")

    # WiFi 자동 연결 시도
    results = setup_network_for_phoneboard_improved(test_devices, logger, config)

    success_count = sum(1 for status in results.values() if status.connected)
    print(f"\n[STATS] 결과: {success_count}/{len(test_devices)}대 네트워크 연결 성공")

    for device_id, status in results.items():
        if status.connected:
            quality_str = status.quality.value if status.quality else "unknown"
            print(f"   {device_id}: [OK] {status.network_type.value} "
                  f"(품질: {quality_str}, 지연: {status.latency_ms}ms)")
        else:
            print(f"   {device_id}: [FAIL] 연결 실패")

    if success_count > 0:
        print("\n🎉 네트워크 연결 완료!")
        print("[TIP] 이제 NekoBox 프록시 설정이 가능합니다")
    else:
        print("\n[WARNING] 수동 WiFi 설정이 필요합니다")
