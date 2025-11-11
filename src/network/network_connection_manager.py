"""
실제 작동하는 네트워크 연결 관리 시스템
PC WiFi 핫스팟 생성 + 16대 디바이스 자동 연결
"""

from __future__ import annotations
import subprocess
import time
import re
import json
from typing import List, Dict, Optional, Tuple
from pathlib import Path

from adapters.app_logger import AppLogger


class NetworkConnectionManager:
    """실제 작동하는 네트워크 연결 관리"""
    
    def __init__(self, logger: AppLogger):
        self.logger = logger
        self.hotspot_name = "PhoneBoard_WiFi"
        self.hotspot_password = "phoneboard2024"
        self.hotspot_created = False
        
    def setup_network_for_phoneboard(self, device_ids: List[str]) -> Dict[str, bool]:
        """폰보드용 완전 네트워크 연결 설정 (우선순위 개선)"""
        try:
            self.logger.info("[NETWORK] 폰보드 네트워크 연결 시스템 시작...")

            # 우선순위 1: USB 역방향 테더링 시도 (가장 안정적)
            self.logger.info("[PRIORITY 1] USB 역방향 테더링 시도 중...")
            usb_results = self._try_usb_tethering(device_ids)
            success_count = sum(usb_results.values())

            if success_count == len(device_ids):
                self.logger.info(f"[SUCCESS] USB 테더링으로 모든 디바이스 연결 완료: {success_count}/{len(device_ids)}대")
                return usb_results
            elif success_count > 0:
                self.logger.info(f"[PARTIAL] USB 테더링으로 {success_count}/{len(device_ids)}대 연결")

            # 우선순위 2: 기존 WiFi 네트워크 확인 및 재사용
            self.logger.info("[PRIORITY 2] 기존 WiFi 연결 확인 중...")
            existing_wifi_results = self._check_existing_wifi_connections(device_ids, usb_results)
            combined_results = {**usb_results, **existing_wifi_results}
            success_count = sum(combined_results.values())

            if success_count == len(device_ids):
                self.logger.info(f"[SUCCESS] 모든 디바이스 연결 완료: {success_count}/{len(device_ids)}대")
                return combined_results

            # 우선순위 3: PC WiFi 핫스팟 생성 및 연결
            self.logger.info("[PRIORITY 3] PC WiFi 핫스팟 생성 시도 중...")
            if self._create_pc_hotspot():
                hotspot_results = self._connect_all_devices_to_hotspot(device_ids)
                final_results = {**combined_results, **hotspot_results}
                final_success = sum(final_results.values())
                self.logger.info(f"[STATS] 최종 네트워크 연결 결과: {final_success}/{len(device_ids)}대 성공")
                return final_results
            else:
                self.logger.warning("[WARNING] PC WiFi 핫스팟 생성 실패 - 대체 방법 시도")

            # 우선순위 4: 외부 WiFi 네트워크 검색 및 연결
            self.logger.info("[PRIORITY 4] 외부 WiFi 네트워크 검색 중...")
            external_wifi_results = self._try_existing_wifi_networks(device_ids)
            final_results = {**combined_results, **external_wifi_results}

            success_count = sum(final_results.values())
            self.logger.info(f"[STATS] 최종 네트워크 연결 결과: {success_count}/{len(device_ids)}대 성공")

            return final_results
            
        except Exception as e:
            self.logger.error(f"[FAIL] 폰보드 네트워크 설정 실패: {e}")
            return {}
    
    def _create_pc_hotspot(self) -> bool:
        """PC에서 WiFi 핫스팟 생성"""
        try:
            self.logger.info("📡 PC WiFi 핫스팟 생성 중...")
            
            # 기존 핫스팟 중지
            self._stop_pc_hotspot()
            
            # 핫스팟 프로필 생성
            profile_cmd = [
                "netsh", "wlan", "set", "hostednetwork", 
                f"ssid={self.hotspot_name}", 
                f"key={self.hotspot_password}"
            ]
            
            result = subprocess.run(profile_cmd, capture_output=True, text=True, shell=True)
            if result.returncode != 0:
                self.logger.error(f"핫스팟 프로필 생성 실패: {result.stderr}")
                return False
            
            # 핫스팟 시작
            start_cmd = ["netsh", "wlan", "start", "hostednetwork"]
            result = subprocess.run(start_cmd, capture_output=True, text=True, shell=True)
            
            if result.returncode == 0:
                self.logger.info(f"[OK] PC WiFi 핫스팟 생성 완료: {self.hotspot_name}")
                self.hotspot_created = True
                
                # 인터넷 연결 공유 설정
                self._enable_internet_sharing()
                return True
            else:
                self.logger.error(f"핫스팟 시작 실패: {result.stderr}")
                return False
                
        except Exception as e:
            self.logger.error(f"PC 핫스팟 생성 오류: {e}")
            return False
    
    def _enable_internet_sharing(self):
        """인터넷 연결 공유 활성화"""
        try:
            self.logger.info("🔗 인터넷 연결 공유 설정 중...")
            
            # PowerShell로 인터넷 공유 설정
            ps_script = f'''
            $adapter = Get-NetAdapter | Where-Object {{$_.Name -like "*Wi-Fi*" -or $_.Name -like "*이더넷*"}} | Select-Object -First 1
            if ($adapter) {{
                Enable-NetAdapterBinding -Name $adapter.Name -ComponentID ms_server
                Write-Host "인터넷 공유 활성화: $($adapter.Name)"
            }}
            '''
            
            result = subprocess.run(
                ["powershell", "-Command", ps_script],
                capture_output=True, text=True, shell=True
            )
            
            if result.returncode == 0:
                self.logger.info("[OK] 인터넷 연결 공유 활성화 완료")
            else:
                self.logger.warning("[WARNING] 인터넷 공유 설정 실패 - 수동 설정 필요")
                
        except Exception as e:
            self.logger.warning(f"인터넷 공유 설정 오류: {e}")
    
    def _connect_all_devices_to_hotspot(self, device_ids: List[str]) -> Dict[str, bool]:
        """모든 디바이스를 PC 핫스팟에 연결"""
        try:
            self.logger.info(f"[DEVICE] {len(device_ids)}대 디바이스를 핫스팟에 연결 중...")
            
            results = {}
            
            # 모든 디바이스에서 WiFi 활성화
            self._enable_wifi_on_all_devices(device_ids)
            
            # 각 디바이스별 연결 시도
            for i, device_id in enumerate(device_ids, 1):
                self.logger.info(f"📶 [{i}/{len(device_ids)}] {device_id} 핫스팟 연결 중...")
                
                if self._connect_device_to_hotspot(device_id):
                    results[device_id] = True
                    self.logger.info(f"[OK] [{i}/{len(device_ids)}] {device_id} 연결 성공")
                else:
                    results[device_id] = False
                    self.logger.warning(f"[WARNING] [{i}/{len(device_ids)}] {device_id} 연결 실패")
                
                time.sleep(2)  # 디바이스 간 연결 간격
            
            return results
            
        except Exception as e:
            self.logger.error(f"디바이스 핫스팟 연결 실패: {e}")
            return {}
    
    def _enable_wifi_on_all_devices(self, device_ids: List[str]):
        """모든 디바이스에서 WiFi 활성화"""
        try:
            self.logger.info("📡 모든 디바이스 WiFi 활성화 중...")

            for device_id in device_ids:
                # WiFi 활성화
                self._adb_command(device_id, ['shell', 'svc', 'wifi', 'enable'])

                # WiFi 설정 화면 열기 (사용자 확인용)
                self._adb_command(device_id, ['shell', 'am', 'start', '-a', 'android.settings.WIFI_SETTINGS'])

            time.sleep(5)  # WiFi 활성화 대기
            
        except Exception as e:
            self.logger.warning(f"WiFi 활성화 오류: {e}")
    
    def _connect_device_to_hotspot(self, device_id: str) -> bool:
        """개별 디바이스를 핫스팟에 연결"""
        try:
            # 방법 1: ADB 명령어로 직접 연결 (리스트 방식)
            connect_cmd = ['shell', 'cmd', 'wifi', 'connect-network', self.hotspot_name, 'wpa2', self.hotspot_password]
            result = self._adb_command(device_id, connect_cmd)

            if result.returncode == 0:
                time.sleep(8)  # 연결 대기
                return self._verify_device_connection(device_id)

            # 방법 2: WiFi 설정을 통한 수동 연결 가이드
            self.logger.info(f"[DEVICE] {device_id} 수동 연결 필요 - WiFi 설정 화면 열림")
            self._adb_command(device_id, ['shell', 'am', 'start', '-a', 'android.settings.WIFI_SETTINGS'])
            
            # 10초 대기 후 연결 상태 확인
            time.sleep(10)
            return self._verify_device_connection(device_id)
            
        except Exception as e:
            self.logger.debug(f"디바이스 {device_id} 핫스팟 연결 오류: {e}")
            return False
    
    def _verify_device_connection(self, device_id: str) -> bool:
        """디바이스 네트워크 연결 확인 (파이프 명령어 제거, Windows 호환)"""
        try:
            # WiFi 연결 상태 확인 (여러 방법 사용)
            wifi_connected = False

            # 방법 1: dumpsys connectivity
            conn_result = self._adb_command(device_id, ['shell', 'dumpsys', 'connectivity'])
            if conn_result.returncode == 0 and 'CONNECTED/CONNECTED' in conn_result.stdout:
                wifi_connected = True

            # 방법 2: dumpsys wifi 전체 출력
            if not wifi_connected:
                wifi_result = self._adb_command(device_id, ['shell', 'dumpsys', 'wifi'])
                wifi_connected = wifi_result.returncode == 0 and 'mNetworkInfo' in wifi_result.stdout and 'CONNECTED' in wifi_result.stdout

            # 방법 3: IP 주소 확인
            if not wifi_connected:
                ip_result = self._adb_command(device_id, ['shell', 'ip', 'addr', 'show', 'wlan0'])
                wifi_connected = ip_result.returncode == 0 and 'inet ' in ip_result.stdout

            if wifi_connected:
                # 인터넷 연결 확인
                ping_result = self._adb_command(device_id, ['shell', 'ping', '-c', '2', '-W', '3', '8.8.8.8'])
                internet_ok = ping_result.returncode == 0
                
                if internet_ok:
                    self.logger.debug(f"[OK] {device_id} 네트워크 연결 및 인터넷 접근 확인")
                    return True
                else:
                    self.logger.debug(f"[WARNING] {device_id} WiFi 연결됨, 인터넷 접근 실패")
                    return False
            
            return False
            
        except Exception as e:
            self.logger.debug(f"디바이스 {device_id} 연결 확인 오류: {e}")
            return False
    
    def _check_existing_wifi_connections(self, device_ids: List[str], already_connected: Dict[str, bool]) -> Dict[str, bool]:
        """기존 WiFi 연결 상태 확인 (이미 연결된 경우 재사용)"""
        try:
            self.logger.info("📡 기존 WiFi 연결 상태 확인 중...")

            results = {}

            for device_id in device_ids:
                # 이미 USB 테더링으로 연결된 경우 스킵
                if already_connected.get(device_id, False):
                    continue

                # WiFi 연결 상태 확인
                if self._verify_device_connection(device_id):
                    results[device_id] = True
                    self.logger.info(f"[OK] {device_id} 이미 WiFi에 연결되어 있음")
                else:
                    results[device_id] = False

            return results

        except Exception as e:
            self.logger.error(f"기존 WiFi 확인 실패: {e}")
            return {}

    def _verify_all_connections(self, device_ids: List[str], initial_results: Dict[str, bool]) -> Dict[str, bool]:
        """모든 디바이스 연결 상태 최종 검증"""
        try:
            self.logger.info("[SEARCH] 모든 디바이스 네트워크 연결 최종 검증 중...")

            final_results = {}

            for device_id in device_ids:
                if self._verify_device_connection(device_id):
                    final_results[device_id] = True
                else:
                    final_results[device_id] = False

            return final_results

        except Exception as e:
            self.logger.error(f"연결 검증 실패: {e}")
            return initial_results
    
    def _try_alternative_methods(self, device_ids: List[str]) -> Dict[str, bool]:
        """대체 네트워크 연결 방법들"""
        try:
            self.logger.info("[RETRY] 대체 네트워크 연결 방법 시도 중...")
            
            results = {}
            
            # 방법 1: USB 테더링 시도
            usb_results = self._try_usb_tethering(device_ids)
            
            # 방법 2: 기존 WiFi 네트워크 검색 및 연결
            wifi_results = self._try_existing_wifi_networks(device_ids)
            
            # 결과 통합
            for device_id in device_ids:
                results[device_id] = usb_results.get(device_id, False) or wifi_results.get(device_id, False)
            
            return results
            
        except Exception as e:
            self.logger.error(f"대체 연결 방법 실패: {e}")
            return {device_id: False for device_id in device_ids}
    
    def _try_usb_tethering(self, device_ids: List[str]) -> Dict[str, bool]:
        """USB 테더링을 통한 네트워크 연결"""
        try:
            self.logger.info("🔌 USB 테더링 시도 중...")

            results = {}

            for device_id in device_ids:
                # USB 테더링 활성화
                result = self._adb_command(device_id, ['shell', 'svc', 'usb', 'setFunctions', 'rndis'])
                
                if result.returncode == 0:
                    time.sleep(3)
                    # 연결 확인
                    if self._verify_device_connection(device_id):
                        results[device_id] = True
                        continue
                
                results[device_id] = False
            
            return results
            
        except Exception as e:
            self.logger.debug(f"USB 테더링 실패: {e}")
            return {}
    
    def _try_existing_wifi_networks(self, device_ids: List[str]) -> Dict[str, bool]:
        """기존 WiFi 네트워크 검색 및 연결"""
        try:
            self.logger.info("📡 기존 WiFi 네트워크 검색 중...")
            
            results = {}
            
            # 일반적인 개방형 WiFi 이름들
            common_open_networks = [
                "AndroidAP", "WIFI", "WiFi", "Guest", "Public", "Free", 
                "Internet", "OpenWiFi", "FreeWiFi", "Hotspot"
            ]
            
            for device_id in device_ids:
                connected = False

                # WiFi 스캔
                self._adb_command(device_id, ['shell', 'cmd', 'wifi', 'start-scan'])
                time.sleep(5)

                # 스캔 결과 확인
                scan_result = self._adb_command(device_id, ['shell', 'cmd', 'wifi', 'list-scan-results'])
                
                if scan_result.returncode == 0:
                    # 개방형 네트워크 찾기
                    for network_name in common_open_networks:
                        if network_name in scan_result.stdout:
                            # 연결 시도 (리스트 방식)
                            connect_cmd = ['shell', 'cmd', 'wifi', 'connect-network', network_name, 'open']
                            connect_result = self._adb_command(device_id, connect_cmd)
                            
                            if connect_result.returncode == 0:
                                time.sleep(8)
                                if self._verify_device_connection(device_id):
                                    connected = True
                                    break
                
                results[device_id] = connected
            
            return results
            
        except Exception as e:
            self.logger.debug(f"기존 WiFi 연결 실패: {e}")
            return {}
    
    def _stop_pc_hotspot(self):
        """PC WiFi 핫스팟 중지"""
        try:
            subprocess.run(
                ["netsh", "wlan", "stop", "hostednetwork"],
                capture_output=True, text=True, shell=True
            )
        except:
            pass
    
    def _adb_command(self, device_id: str, command) -> subprocess.CompletedProcess:
        """ADB 명령어 실행 (리스트 또는 문자열 지원)"""
        try:
            adb_path = self._get_adb_path()

            # 리스트로 전달된 경우 그대로 사용
            if isinstance(command, list):
                full_command = [adb_path, '-s', device_id] + command
            # 문자열로 전달된 경우 split (하위 호환성)
            elif isinstance(command, str):
                full_command = [adb_path, '-s', device_id] + command.split()
            else:
                raise ValueError(f"command must be list or str, got {type(command)}")

            result = subprocess.run(
                full_command,
                capture_output=True,
                text=True,
                timeout=30
            )

            # 에러 로깅
            if result.returncode != 0 and result.stderr:
                self.logger.debug(f"ADB 명령 오류 [{device_id}]: {result.stderr[:200]}")

            return result

        except Exception as e:
            self.logger.debug(f"ADB 명령어 실행 실패: {e}")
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
    
    def create_network_setup_guide(self, device_ids: List[str]) -> str:
        """네트워크 설정 완전 가이드 생성"""
        guide = f"""
[NETWORK] 폰보드 네트워크 연결 완전 가이드 ({len(device_ids)}대 디바이스)
{'='*70}

🔥 자동 설정 진행 중:
   1. PC WiFi 핫스팟 생성: {self.hotspot_name}
   2. 16대 디바이스 자동 연결 시도
   3. 인터넷 연결 공유 활성화
   4. 연결 상태 실시간 검증

[DEVICE] 수동 설정이 필요한 경우:
   각 디바이스에서 다음 단계 진행:
   1. 설정 > WiFi 메뉴 열기 (자동으로 열림)
   2. "{self.hotspot_name}" 네트워크 선택
   3. 비밀번호 입력: {self.hotspot_password}
   4. 연결 확인

🔧 문제 해결:
   PC 핫스팟이 보이지 않는 경우:
   1. Windows 설정 > 네트워크 및 인터넷 > 모바일 핫스팟
   2. 모바일 핫스팟 활성화
   3. 네트워크 이름: {self.hotspot_name}
   4. 네트워크 암호: {self.hotspot_password}

[TIP] 연결 확인:
   adb -s DEVICE_ID shell ping -c 3 8.8.8.8

[START] 연결 완료 후:
   python test_complete_auto_youtube.py
"""
        return guide
    
    def cleanup(self):
        """정리 작업"""
        try:
            if self.hotspot_created:
                self._stop_pc_hotspot()
                self.logger.info("🧹 PC WiFi 핫스팟 정리 완료")
        except:
            pass


def setup_phoneboard_network(device_ids: List[str], logger: AppLogger) -> Dict[str, bool]:
    """폰보드용 네트워크 완전 설정"""
    try:
        manager = NetworkConnectionManager(logger)
        return manager.setup_network_for_phoneboard(device_ids)
        
    except Exception as e:
        logger.error(f"[FAIL] 폰보드 네트워크 설정 실패: {e}")
        return {}


if __name__ == "__main__":
    # 테스트 실행
    from adapters.app_logger import AppLogger
    from phoneboard_manager import PhoneBoardManager
    
    logger = AppLogger()
    phoneboard = PhoneBoardManager(logger)
    
    print("[NETWORK] 실제 작동하는 네트워크 연결 시스템 테스트")
    print("=" * 60)
    
    # 연결된 디바이스 확인
    devices = phoneboard.scan_devices()
    if not devices:
        print("[FAIL] 연결된 디바이스가 없습니다!")
        exit(1)
    
    print(f"[DEVICE] {len(devices)}대 디바이스 발견")
    
    # 처음 3대로 테스트
    test_devices = devices[:3]
    print(f"[TEST] 테스트 대상: {test_devices}")
    
    # 실제 네트워크 연결 시도
    manager = NetworkConnectionManager(logger)
    
    try:
        results = manager.setup_network_for_phoneboard(test_devices)
        
        success_count = sum(results.values())
        print(f"\n[STATS] 결과: {success_count}/{len(test_devices)}대 네트워크 연결 성공")
        
        for device_id, success in results.items():
            status = "[OK] 성공" if success else "[FAIL] 실패"
            print(f"   {device_id}: {status}")
        
        if success_count > 0:
            print("\n🎉 네트워크 연결 완료!")
            print("[TIP] 이제 YouTube APK 자동 다운로드가 가능합니다:")
            print("   python test_complete_auto_youtube.py")
        else:
            print("\n📋 네트워크 설정 가이드:")
            guide = manager.create_network_setup_guide(test_devices)
            print(guide)
    
    finally:
        # 정리 작업
        manager.cleanup()
