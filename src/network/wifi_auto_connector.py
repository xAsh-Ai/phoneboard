"""
WiFi 자동 연결 및 네트워크 설정 시스템
16대 디바이스 일괄 WiFi 연결 및 인터넷 접근 설정
"""

from __future__ import annotations
import subprocess
import time
import re
import shlex
from typing import List, Dict, Optional, Tuple
from pathlib import Path

from adapters.app_logger import AppLogger


class WiFiAutoConnector:
    """WiFi 자동 연결 및 네트워크 관리"""
    
    def __init__(self, logger: AppLogger):
        self.logger = logger
        
        # 일반적인 WiFi 설정들 (우선순위 순)
        self.common_wifi_configs = [
            {"ssid": "AndroidAP", "password": ""},  # 개방형
            {"ssid": "WIFI", "password": ""},
            {"ssid": "WiFi", "password": ""},
            {"ssid": "Guest", "password": ""},
            {"ssid": "Public", "password": ""},
            {"ssid": "Free", "password": ""},
            {"ssid": "Internet", "password": ""},
        ]
    
    def setup_network_for_all_devices(self, device_ids: List[str]) -> Dict[str, bool]:
        """모든 디바이스 네트워크 설정"""
        try:
            self.logger.info(f"[NETWORK] {len(device_ids)}대 디바이스 네트워크 설정 시작...")
            
            results = {}
            success_count = 0
            
            for i, device_id in enumerate(device_ids, 1):
                self.logger.info(f"📶 [{i}/{len(device_ids)}] {device_id} 네트워크 설정 중...")
                
                if self.setup_device_network(device_id):
                    results[device_id] = True
                    success_count += 1
                    self.logger.info(f"[OK] [{i}/{len(device_ids)}] {device_id} 네트워크 연결 성공")
                else:
                    results[device_id] = False
                    self.logger.warning(f"[WARNING] [{i}/{len(device_ids)}] {device_id} 네트워크 연결 실패")
            
            self.logger.info(f"[STATS] 네트워크 설정 결과: {success_count}/{len(device_ids)}대 성공")
            return results
            
        except Exception as e:
            self.logger.error(f"[FAIL] 전체 네트워크 설정 실패: {e}")
            return {}
    
    def setup_device_network(self, device_id: str) -> bool:
        """개별 디바이스 네트워크 설정"""
        try:
            # 1단계: WiFi 활성화
            if not self._enable_wifi(device_id):
                self.logger.warning(f"[WARNING] {device_id} WiFi 활성화 실패")
                return self._try_mobile_data(device_id)
            
            # 2단계: 사용 가능한 WiFi 스캔
            available_networks = self._scan_wifi_networks(device_id)
            if not available_networks:
                self.logger.warning(f"[WARNING] {device_id} 사용 가능한 WiFi 없음")
                return self._try_mobile_data(device_id)
            
            # 3단계: WiFi 연결 시도
            if self._connect_to_best_wifi(device_id, available_networks):
                return self._verify_internet_connection(device_id)
            
            # 4단계: WiFi 실패 시 모바일 데이터 시도
            return self._try_mobile_data(device_id)
            
        except Exception as e:
            self.logger.error(f"[FAIL] {device_id} 네트워크 설정 실패: {e}")
            return False
    
    def _enable_wifi(self, device_id: str) -> bool:
        """WiFi 활성화"""
        try:
            # WiFi 상태 확인
            result = self._adb_command(device_id, ['shell', 'settings', 'get', 'global', 'wifi_on'])
            if result.returncode == 0 and '1' in result.stdout:
                self.logger.debug(f"{device_id} WiFi 이미 활성화됨")
                return True

            # WiFi 활성화
            self._adb_command(device_id, ['shell', 'svc', 'wifi', 'enable'])
            time.sleep(3)

            # WiFi 설정 화면 열기 (사용자 확인용)
            self._adb_command(device_id, ['shell', 'am', 'start', '-a', 'android.settings.WIFI_SETTINGS'])
            time.sleep(2)

            # 다시 확인
            result = self._adb_command(device_id, ['shell', 'settings', 'get', 'global', 'wifi_on'])
            return result.returncode == 0 and '1' in result.stdout
            
        except Exception as e:
            self.logger.debug(f"WiFi 활성화 실패 {device_id}: {e}")
            return False
    
    def _scan_wifi_networks(self, device_id: str) -> List[Dict[str, str]]:
        """WiFi 네트워크 스캔"""
        try:
            # WiFi 스캔 시작
            self._adb_command(device_id, ['shell', 'cmd', 'wifi', 'start-scan'])
            time.sleep(10)  # 5초 → 10초로 증가 (Android 9 안정성 향상)
            
            # 스캔 결과 조회
            result = self._adb_command(device_id, ['shell', 'cmd', 'wifi', 'list-scan-results'])
            if result.returncode != 0:
                self.logger.warning(f"WiFi 스캔 결과 조회 실패 {device_id}: {result.stderr}")
                return []
            
            networks = []
            lines = result.stdout.strip().split('\n')[1:]  # 헤더 제외
            
            for line in lines:
                if line.strip():
                    parts = line.split('\t')
                    if len(parts) >= 5:
                        networks.append({
                            'ssid': parts[0].strip(),
                            'bssid': parts[1].strip(),
                            'frequency': parts[2].strip(),
                            'signal': parts[3].strip(),
                            'security': parts[4].strip()
                        })
            
            self.logger.debug(f"{device_id} 발견된 WiFi: {len(networks)}개")
            return networks
            
        except Exception as e:
            self.logger.debug(f"WiFi 스캔 실패 {device_id}: {e}")
            return []
    
    def _connect_to_best_wifi(self, device_id: str, networks: List[Dict[str, str]]) -> bool:
        """최적 WiFi에 연결"""
        try:
            # 개방형 네트워크 우선 시도
            open_networks = [n for n in networks if 'WPA' not in n.get('security', '') and 'WEP' not in n.get('security', '')]
            
            for network in open_networks:
                ssid = network['ssid']
                if ssid and ssid != '<unknown ssid>':
                    self.logger.info(f"📶 {device_id} 개방형 WiFi 연결 시도: {ssid}")
                    
                    if self._connect_wifi_network(device_id, ssid, ""):
                        return True
            
            # 일반적인 WiFi 설정들 시도
            for config in self.common_wifi_configs:
                ssid = config['ssid']
                password = config['password']
                
                # 스캔 결과에 해당 SSID가 있는지 확인
                if any(n['ssid'] == ssid for n in networks):
                    self.logger.info(f"📶 {device_id} WiFi 연결 시도: {ssid}")
                    
                    if self._connect_wifi_network(device_id, ssid, password):
                        return True
            
            return False
            
        except Exception as e:
            self.logger.debug(f"WiFi 연결 실패 {device_id}: {e}")
            return False
    
    def _connect_wifi_network(self, device_id: str, ssid: str, password: str) -> bool:
        """특정 WiFi 네트워크에 연결"""
        try:
            if password:
                # 보안 WiFi 연결 - 리스트 방식으로 변경
                cmd = ['shell', 'cmd', 'wifi', 'connect-network', ssid, 'wpa2', password]
            else:
                # 개방형 WiFi 연결 - 리스트 방식으로 변경
                cmd = ['shell', 'cmd', 'wifi', 'connect-network', ssid, 'open']

            result = self._adb_command(device_id, cmd)
            if result.returncode != 0:
                self.logger.warning(f"WiFi 연결 실패 {device_id} → {ssid}: {result.stderr}")
                return False
            
            # 연결 대기
            time.sleep(10)
            
            # 연결 상태 확인
            return self._check_wifi_connected(device_id)
            
        except Exception as e:
            self.logger.debug(f"WiFi 네트워크 연결 실패 {device_id} {ssid}: {e}")
            return False
    
    def _check_wifi_connected(self, device_id: str) -> bool:
        """WiFi 연결 상태 확인 (파이프 명령어 제거, Windows 호환)"""
        try:
            # 방법 1: dumpsys connectivity로 전체 네트워크 상태 확인
            result = self._adb_command(device_id, ['shell', 'dumpsys', 'connectivity'])
            if result.returncode == 0 and 'CONNECTED/CONNECTED' in result.stdout:
                return True

            # 방법 2: dumpsys wifi 전체 출력에서 확인
            result = self._adb_command(device_id, ['shell', 'dumpsys', 'wifi'])
            if result.returncode == 0:
                # mNetworkInfo 또는 Wi-Fi is 키워드 검색
                if 'mNetworkInfo' in result.stdout and 'CONNECTED' in result.stdout:
                    return True
                if 'Wi-Fi is enabled' in result.stdout or 'Wi-Fi is connected' in result.stdout:
                    return True

            # 방법 3: IP 주소 확인 (가장 확실한 방법)
            result = self._adb_command(device_id, ['shell', 'ip', 'addr', 'show', 'wlan0'])
            if result.returncode == 0 and 'inet ' in result.stdout:
                # inet으로 시작하는 줄이 있으면 IP 할당됨 = 연결됨
                return True

            return False

        except Exception as e:
            self.logger.debug(f"WiFi 상태 확인 실패 {device_id}: {e}")
            return False
    
    def _try_mobile_data(self, device_id: str) -> bool:
        """모바일 데이터 활성화 시도"""
        try:
            self.logger.info(f"[DEVICE] {device_id} 모바일 데이터 활성화 시도...")

            # 모바일 데이터 활성화
            self._adb_command(device_id, ['shell', 'svc', 'data', 'enable'])
            time.sleep(5)

            # 모바일 데이터 상태 확인 (파이프 제거)
            result = self._adb_command(device_id, ['shell', 'dumpsys', 'telephony.registry'])
            if result.returncode == 0 and ('CONNECTED' in result.stdout or 'mDataConnectionState=2' in result.stdout):
                return self._verify_internet_connection(device_id)

            return False
            
        except Exception as e:
            self.logger.debug(f"모바일 데이터 활성화 실패 {device_id}: {e}")
            return False
    
    def _verify_internet_connection(self, device_id: str) -> bool:
        """인터넷 연결 확인"""
        try:
            # Google DNS로 ping 테스트
            result = self._adb_command(device_id, ['shell', 'ping', '-c', '3', '-W', '5', '8.8.8.8'])
            if result.returncode == 0:
                self.logger.info(f"[OK] {device_id} 인터넷 연결 확인됨")
                return True

            # Cloudflare DNS로 재시도
            result = self._adb_command(device_id, ['shell', 'ping', '-c', '3', '-W', '5', '1.1.1.1'])
            if result.returncode == 0:
                self.logger.info(f"[OK] {device_id} 인터넷 연결 확인됨 (Cloudflare)")
                return True

            self.logger.warning(f"[WARNING] {device_id} 인터넷 연결 실패")
            return False
            
        except Exception as e:
            self.logger.debug(f"인터넷 연결 확인 실패 {device_id}: {e}")
            return False
    
    def _adb_command(self, device_id: str, command) -> subprocess.CompletedProcess:
        """ADB 명령어 실행 (개선됨: 리스트 또는 문자열 모두 지원)"""
        try:
            adb_path = self._get_adb_path()

            # 리스트로 전달된 경우 그대로 사용 (권장)
            if isinstance(command, list):
                full_command = [adb_path, '-s', device_id] + command
            # 문자열로 전달된 경우 shlex로 파싱 (하위 호환성)
            elif isinstance(command, str):
                full_command = [adb_path, '-s', device_id] + shlex.split(command)
            else:
                raise ValueError(f"command must be list or str, got {type(command)}")

            result = subprocess.run(
                full_command,
                capture_output=True,
                text=True,
                timeout=30
            )

            # 에러가 있으면 로그에 기록
            if result.returncode != 0 and result.stderr:
                self.logger.debug(f"ADB 명령 실행 오류 [{device_id}]: {result.stderr[:200]}")

            return result

        except Exception as e:
            self.logger.debug(f"ADB 명령어 실행 실패: {e}")
            return subprocess.CompletedProcess([], 1, "", str(e))
    
    def _get_adb_path(self) -> str:
        """ADB 경로 반환"""
        # Windows 환경에서 일반적인 ADB 경로들
        possible_paths = [
            r"C:\Program Files\Laixi\tools\platform-tools\adb.exe",
            r"C:\Android\platform-tools\adb.exe",
            r"C:\Users\{}\AppData\Local\Android\Sdk\platform-tools\adb.exe".format(Path.home().name),
            "adb"  # PATH에 있는 경우
        ]
        
        for path in possible_paths:
            if Path(path).exists() or path == "adb":
                return path
        
        raise FileNotFoundError("ADB not found")
    
    def create_wifi_setup_guide(self, device_ids: List[str]) -> str:
        """WiFi 설정 가이드 생성"""
        guide = f"""
[NETWORK] WiFi 연결 설정 가이드 ({len(device_ids)}대 디바이스)
{'='*60}

📋 자동 설정 시도 중...
   - 개방형 WiFi 자동 연결
   - 일반적인 WiFi 설정 시도
   - 모바일 데이터 활성화

[DEVICE] 수동 설정이 필요한 경우:
   1. 각 디바이스에서 설정 > WiFi 메뉴 열기
   2. 사용 가능한 WiFi 네트워크 선택
   3. 비밀번호 입력 (필요시)
   4. 연결 확인

🔧 ADB 명령어로 직접 설정:
   adb -s DEVICE_ID shell am start -a android.settings.WIFI_SETTINGS
   adb -s DEVICE_ID shell svc wifi enable
   adb -s DEVICE_ID shell svc data enable

📶 연결 확인:
   adb -s DEVICE_ID shell ping -c 3 8.8.8.8

[TIP] 연결 후 다음 명령어로 YouTube APK 설치:
   python youtube_apk_auto_installer.py
"""
        return guide


def setup_network_for_phoneboard(device_ids: List[str], logger: AppLogger) -> Dict[str, bool]:
    """폰보드용 네트워크 일괄 설정"""
    try:
        connector = WiFiAutoConnector(logger)
        return connector.setup_network_for_all_devices(device_ids)
        
    except Exception as e:
        logger.error(f"[FAIL] 폰보드 네트워크 설정 실패: {e}")
        return {}


if __name__ == "__main__":
    # 테스트 실행
    from adapters.app_logger import AppLogger
    from phoneboard_manager import PhoneBoardManager
    
    logger = AppLogger()
    phoneboard = PhoneBoardManager(logger)
    
    print("[NETWORK] WiFi 자동 연결 시스템 테스트")
    print("=" * 50)
    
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
    results = setup_network_for_phoneboard(test_devices, logger)
    
    success_count = sum(results.values())
    print(f"\n[STATS] 결과: {success_count}/{len(test_devices)}대 네트워크 연결 성공")
    
    for device_id, success in results.items():
        status = "[OK] 성공" if success else "[FAIL] 실패"
        print(f"   {device_id}: {status}")
    
    if success_count > 0:
        print("\n🎉 네트워크 연결 완료!")
        print("[TIP] 이제 YouTube APK 자동 설치가 가능합니다:")
        print("   python test_complete_auto_youtube.py")
    else:
        print("\n[WARNING] 수동 WiFi 설정이 필요합니다")
        
        connector = WiFiAutoConnector(logger)
        guide = connector.create_wifi_setup_guide(test_devices)
        print(guide)









