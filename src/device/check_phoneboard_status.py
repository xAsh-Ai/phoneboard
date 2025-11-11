"""
폰보드 상태 종합 체크 스크립트
본격적인 실행 전에 폰보드 시스템의 전체 상태를 확인합니다.

NOTE (2025-11-03): APK installation functionality has been disabled in PhoneBoardManager.
YouTube APK checking here is now INFORMATIONAL ONLY - it does not trigger automatic installation.
Users must install YouTube manually before running automation.
See: docs/guides/MANUAL_YOUTUBE_INSTALLATION.md
"""

from __future__ import annotations
import time
from pathlib import Path
from typing import Dict, List

from adapters.app_logger import AppLogger
from phoneboard_manager import PhoneBoardManager, check_adb_installation
from youtube_apk_manager import YouTubeAPKManager


class PhoneBoardStatusChecker:
    """폰보드 상태 종합 체크"""
    
    def __init__(self):
        self.logger = AppLogger()
        self.phoneboard = PhoneBoardManager(self.logger)
        # NOTE: APK manager used for status checking only - no automatic installation
        self.apk_manager = YouTubeAPKManager(self.logger)
        self.device_status = {}
    
    def check_system_requirements(self) -> Dict[str, bool]:
        """시스템 요구사항 체크"""
        print("🔧 시스템 요구사항 체크 중...")
        print("-" * 50)
        
        results = {}
        
        # ADB 설치 확인
        adb_installed = check_adb_installation()
        results['adb_installed'] = adb_installed
        print(f"📱 ADB 설치: {'✅ 정상' if adb_installed else '❌ 미설치'}")
        
        # Python 패키지 확인
        required_packages = ['pandas', 'requests', 'opencv-python', 'pytesseract']
        packages_ok = True
        
        for package in required_packages:
            try:
                __import__(package.replace('-', '_'))
                print(f"📦 {package}: ✅ 설치됨")
            except ImportError:
                print(f"📦 {package}: ❌ 미설치")
                packages_ok = False
        
        results['packages_installed'] = packages_ok
        
        # 입력 디렉토리 확인
        input_dir = Path("./01_input")
        input_exists = input_dir.exists() and any(input_dir.glob("*.csv")) or any(input_dir.glob("*.xlsx"))
        results['input_files_exist'] = input_exists
        print(f"📁 입력 파일: {'✅ 존재' if input_exists else '❌ 없음'}")
        
        # 출력 디렉토리 확인
        output_dir = Path("./03_output")
        output_dir.mkdir(exist_ok=True)
        results['output_dir_ready'] = True
        print(f"📁 출력 디렉토리: ✅ 준비됨")
        
        return results
    
    def check_youtube_apk_status(self) -> Dict[str, any]:
        """YouTube APK 상태 체크"""
        print("\n📺 YouTube APK 상태 체크 중...")
        print("-" * 50)
        
        apk_info = self.apk_manager.get_apk_info()
        
        if apk_info:
            print(f"✅ YouTube APK 발견")
            print(f"   📍 경로: {apk_info['path']}")
            print(f"   📏 크기: {apk_info['size']}")
            print(f"   📅 수정일: {apk_info['modified']}")
            
            # APK 무결성 검증
            apk_path = Path(apk_info['path'])
            is_valid = self.apk_manager.verify_apk_integrity(apk_path)
            print(f"   🔍 무결성: {'✅ 정상' if is_valid else '❌ 손상'}")
            
            return {
                'apk_exists': True,
                'apk_valid': is_valid,
                'apk_info': apk_info
            }
        else:
            print("❌ YouTube APK 없음")
            print("💡 해결방법:")
            print("   1. https://www.apkmirror.com/apk/google-inc/youtube/ 에서 다운로드")
            print("   2. APK 파일을 ./apks/youtube.apk 위치에 저장")
            
            return {
                'apk_exists': False,
                'apk_valid': False,
                'apk_info': None
            }
    
    def check_device_connectivity(self) -> Dict[str, any]:
        """디바이스 연결 상태 체크"""
        print("\n📱 디바이스 연결 상태 체크 중...")
        print("-" * 50)
        
        devices = self.phoneboard.scan_devices()
        
        if not devices:
            print("❌ 연결된 디바이스가 없습니다")
            print("💡 해결방법:")
            print("   1. USB 케이블로 Android 디바이스 연결")
            print("   2. 개발자 옵션 > USB 디버깅 활성화")
            print("   3. 'adb devices' 명령어로 연결 확인")
            
            return {
                'devices_found': 0,
                'devices_list': [],
                'connectivity_ok': False
            }
        
        print(f"✅ {len(devices)}대 디바이스 발견")
        for i, device_id in enumerate(devices, 1):
            print(f"   📱 [{i}] {device_id}")
        
        return {
            'devices_found': len(devices),
            'devices_list': devices,
            'connectivity_ok': True
        }
    
    def check_individual_devices(self, devices: List[str], quick_check: bool = True) -> Dict[str, Dict]:
        """개별 디바이스 상세 상태 체크"""
        print(f"\n🔍 개별 디바이스 상태 체크 중... ({'빠른 체크' if quick_check else '전체 체크'})")
        print("-" * 50)
        
        device_status = {}
        check_limit = 3 if quick_check else len(devices)
        
        for i, device_id in enumerate(devices[:check_limit], 1):
            print(f"\n📱 [{i}/{min(check_limit, len(devices))}] {device_id}")
            
            status = self.phoneboard.check_device_status(device_id)
            
            # 추가 상태 정보 수집
            extended_status = self._check_device_extended_status(device_id)
            status.update(extended_status)
            
            device_status[device_id] = status
            
            if 'error' in status:
                print(f"   ❌ 상태 체크 실패: {status['error']}")
                continue
            
            # 기본 정보 출력
            print(f"   🤖 Android: {status.get('android_version', 'Unknown')}")
            print(f"   📱 모델: {status.get('model', 'Unknown')}")
            print(f"   📐 해상도: {status.get('resolution', 'Unknown')}")
            print(f"   📺 YouTube: {'✅ 설치됨' if status.get('youtube_installed', False) else '❌ 미설치'}")
            
            # 전원 및 화면 상태
            print(f"   🔆 화면: {'✅ 켜짐' if status.get('screen_awake', False) else '💤 꺼짐'}")
            print(f"   🔋 배터리: {status.get('battery_level', 'Unknown')}% ({status.get('battery_status', 'Unknown')})")
            print(f"   🔌 충전: {'✅ 연결됨' if status.get('charging', False) else '❌ 미연결'}")
            
            # 네트워크 상태
            wifi_status = status.get('wifi_connected', False)
            mobile_status = status.get('mobile_connected', False)
            print(f"   📶 WiFi: {'✅ 연결됨' if wifi_status else '❌ 미연결'}")
            print(f"   📱 모바일: {'✅ 연결됨' if mobile_status else '❌ 미연결'}")
            
            # 인터넷 연결 테스트
            internet_ok = status.get('internet_available', False)
            print(f"   🌐 인터넷: {'✅ 사용가능' if internet_ok else '❌ 불가능'}")
            
            # 추가 상태 체크 (전체 체크 모드)
            if not quick_check:
                try:
                    # 저장공간
                    storage_info = status.get('storage_info', {})
                    if storage_info:
                        print(f"   💾 저장공간: {storage_info.get('used_percent', 'Unknown')}% 사용중")
                        print(f"   📦 여유공간: {storage_info.get('available_gb', 'Unknown')}GB")
                    
                    # CPU 및 메모리
                    performance_info = status.get('performance_info', {})
                    if performance_info:
                        print(f"   🧠 CPU 사용률: {performance_info.get('cpu_usage', 'Unknown')}%")
                        print(f"   💭 메모리 사용률: {performance_info.get('memory_usage', 'Unknown')}%")
                    
                    # 온도
                    temperature = status.get('temperature', 'Unknown')
                    if temperature != 'Unknown':
                        temp_status = "🔥 높음" if float(temperature) > 40 else "❄️ 정상"
                        print(f"   🌡️ 온도: {temperature}°C ({temp_status})")
                    
                except Exception as e:
                    print(f"   ⚠️ 추가 정보 수집 실패: {e}")
        
        if quick_check and len(devices) > 3:
            print(f"\n💡 나머지 {len(devices) - 3}대 디바이스는 전체 체크 모드에서 확인 가능")
        
        return device_status
    
    def _check_device_extended_status(self, device_id: str) -> Dict[str, any]:
        """디바이스 확장 상태 정보 수집"""
        extended_status = {}
        
        try:
            # 배터리 상태 상세 정보
            battery_result = self.phoneboard._adb_command(device_id, 'shell dumpsys battery')
            if battery_result.returncode == 0:
                battery_info = battery_result.stdout
                
                # 배터리 레벨
                if 'level:' in battery_info:
                    level = battery_info.split('level:')[1].split('\n')[0].strip()
                    extended_status['battery_level'] = level
                
                # 배터리 상태
                if 'status:' in battery_info:
                    status = battery_info.split('status:')[1].split('\n')[0].strip()
                    extended_status['battery_status'] = status
                
                # 충전 상태
                if 'AC powered:' in battery_info:
                    ac_powered = 'true' in battery_info.split('AC powered:')[1].split('\n')[0].strip().lower()
                    extended_status['charging'] = ac_powered
                elif 'USB powered:' in battery_info:
                    usb_powered = 'true' in battery_info.split('USB powered:')[1].split('\n')[0].strip().lower()
                    extended_status['charging'] = usb_powered
                else:
                    extended_status['charging'] = False
            
            # WiFi 연결 상태
            wifi_result = self.phoneboard._adb_command(device_id, 'shell dumpsys wifi | grep "mNetworkInfo"')
            if wifi_result.returncode == 0:
                wifi_connected = 'CONNECTED' in wifi_result.stdout
                extended_status['wifi_connected'] = wifi_connected
            
            # 모바일 데이터 상태
            mobile_result = self.phoneboard._adb_command(device_id, 'shell dumpsys telephony.registry | grep "mDataConnectionState"')
            if mobile_result.returncode == 0:
                mobile_connected = 'CONNECTED' in mobile_result.stdout or '2' in mobile_result.stdout
                extended_status['mobile_connected'] = mobile_connected
            
            # 인터넷 연결 테스트 (ping)
            ping_result = self.phoneboard._adb_command(device_id, 'shell ping -c 1 -W 3 8.8.8.8')
            extended_status['internet_available'] = ping_result.returncode == 0
            
            # 저장공간 정보
            storage_result = self.phoneboard._adb_command(device_id, 'shell df /data')
            if storage_result.returncode == 0:
                lines = storage_result.stdout.strip().split('\n')
                if len(lines) >= 2:
                    storage_line = lines[1].split()
                    if len(storage_line) >= 5:
                        total_kb = int(storage_line[1])
                        used_kb = int(storage_line[2])
                        available_kb = int(storage_line[3])
                        used_percent = storage_line[4].replace('%', '')
                        
                        extended_status['storage_info'] = {
                            'total_gb': round(total_kb / 1024 / 1024, 1),
                            'used_gb': round(used_kb / 1024 / 1024, 1),
                            'available_gb': round(available_kb / 1024 / 1024, 1),
                            'used_percent': used_percent
                        }
            
            # CPU 및 메모리 사용률 (간단한 체크)
            try:
                # CPU 사용률 (top 명령어 1초간)
                cpu_result = self.phoneboard._adb_command(device_id, 'shell top -n 1 | head -3')
                if cpu_result.returncode == 0 and 'CPU:' in cpu_result.stdout:
                    cpu_line = [line for line in cpu_result.stdout.split('\n') if 'CPU:' in line][0]
                    # CPU: 15%usr 5%sys 80%idle 형태에서 idle 추출
                    if 'idle' in cpu_line:
                        idle_percent = cpu_line.split('idle')[0].split()[-1].replace('%', '')
                        cpu_usage = 100 - int(idle_percent) if idle_percent.isdigit() else 'Unknown'
                        extended_status['performance_info'] = {'cpu_usage': cpu_usage}
                
                # 메모리 사용률
                mem_result = self.phoneboard._adb_command(device_id, 'shell cat /proc/meminfo | head -3')
                if mem_result.returncode == 0:
                    mem_lines = mem_result.stdout.strip().split('\n')
                    if len(mem_lines) >= 2:
                        total_mem = int(mem_lines[0].split()[1])  # MemTotal
                        available_mem = int(mem_lines[2].split()[1]) if len(mem_lines) > 2 else int(mem_lines[1].split()[1])  # MemAvailable or MemFree
                        memory_usage = round((total_mem - available_mem) / total_mem * 100, 1)
                        
                        if 'performance_info' not in extended_status:
                            extended_status['performance_info'] = {}
                        extended_status['performance_info']['memory_usage'] = memory_usage
            except:
                pass  # 성능 정보는 선택적
            
            # 온도 (배터리 온도)
            temp_result = self.phoneboard._adb_command(device_id, 'shell dumpsys battery | grep temperature')
            if temp_result.returncode == 0 and 'temperature:' in temp_result.stdout:
                temp_raw = temp_result.stdout.split('temperature:')[1].strip()
                # 온도는 보통 10배수로 저장됨 (예: 350 = 35.0°C)
                try:
                    temp_celsius = int(temp_raw) / 10
                    extended_status['temperature'] = temp_celsius
                except:
                    extended_status['temperature'] = 'Unknown'
            
        except Exception as e:
            extended_status['extended_check_error'] = str(e)
        
        return extended_status
    
    def take_test_screenshots(self, devices: List[str], sample_count: int = 3) -> List[Path]:
        """테스트 스크린샷 촬영"""
        print(f"\n📸 테스트 스크린샷 촬영 중... (샘플 {sample_count}개)")
        print("-" * 50)
        
        screenshots = []
        
        for i, device_id in enumerate(devices[:sample_count], 1):
            print(f"📱 [{i}/{sample_count}] {device_id} 스크린샷 촬영...")
            
            screenshot_path = self.phoneboard.take_screenshot(device_id)
            if screenshot_path:
                screenshots.append(screenshot_path)
                print(f"   ✅ 저장됨: {screenshot_path.name}")
            else:
                print(f"   ❌ 촬영 실패")
        
        return screenshots
    
    def generate_status_report(self, system_check: Dict, apk_check: Dict, 
                             connectivity_check: Dict, device_check: Dict) -> Dict:
        """상태 체크 결과 종합 리포트 생성"""
        
        # 전체 점수 계산
        total_score = 0
        max_score = 0
        
        # 시스템 요구사항 (30점)
        system_score = sum([
            10 if system_check.get('adb_installed', False) else 0,
            10 if system_check.get('packages_installed', False) else 0,
            5 if system_check.get('input_files_exist', False) else 0,
            5 if system_check.get('output_dir_ready', False) else 0,
        ])
        total_score += system_score
        max_score += 30
        
        # YouTube APK (20점)
        apk_score = 0
        if apk_check.get('apk_exists', False):
            apk_score += 15
            if apk_check.get('apk_valid', False):
                apk_score += 5
        total_score += apk_score
        max_score += 20
        
        # 디바이스 연결 (50점)
        connectivity_score = 0
        if connectivity_check.get('connectivity_ok', False):
            device_count = connectivity_check.get('devices_found', 0)
            connectivity_score = min(50, device_count * 3)  # 디바이스당 3점, 최대 50점
        total_score += connectivity_score
        max_score += 50
        
        # 등급 계산
        percentage = (total_score / max_score) * 100 if max_score > 0 else 0
        
        if percentage >= 90:
            grade = "🟢 우수 (즉시 실행 가능)"
        elif percentage >= 70:
            grade = "🟡 양호 (일부 개선 필요)"
        elif percentage >= 50:
            grade = "🟠 보통 (개선 권장)"
        else:
            grade = "🔴 불량 (문제 해결 필요)"
        
        return {
            'total_score': total_score,
            'max_score': max_score,
            'percentage': percentage,
            'grade': grade,
            'system_score': system_score,
            'apk_score': apk_score,
            'connectivity_score': connectivity_score
        }


def run_quick_check():
    """빠른 상태 체크 (3분 이내)"""
    print("🚀 폰보드 빠른 상태 체크")
    print("=" * 60)
    
    checker = PhoneBoardStatusChecker()
    
    # 1. 시스템 요구사항
    system_check = checker.check_system_requirements()
    
    # 2. YouTube APK 상태
    apk_check = checker.check_youtube_apk_status()
    
    # 3. 디바이스 연결
    connectivity_check = checker.check_device_connectivity()
    
    # 4. 샘플 디바이스 체크 (최대 3대)
    device_check = {}
    if connectivity_check['connectivity_ok']:
        device_check = checker.check_individual_devices(
            connectivity_check['devices_list'], 
            quick_check=True
        )
    
    # 5. 종합 리포트
    report = checker.generate_status_report(
        system_check, apk_check, connectivity_check, device_check
    )
    
    # 결과 출력
    print("\n" + "=" * 60)
    print("📊 폰보드 상태 체크 결과")
    print("=" * 60)
    
    print(f"🎯 종합 점수: {report['total_score']}/{report['max_score']} ({report['percentage']:.1f}%)")
    print(f"📈 상태 등급: {report['grade']}")
    
    print(f"\n📋 세부 점수:")
    print(f"   🔧 시스템 요구사항: {report['system_score']}/30")
    print(f"   📺 YouTube APK: {report['apk_score']}/20")
    print(f"   📱 디바이스 연결: {report['connectivity_score']}/50")
    
    # 권장사항
    print(f"\n💡 권장사항:")
    
    if not system_check.get('adb_installed', False):
        print("   ❌ ADB 설치 필요")
    
    if not system_check.get('packages_installed', False):
        print("   ❌ Python 패키지 설치 필요: pip install -r requirements.txt")
    
    if not apk_check.get('apk_exists', False):
        print("   ❌ YouTube APK 다운로드 및 배치 필요")
    
    if not connectivity_check.get('connectivity_ok', False):
        print("   ❌ Android 디바이스 연결 및 USB 디버깅 활성화 필요")
    
    device_count = connectivity_check.get('devices_found', 0)
    if device_count < 5:
        print(f"   ⚠️ 연결된 디바이스 수가 적음 ({device_count}대) - 더 많은 디바이스 연결 권장")
    
    # 실행 가능 여부
    if report['percentage'] >= 70:
        print(f"\n🎉 폰보드 시스템 실행 준비 완료!")
        print(f"📋 실행 명령어:")
        print(f"   python -c \"from main import build_app; app = build_app(); app.run()\"")
    else:
        print(f"\n⚠️ 문제 해결 후 다시 체크하세요")
        print(f"📋 재체크 명령어:")
        print(f"   python check_phoneboard_status.py")


def run_full_check():
    """전체 상태 체크 (10분 이내)"""
    print("🔍 폰보드 전체 상태 체크")
    print("=" * 60)
    
    checker = PhoneBoardStatusChecker()
    
    # 1. 시스템 요구사항
    system_check = checker.check_system_requirements()
    
    # 2. YouTube APK 상태
    apk_check = checker.check_youtube_apk_status()
    
    # 3. 디바이스 연결
    connectivity_check = checker.check_device_connectivity()
    
    # 4. 모든 디바이스 상세 체크
    device_check = {}
    if connectivity_check['connectivity_ok']:
        device_check = checker.check_individual_devices(
            connectivity_check['devices_list'], 
            quick_check=False
        )
        
        # 5. 테스트 스크린샷
        screenshots = checker.take_test_screenshots(connectivity_check['devices_list'])
        print(f"\n📸 촬영된 스크린샷: {len(screenshots)}개")
    
    # 6. 종합 리포트 (빠른 체크와 동일)
    report = checker.generate_status_report(
        system_check, apk_check, connectivity_check, device_check
    )
    
    # 결과 출력 (빠른 체크와 동일하지만 더 자세함)
    print("\n" + "=" * 60)
    print("📊 폰보드 전체 상태 체크 결과")
    print("=" * 60)
    
    print(f"🎯 종합 점수: {report['total_score']}/{report['max_score']} ({report['percentage']:.1f}%)")
    print(f"📈 상태 등급: {report['grade']}")
    
    # 디바이스별 상세 정보
    if device_check:
        print(f"\n📱 디바이스별 상세 정보:")
        for device_id, status in device_check.items():
            if 'error' not in status:
                youtube_status = "✅" if status.get('youtube_installed', False) else "❌"
                print(f"   {device_id}: {status.get('model', 'Unknown')} (YouTube: {youtube_status})")


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == "--full":
        run_full_check()
    else:
        run_quick_check()
