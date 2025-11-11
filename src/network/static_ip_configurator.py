"""
PhoneBoard 디바이스용 고정 IP 설정 도구
사용자가 직접 IP 주소를 지정하고 16대 디바이스에 적용
"""

import subprocess
import time
import json
from pathlib import Path
from typing import List, Dict, Tuple, Optional

from adapters.app_logger import AppLogger
from phoneboard_manager import PhoneBoardManager


class StaticIPConfigurator:
    """고정 IP 설정 도구"""
    
    def __init__(self, logger: AppLogger):
        self.logger = logger
        self.config_file = Path("./config/static_ip_config.json")
        self.config_file.parent.mkdir(exist_ok=True)
        
    def show_current_network_status(self, device_ids: List[str]) -> Dict[str, Dict]:
        """현재 네트워크 상태 표시"""
        
        self.logger.info(f"📡 {len(device_ids)}대 디바이스 현재 네트워크 상태 확인")
        self.logger.info("=" * 60)
        
        network_status = {}
        
        for i, device_id in enumerate(device_ids, 1):
            try:
                device_info = self._get_device_network_info(device_id)
                network_status[device_id] = device_info
                
                self.logger.info(f"📱 [{i}/{len(device_ids)}] {device_id}")
                self.logger.info(f"   🌐 IP 주소: {device_info.get('ip_address', 'Unknown')}")
                self.logger.info(f"   🚪 게이트웨이: {device_info.get('gateway', 'Unknown')}")
                self.logger.info(f"   📡 WiFi 상태: {device_info.get('wifi_status', 'Unknown')}")
                self.logger.info(f"   📶 신호 강도: {device_info.get('signal_strength', 'Unknown')}")
                
            except Exception as e:
                self.logger.warning(f"⚠️ [{i}/{len(device_ids)}] {device_id} 네트워크 정보 조회 실패: {e}")
                network_status[device_id] = {'error': str(e)}
        
        return network_status
    
    def _get_device_network_info(self, device_id: str) -> Dict[str, str]:
        """디바이스 네트워크 정보 수집"""
        info = {}
        
        try:
            # IP 주소 확인
            ip_result = self._adb_command(device_id, "shell ip addr show wlan0")
            if ip_result.returncode == 0:
                # inet 주소 추출
                for line in ip_result.stdout.split('\n'):
                    if 'inet ' in line and not '127.0.0.1' in line:
                        ip_info = line.strip().split()
                        for part in ip_info:
                            if '/' in part and not 'ff:' in part:
                                info['ip_address'] = part.split('/')[0]
                                break
            
            # 게이트웨이 확인
            route_result = self._adb_command(device_id, "shell ip route show default")
            if route_result.returncode == 0:
                for line in route_result.stdout.split('\n'):
                    if 'default via' in line:
                        parts = line.split()
                        if 'via' in parts:
                            via_index = parts.index('via')
                            if via_index + 1 < len(parts):
                                info['gateway'] = parts[via_index + 1]
                        break
            
            # WiFi 상태 확인
            wifi_result = self._adb_command(device_id, "shell dumpsys wifi | grep 'mNetworkInfo'")
            if wifi_result.returncode == 0:
                if 'CONNECTED' in wifi_result.stdout:
                    info['wifi_status'] = 'Connected'
                else:
                    info['wifi_status'] = 'Disconnected'
            
            # WiFi 신호 강도
            signal_result = self._adb_command(device_id, "shell dumpsys wifi | grep 'RSSI'")
            if signal_result.returncode == 0:
                for line in signal_result.stdout.split('\n'):
                    if 'RSSI:' in line:
                        try:
                            rssi = line.split('RSSI:')[1].split()[0]
                            info['signal_strength'] = f"{rssi} dBm"
                        except:
                            pass
                        break
            
        except Exception as e:
            self.logger.debug(f"네트워크 정보 수집 오류 {device_id}: {e}")
        
        return info
    
    def configure_static_ips_interactive(self, device_ids: List[str]) -> Dict[str, bool]:
        """대화형 고정 IP 설정"""
        
        print("\n🌐 PhoneBoard 고정 IP 설정 마법사")
        print("=" * 60)
        
        # 현재 네트워크 상태 표시
        current_status = self.show_current_network_status(device_ids)
        
        print(f"\n📋 설정할 디바이스: {len(device_ids)}대")
        print("💡 고정 IP 설정 방식을 선택하세요:")
        print("   [1] 자동 순차 할당 (권장)")
        print("   [2] 개별 수동 지정")
        print("   [3] 설정 파일 불러오기")
        
        choice = input("\n선택하세요 (1-3): ").strip()
        
        if choice == "1":
            return self._configure_sequential_ips(device_ids)
        elif choice == "2":
            return self._configure_manual_ips(device_ids)
        elif choice == "3":
            return self._load_ip_config(device_ids)
        else:
            print("❌ 잘못된 선택입니다. 자동 순차 할당으로 진행합니다.")
            return self._configure_sequential_ips(device_ids)
    
    def _configure_sequential_ips(self, device_ids: List[str]) -> Dict[str, bool]:
        """자동 순차 IP 할당"""
        
        print("\n🔄 자동 순차 IP 할당 설정")
        print("-" * 40)
        
        # 기본 네트워크 설정 입력
        print("📡 네트워크 기본 설정을 입력하세요:")
        
        base_ip = input("기본 IP 대역 (예: 192.168.1): ").strip()
        if not base_ip:
            base_ip = "192.168.1"
        
        start_ip = input(f"시작 IP 번호 (예: 100): ").strip()
        if not start_ip.isdigit():
            start_ip = "100"
        start_ip = int(start_ip)
        
        gateway = input(f"게이트웨이 (예: {base_ip}.1): ").strip()
        if not gateway:
            gateway = f"{base_ip}.1"
        
        dns1 = input("DNS1 (예: 8.8.8.8): ").strip()
        if not dns1:
            dns1 = "8.8.8.8"
        
        dns2 = input("DNS2 (예: 8.8.4.4): ").strip()
        if not dns2:
            dns2 = "8.8.4.4"
        
        # IP 할당 계획 생성
        ip_assignments = {}
        for i, device_id in enumerate(device_ids):
            assigned_ip = f"{base_ip}.{start_ip + i}"
            ip_assignments[device_id] = {
                'ip': assigned_ip,
                'gateway': gateway,
                'dns1': dns1,
                'dns2': dns2,
                'netmask': '255.255.255.0'
            }
        
        # 할당 계획 확인
        print(f"\n📋 IP 할당 계획:")
        for device_id, config in ip_assignments.items():
            print(f"   📱 {device_id}: {config['ip']}")
        
        confirm = input(f"\n이 설정으로 진행하시겠습니까? (y/n): ").strip().lower()
        if confirm != 'y':
            print("❌ 설정이 취소되었습니다.")
            return {}
        
        # 실제 설정 적용
        return self._apply_static_ip_settings(ip_assignments)
    
    def _configure_manual_ips(self, device_ids: List[str]) -> Dict[str, bool]:
        """개별 수동 IP 지정"""
        
        print("\n✋ 개별 수동 IP 지정")
        print("-" * 40)
        
        ip_assignments = {}
        
        # 공통 설정
        gateway = input("게이트웨이 (예: 192.168.1.1): ").strip()
        dns1 = input("DNS1 (예: 8.8.8.8): ").strip() or "8.8.8.8"
        dns2 = input("DNS2 (예: 8.8.4.4): ").strip() or "8.8.4.4"
        
        # 각 디바이스별 IP 입력
        for i, device_id in enumerate(device_ids, 1):
            print(f"\n📱 [{i}/{len(device_ids)}] {device_id}")
            ip = input(f"   IP 주소 (예: 192.168.1.{100+i}): ").strip()
            
            if ip:
                ip_assignments[device_id] = {
                    'ip': ip,
                    'gateway': gateway,
                    'dns1': dns1,
                    'dns2': dns2,
                    'netmask': '255.255.255.0'
                }
            else:
                print(f"   ⚠️ IP 주소가 입력되지 않았습니다. 건너뜁니다.")
        
        if not ip_assignments:
            print("❌ 설정된 IP가 없습니다.")
            return {}
        
        return self._apply_static_ip_settings(ip_assignments)
    
    def _load_ip_config(self, device_ids: List[str]) -> Dict[str, bool]:
        """설정 파일에서 IP 구성 불러오기"""
        
        if not self.config_file.exists():
            print(f"❌ 설정 파일을 찾을 수 없습니다: {self.config_file}")
            return {}
        
        try:
            with open(self.config_file, 'r', encoding='utf-8') as f:
                config = json.load(f)
            
            print(f"✅ 설정 파일 로드됨: {len(config)}개 디바이스 설정")
            
            # 현재 연결된 디바이스와 매칭
            matching_configs = {}
            for device_id in device_ids:
                if device_id in config:
                    matching_configs[device_id] = config[device_id]
            
            print(f"📋 매칭된 설정: {len(matching_configs)}개")
            
            if not matching_configs:
                print("❌ 현재 디바이스와 매칭되는 설정이 없습니다.")
                return {}
            
            return self._apply_static_ip_settings(matching_configs)
            
        except Exception as e:
            print(f"❌ 설정 파일 로드 실패: {e}")
            return {}
    
    def _apply_static_ip_settings(self, ip_assignments: Dict[str, Dict]) -> Dict[str, bool]:
        """고정 IP 설정 적용"""
        
        self.logger.info(f"🔧 {len(ip_assignments)}대 디바이스에 고정 IP 설정 적용")
        self.logger.info("=" * 60)
        
        results = {}
        
        for i, (device_id, config) in enumerate(ip_assignments.items(), 1):
            self.logger.info(f"📱 [{i}/{len(ip_assignments)}] {device_id} 설정 중...")
            self.logger.info(f"   🌐 IP: {config['ip']}")
            self.logger.info(f"   🚪 게이트웨이: {config['gateway']}")
            
            try:
                if self._set_device_static_ip(device_id, config):
                    self.logger.info(f"✅ [{i}/{len(ip_assignments)}] {device_id} 설정 성공")
                    results[device_id] = True
                else:
                    self.logger.error(f"❌ [{i}/{len(ip_assignments)}] {device_id} 설정 실패")
                    results[device_id] = False
                    
            except Exception as e:
                self.logger.error(f"❌ [{i}/{len(ip_assignments)}] {device_id} 설정 오류: {e}")
                results[device_id] = False
            
            time.sleep(2)  # 디바이스 간 설정 간격
        
        # 설정 저장
        self._save_ip_config(ip_assignments)
        
        # 결과 요약
        success_count = sum(results.values())
        self.logger.info(f"\n📊 고정 IP 설정 완료: {success_count}/{len(ip_assignments)}대 성공")
        
        return results
    
    def _set_device_static_ip(self, device_id: str, config: Dict[str, str]) -> bool:
        """개별 디바이스에 고정 IP 설정"""
        try:
            # 방법 1: WiFi 설정을 통한 고정 IP 설정
            wifi_commands = [
                f"shell settings put global wifi_static_ip {config['ip']}",
                f"shell settings put global wifi_static_gateway {config['gateway']}",
                f"shell settings put global wifi_static_netmask {config['netmask']}",
                f"shell settings put global wifi_static_dns1 {config['dns1']}",
                f"shell settings put global wifi_static_dns2 {config['dns2']}",
                "shell settings put global wifi_use_static_ip 1"
            ]
            
            for cmd in wifi_commands:
                result = self._adb_command(device_id, cmd)
                if result.returncode != 0:
                    self.logger.debug(f"WiFi 설정 명령 실패 {device_id}: {cmd}")
            
            # 방법 2: 네트워크 인터페이스 직접 설정
            interface_commands = [
                f"shell su -c 'ifconfig wlan0 {config['ip']} netmask {config['netmask']}'",
                f"shell su -c 'route add default gw {config['gateway']} wlan0'",
                f"shell su -c 'setprop net.dns1 {config['dns1']}'",
                f"shell su -c 'setprop net.dns2 {config['dns2']}'"
            ]
            
            for cmd in interface_commands:
                self._adb_command(device_id, cmd)
            
            # WiFi 재연결
            self._adb_command(device_id, "shell svc wifi disable")
            time.sleep(2)
            self._adb_command(device_id, "shell svc wifi enable")
            time.sleep(5)
            
            # 설정 확인
            return self._verify_static_ip(device_id, config['ip'])
            
        except Exception as e:
            self.logger.debug(f"고정 IP 설정 오류 {device_id}: {e}")
            return False
    
    def _verify_static_ip(self, device_id: str, expected_ip: str) -> bool:
        """고정 IP 설정 확인"""
        try:
            result = self._adb_command(device_id, "shell ip addr show wlan0")
            if result.returncode == 0:
                return expected_ip in result.stdout
            return False
        except:
            return False
    
    def _save_ip_config(self, ip_assignments: Dict[str, Dict]):
        """IP 설정을 파일에 저장"""
        try:
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(ip_assignments, f, indent=2, ensure_ascii=False)
            self.logger.info(f"💾 IP 설정 저장됨: {self.config_file}")
        except Exception as e:
            self.logger.warning(f"⚠️ IP 설정 저장 실패: {e}")
    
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
    
    def create_ip_assignment_guide(self, device_ids: List[str]) -> str:
        """IP 할당 가이드 생성"""
        
        guide = f"""
🌐 PhoneBoard 고정 IP 설정 가이드 ({len(device_ids)}대 디바이스)
{'='*70}

📋 설정 방법:
   1. 자동 순차 할당: 192.168.1.100부터 순서대로 할당
   2. 개별 수동 지정: 각 디바이스마다 IP 직접 입력
   3. 설정 파일 사용: 미리 저장된 설정 불러오기

🔧 네트워크 설정 항목:
   - IP 주소: 고정 IP (예: 192.168.1.100)
   - 서브넷 마스크: 255.255.255.0
   - 게이트웨이: 공유기 IP (예: 192.168.1.1)
   - DNS1: 8.8.8.8 (Google DNS)
   - DNS2: 8.8.4.4 (Google DNS)

💡 권장 IP 대역:
   - 192.168.1.100 ~ 192.168.1.115 (16대 디바이스)
   - 192.168.0.100 ~ 192.168.0.115
   - 10.0.0.100 ~ 10.0.0.115

⚠️ 주의사항:
   - 공유기의 DHCP 범위와 겹치지 않도록 설정
   - 같은 네트워크 내 다른 기기와 IP 중복 방지
   - 디바이스별로 고유한 IP 주소 할당

🚀 설정 완료 후:
   - NekoBox 프록시 설정
   - 네트워크 연결 테스트
   - YouTube 자동화 최종 테스트
"""
        
        return guide


def main():
    """메인 실행 함수"""
    
    logger = AppLogger()
    phoneboard = PhoneBoardManager(logger)
    configurator = StaticIPConfigurator(logger)
    
    print("🌐 PhoneBoard 고정 IP 설정 도구")
    print("=" * 60)
    
    # 연결된 디바이스 확인
    device_ids = phoneboard.scan_devices()
    
    if not device_ids:
        print("❌ 연결된 디바이스가 없습니다!")
        return
    
    print(f"📱 {len(device_ids)}대 디바이스 발견")
    
    # 설정 가이드 표시
    guide = configurator.create_ip_assignment_guide(device_ids)
    print(guide)
    
    # 현재 네트워크 상태 확인
    print("\n🔍 현재 네트워크 상태 확인 중...")
    current_status = configurator.show_current_network_status(device_ids[:3])  # 처음 3대만 표시
    
    # 대화형 설정 시작
    results = configurator.configure_static_ips_interactive(device_ids)
    
    # 결과 요약
    if results:
        success_count = sum(results.values())
        print(f"\n📊 고정 IP 설정 결과: {success_count}/{len(results)}대 성공")
        
        if success_count == len(results):
            print("🎉 모든 디바이스 고정 IP 설정 완료!")
            print("💡 다음 단계:")
            print("   1. NekoBox 프록시 설정")
            print("   2. 네트워크 연결 테스트")
            print("   3. YouTube 자동화 최종 테스트")
        else:
            print("⚠️ 일부 디바이스 설정 실패")
            print("🔧 실패한 디바이스는 수동으로 재설정하세요")
    else:
        print("❌ 고정 IP 설정이 취소되었습니다")


if __name__ == "__main__":
    main()





