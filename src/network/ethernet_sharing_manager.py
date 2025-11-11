"""
이더넷 연결 공유 관리 시스템
PC 랜선 인터넷을 USB를 통해 16대 Android 디바이스와 공유
"""

from __future__ import annotations
import subprocess
import time
import re
import json
from typing import List, Dict, Optional, Tuple
from pathlib import Path

from adapters.app_logger import AppLogger


class EthernetSharingManager:
    """이더넷 연결 공유 관리"""
    
    def __init__(self, logger: AppLogger):
        self.logger = logger
        self.shared_devices = []
        
    def setup_ethernet_sharing_for_phoneboard(self, device_ids: List[str]) -> Dict[str, bool]:
        """폰보드용 이더넷 연결 공유 설정"""
        try:
            self.logger.info("🌐 PC 이더넷 연결 공유 시스템 시작...")
            self.logger.info(f"📡 랜선 인터넷을 {len(device_ids)}대 디바이스와 공유")
            
            # 1단계: PC 네트워크 연결 상태 확인
            if not self._check_pc_internet_connection():
                self.logger.error("❌ PC 인터넷 연결 없음")
                return {}
            
            # 2단계: USB 역방향 테더링 설정
            results = self._setup_usb_reverse_tethering(device_ids)
            
            # 3단계: 대체 방법 시도 (실패한 디바이스들)
            failed_devices = [device_id for device_id, success in results.items() if not success]
            if failed_devices:
                alternative_results = self._try_alternative_sharing_methods(failed_devices)
                results.update(alternative_results)
            
            # 4단계: 연결 검증
            verified_results = self._verify_all_internet_connections(device_ids, results)
            
            success_count = sum(verified_results.values())
            self.logger.info(f"📊 최종 인터넷 공유 결과: {success_count}/{len(device_ids)}대 성공")
            
            return verified_results
            
        except Exception as e:
            self.logger.error(f"❌ 이더넷 공유 설정 실패: {e}")
            return {}
    
    def _check_pc_internet_connection(self) -> bool:
        """PC 인터넷 연결 상태 확인"""
        try:
            self.logger.info("🔍 PC 인터넷 연결 상태 확인 중...")
            
            # ping으로 인터넷 연결 확인
            result = subprocess.run(
                ["ping", "-n", "3", "8.8.8.8"],
                capture_output=True, text=True, timeout=10
            )
            
            if result.returncode == 0:
                self.logger.info("✅ PC 인터넷 연결 정상")
                return True
            else:
                self.logger.error("❌ PC 인터넷 연결 실패")
                return False
                
        except Exception as e:
            self.logger.error(f"PC 인터넷 확인 오류: {e}")
            return False
    
    def _setup_usb_reverse_tethering(self, device_ids: List[str]) -> Dict[str, bool]:
        """USB 역방향 테더링 설정"""
        try:
            self.logger.info("🔌 USB 역방향 테더링 설정 중...")
            
            results = {}
            
            for i, device_id in enumerate(device_ids, 1):
                self.logger.info(f"📱 [{i}/{len(device_ids)}] {device_id} USB 테더링 설정...")
                
                if self._setup_device_usb_tethering(device_id):
                    results[device_id] = True
                    self.logger.info(f"✅ [{i}/{len(device_ids)}] {device_id} USB 테더링 성공")
                else:
                    results[device_id] = False
                    self.logger.warning(f"⚠️ [{i}/{len(device_ids)}] {device_id} USB 테더링 실패")
                
                time.sleep(1)  # 디바이스 간 설정 간격
            
            return results
            
        except Exception as e:
            self.logger.error(f"USB 테더링 설정 실패: {e}")
            return {}
    
    def _setup_device_usb_tethering(self, device_id: str) -> bool:
        """개별 디바이스 USB 테더링 설정"""
        try:
            # 방법 1: ADB로 USB 테더링 활성화
            self.logger.debug(f"{device_id} USB 테더링 활성화 시도...")
            
            # USB 테더링 설정 화면 열기
            self._adb_command(device_id, "shell am start -a android.settings.TETHER_SETTINGS")
            time.sleep(2)
            
            # USB 테더링 활성화 (Android 버전별 다른 방법들)
            tethering_commands = [
                "shell svc usb setFunctions rndis",  # 방법 1
                "shell service call connectivity 33 i32 0 i32 1",  # 방법 2
                "shell settings put global tether_dun_required 0",  # 방법 3
            ]
            
            for cmd in tethering_commands:
                result = self._adb_command(device_id, cmd)
                if result.returncode == 0:
                    time.sleep(3)
                    
                    # 테더링 상태 확인
                    if self._check_device_tethering_status(device_id):
                        return True
            
            # 방법 2: 네트워크 설정을 통한 자동 설정
            return self._setup_device_network_sharing(device_id)
            
        except Exception as e:
            self.logger.debug(f"디바이스 {device_id} USB 테더링 설정 오류: {e}")
            return False
    
    def _check_device_tethering_status(self, device_id: str) -> bool:
        """디바이스 테더링 상태 확인"""
        try:
            # USB 인터페이스 확인
            result = self._adb_command(device_id, "shell ip addr show")
            
            if result.returncode == 0:
                # USB 네트워크 인터페이스 확인 (rndis, usb 등)
                if any(interface in result.stdout.lower() for interface in ['rndis', 'usb0', 'usb1']):
                    return True
            
            # 네트워크 연결 상태 확인
            ping_result = self._adb_command(device_id, "shell ping -c 2 -W 3 8.8.8.8")
            return ping_result.returncode == 0
            
        except Exception as e:
            self.logger.debug(f"테더링 상태 확인 오류 {device_id}: {e}")
            return False
    
    def _setup_device_network_sharing(self, device_id: str) -> bool:
        """디바이스 네트워크 공유 설정"""
        try:
            self.logger.debug(f"{device_id} 네트워크 공유 설정 시도...")
            
            # 개발자 옵션에서 USB 설정 변경
            commands = [
                "shell settings put global usb_mass_storage_enabled 1",
                "shell settings put global adb_enabled 1",
                "shell settings put system usb_mass_storage_enabled 1",
            ]
            
            for cmd in commands:
                self._adb_command(device_id, cmd)
            
            time.sleep(2)
            
            # USB 연결 모드 변경
            self._adb_command(device_id, "shell am start -a android.settings.APPLICATION_DEVELOPMENT_SETTINGS")
            
            return self._check_device_tethering_status(device_id)
            
        except Exception as e:
            self.logger.debug(f"네트워크 공유 설정 오류 {device_id}: {e}")
            return False
    
    def _try_alternative_sharing_methods(self, device_ids: List[str]) -> Dict[str, bool]:
        """대체 인터넷 공유 방법들"""
        try:
            self.logger.info("🔄 대체 인터넷 공유 방법 시도 중...")
            
            results = {}
            
            # 방법 1: ADB 포트 포워딩을 통한 프록시
            proxy_results = self._setup_adb_proxy_sharing(device_ids)
            
            # 방법 2: 가상 네트워크 어댑터 생성
            virtual_results = self._setup_virtual_network_adapter(device_ids)
            
            # 결과 통합
            for device_id in device_ids:
                results[device_id] = proxy_results.get(device_id, False) or virtual_results.get(device_id, False)
            
            return results
            
        except Exception as e:
            self.logger.error(f"대체 공유 방법 실패: {e}")
            return {}
    
    def _setup_adb_proxy_sharing(self, device_ids: List[str]) -> Dict[str, bool]:
        """ADB 포트 포워딩을 통한 프록시 공유"""
        try:
            self.logger.info("🔗 ADB 프록시 공유 설정 중...")
            
            results = {}
            
            for device_id in device_ids:
                # HTTP 프록시 포트 포워딩 설정
                proxy_port = 8888
                
                # 포트 포워딩 설정
                forward_result = self._adb_command(
                    device_id, 
                    f"forward tcp:{proxy_port} tcp:{proxy_port}"
                )
                
                if forward_result.returncode == 0:
                    # 디바이스에서 프록시 설정
                    proxy_result = self._adb_command(
                        device_id,
                        f"shell settings put global http_proxy 127.0.0.1:{proxy_port}"
                    )
                    
                    if proxy_result.returncode == 0:
                        time.sleep(2)
                        results[device_id] = self._verify_device_internet(device_id)
                    else:
                        results[device_id] = False
                else:
                    results[device_id] = False
            
            return results
            
        except Exception as e:
            self.logger.debug(f"ADB 프록시 공유 실패: {e}")
            return {}
    
    def _setup_virtual_network_adapter(self, device_ids: List[str]) -> Dict[str, bool]:
        """가상 네트워크 어댑터를 통한 공유"""
        try:
            self.logger.info("🌐 가상 네트워크 어댑터 설정 중...")
            
            # Windows ICS (Internet Connection Sharing) 활성화
            self._enable_windows_ics()
            
            results = {}
            
            for device_id in device_ids:
                # 디바이스 네트워크 재설정
                reset_commands = [
                    "shell settings put global airplane_mode_on 1",
                    "shell am broadcast -a android.intent.action.AIRPLANE_MODE --ez state true",
                ]
                
                for cmd in reset_commands:
                    self._adb_command(device_id, cmd)
                
                time.sleep(2)
                
                # 네트워크 재활성화
                restore_commands = [
                    "shell settings put global airplane_mode_on 0",
                    "shell am broadcast -a android.intent.action.AIRPLANE_MODE --ez state false",
                ]
                
                for cmd in restore_commands:
                    self._adb_command(device_id, cmd)
                
                time.sleep(5)
                
                results[device_id] = self._verify_device_internet(device_id)
            
            return results
            
        except Exception as e:
            self.logger.debug(f"가상 네트워크 어댑터 설정 실패: {e}")
            return {}
    
    def _enable_windows_ics(self):
        """Windows 인터넷 연결 공유 활성화"""
        try:
            # PowerShell로 ICS 활성화
            ps_script = '''
            $adapters = Get-NetAdapter | Where-Object {$_.Status -eq "Up"}
            foreach ($adapter in $adapters) {
                if ($adapter.Name -like "*이더넷*" -or $adapter.Name -like "*Ethernet*") {
                    Enable-NetAdapterBinding -Name $adapter.Name -ComponentID ms_server
                    Write-Host "ICS 활성화: $($adapter.Name)"
                }
            }
            '''
            
            subprocess.run(
                ["powershell", "-Command", ps_script],
                capture_output=True, text=True, shell=True
            )
            
        except Exception as e:
            self.logger.debug(f"Windows ICS 활성화 실패: {e}")
    
    def _verify_all_internet_connections(self, device_ids: List[str], initial_results: Dict[str, bool]) -> Dict[str, bool]:
        """모든 디바이스 인터넷 연결 최종 검증"""
        try:
            self.logger.info("🔍 모든 디바이스 인터넷 연결 최종 검증 중...")
            
            final_results = {}
            
            for device_id in device_ids:
                if self._verify_device_internet(device_id):
                    final_results[device_id] = True
                else:
                    final_results[device_id] = False
            
            return final_results
            
        except Exception as e:
            self.logger.error(f"인터넷 연결 검증 실패: {e}")
            return initial_results
    
    def _verify_device_internet(self, device_id: str) -> bool:
        """디바이스 인터넷 연결 확인"""
        try:
            # 여러 서버로 ping 테스트
            test_servers = ["8.8.8.8", "1.1.1.1", "208.67.222.222"]
            
            for server in test_servers:
                result = self._adb_command(device_id, f"shell ping -c 2 -W 3 {server}")
                if result.returncode == 0:
                    self.logger.debug(f"✅ {device_id} 인터넷 연결 확인 ({server})")
                    return True
            
            return False
            
        except Exception as e:
            self.logger.debug(f"디바이스 {device_id} 인터넷 확인 오류: {e}")
            return False
    
    def _adb_command(self, device_id: str, command: str) -> subprocess.CompletedProcess:
        """ADB 명령어 실행"""
        try:
            adb_path = self._get_adb_path()
            full_command = [adb_path, '-s', device_id] + command.split()
            
            return subprocess.run(
                full_command,
                capture_output=True,
                text=True,
                timeout=30
            )
            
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
    
    def create_ethernet_sharing_guide(self, device_ids: List[str]) -> str:
        """이더넷 공유 설정 가이드 생성"""
        guide = f"""
🌐 PC 랜선 인터넷 공유 가이드 ({len(device_ids)}대 디바이스)
{'='*70}

🔥 자동 설정 진행 중:
   1. PC 이더넷 연결 상태 확인
   2. USB 역방향 테더링 설정
   3. 16대 디바이스 인터넷 공유
   4. 연결 상태 실시간 검증

📱 수동 설정이 필요한 경우:
   각 디바이스에서 다음 단계 진행:
   1. 설정 > 네트워크 및 인터넷 > 테더링 및 포터블 핫스팟
   2. "USB 테더링" 활성화
   3. PC와 USB 연결 확인
   4. 인터넷 연결 테스트

🔧 PC에서 추가 설정:
   1. 제어판 > 네트워크 및 공유 센터
   2. 어댑터 설정 변경
   3. 이더넷 연결 우클릭 > 속성
   4. 공유 탭 > "다른 네트워크 사용자가 이 컴퓨터의 인터넷 연결을 통해 연결할 수 있도록 허용" 체크

💡 연결 확인:
   adb -s DEVICE_ID shell ping -c 3 8.8.8.8

🚀 연결 완료 후:
   python test_complete_auto_youtube.py
"""
        return guide


def setup_phoneboard_ethernet_sharing(device_ids: List[str], logger: AppLogger) -> Dict[str, bool]:
    """폰보드용 이더넷 연결 공유"""
    try:
        manager = EthernetSharingManager(logger)
        return manager.setup_ethernet_sharing_for_phoneboard(device_ids)
        
    except Exception as e:
        logger.error(f"❌ 폰보드 이더넷 공유 실패: {e}")
        return {}


if __name__ == "__main__":
    # 테스트 실행
    from adapters.app_logger import AppLogger
    from phoneboard_manager import PhoneBoardManager
    
    logger = AppLogger()
    phoneboard = PhoneBoardManager(logger)
    
    print("🌐 PC 랜선 인터넷 공유 시스템 테스트")
    print("=" * 60)
    
    # 연결된 디바이스 확인
    devices = phoneboard.scan_devices()
    if not devices:
        print("❌ 연결된 디바이스가 없습니다!")
        exit(1)
    
    print(f"📱 {len(devices)}대 디바이스 발견")
    
    # 처음 3대로 테스트
    test_devices = devices[:3]
    print(f"🧪 테스트 대상: {test_devices}")
    
    # 이더넷 공유 시도
    manager = EthernetSharingManager(logger)
    
    try:
        results = manager.setup_ethernet_sharing_for_phoneboard(test_devices)
        
        success_count = sum(results.values())
        print(f"\n📊 결과: {success_count}/{len(test_devices)}대 인터넷 공유 성공")
        
        for device_id, success in results.items():
            status = "✅ 성공" if success else "❌ 실패"
            print(f"   {device_id}: {status}")
        
        if success_count > 0:
            print("\n🎉 인터넷 공유 완료!")
            print("💡 이제 YouTube APK 자동 다운로드가 가능합니다:")
            print("   python test_complete_auto_youtube.py")
        else:
            print("\n📋 이더넷 공유 설정 가이드:")
            guide = manager.create_ethernet_sharing_guide(test_devices)
            print(guide)
    
    except Exception as e:
        print(f"❌ 테스트 실행 오류: {e}")
        
        # 가이드 제공
        manager = EthernetSharingManager(logger)
        guide = manager.create_ethernet_sharing_guide(test_devices)
        print(guide)









