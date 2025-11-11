"""
WiFi 연결 문제 진단 스크립트
정상 작동하는 WiFi인데도 PhoneBoard에서 인식하지 못하는 문제를 진단합니다.
"""

from __future__ import annotations
import subprocess
import time
import shlex
from typing import List, Dict, Optional, Tuple
from pathlib import Path

from adapters.app_logger import AppLogger
from phoneboard_manager import PhoneBoardManager


class WiFiIssueDiagnostics:
    """WiFi 연결 문제 진단"""

    def __init__(self, logger: AppLogger):
        self.logger = logger
        self.diagnostic_results = {}

    def run_full_diagnostics(self, device_ids: List[str]) -> Dict:
        """전체 진단 실행"""
        print("\n" + "="*70)
        print("🔍 WiFi 연결 문제 진단 시작")
        print("="*70)

        # 1. PC WiFi 어댑터 상태 확인
        print("\n[1/5] PC WiFi 어댑터 상태 확인 중...")
        pc_wifi_status = self._check_pc_wifi_adapter()
        self.diagnostic_results['pc_wifi'] = pc_wifi_status

        # 2. 네트워크 환경 확인
        print("\n[2/5] 네트워크 환경 확인 중...")
        network_env = self._check_network_environment()
        self.diagnostic_results['network_env'] = network_env

        # 3. 각 디바이스별 WiFi 상태 진단
        print("\n[3/5] 디바이스별 WiFi 상태 진단 중...")
        device_diagnostics = {}
        for i, device_id in enumerate(device_ids[:3], 1):  # 처음 3대만 상세 진단
            print(f"\n   📱 [{i}/3] {device_id}")
            device_diagnostics[device_id] = self._diagnose_device_wifi(device_id)
        self.diagnostic_results['devices'] = device_diagnostics

        # 4. ADB 명령어 테스트
        print("\n[4/5] ADB 명령어 실행 테스트 중...")
        adb_test = self._test_adb_commands(device_ids[0] if device_ids else None)
        self.diagnostic_results['adb_test'] = adb_test

        # 5. 종합 분석 및 권장사항
        print("\n[5/5] 종합 분석 중...")
        analysis = self._analyze_results()
        self.diagnostic_results['analysis'] = analysis

        # 결과 리포트 출력
        self._print_diagnostic_report()

        return self.diagnostic_results

    def _check_pc_wifi_adapter(self) -> Dict:
        """PC WiFi 어댑터 상태 확인"""
        result = {}

        try:
            # Windows WiFi 어댑터 드라이버 정보 확인
            cmd = ["netsh", "wlan", "show", "drivers"]
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=10, shell=True)

            if proc.returncode == 0:
                output = proc.stdout

                # 호스팅 지원 여부 확인
                if "Hosted network supported" in output:
                    hosted_line = [line for line in output.split('\n') if "Hosted network supported" in line][0]
                    result['hosting_supported'] = 'Yes' in hosted_line
                else:
                    result['hosting_supported'] = False

                # WiFi 어댑터 정보 추출
                result['adapter_present'] = True
                result['driver_info'] = output[:500]  # 처음 500자만

                print(f"   ✅ WiFi 어댑터 발견")
                print(f"   📡 호스팅 지원: {'✅ 예' if result['hosting_supported'] else '❌ 아니오'}")
            else:
                result['adapter_present'] = False
                result['error'] = proc.stderr
                print(f"   ❌ WiFi 어댑터 정보 조회 실패")
                print(f"   💡 원인: WiFi 어댑터가 없거나 비활성화 상태")

        except Exception as e:
            result['adapter_present'] = False
            result['error'] = str(e)
            print(f"   ❌ WiFi 어댑터 확인 실패: {e}")

        return result

    def _check_network_environment(self) -> Dict:
        """네트워크 환경 확인"""
        result = {}

        try:
            # 활성 네트워크 연결 확인
            cmd = ["netsh", "interface", "show", "interface"]
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=10, shell=True)

            if proc.returncode == 0:
                output = proc.stdout
                result['interfaces'] = output

                # 활성 인터페이스 개수
                connected_interfaces = output.count("Connected")
                result['connected_interfaces'] = connected_interfaces

                print(f"   ✅ 활성 네트워크 인터페이스: {connected_interfaces}개")

                # 이더넷 연결 확인
                has_ethernet = "Ethernet" in output or "이더넷" in output
                result['has_ethernet'] = has_ethernet
                if has_ethernet:
                    print(f"   🔌 이더넷 연결: ✅ 발견")

            # PC의 IP 주소 확인
            cmd = ["ipconfig"]
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=10, shell=True)

            if proc.returncode == 0:
                output = proc.stdout
                result['ipconfig'] = output

                # IPv4 주소 추출
                ipv4_lines = [line for line in output.split('\n') if 'IPv4' in line or 'IP Address' in line]
                if ipv4_lines:
                    print(f"   🌐 PC IP 주소: {len(ipv4_lines)}개 발견")

        except Exception as e:
            result['error'] = str(e)
            print(f"   ❌ 네트워크 환경 확인 실패: {e}")

        return result

    def _diagnose_device_wifi(self, device_id: str) -> Dict:
        """개별 디바이스 WiFi 진단"""
        result = {}

        try:
            # WiFi 활성화 상태 확인
            wifi_status = self._adb_command(device_id, ['shell', 'settings', 'get', 'global', 'wifi_on'])
            result['wifi_enabled'] = wifi_status.returncode == 0 and '1' in wifi_status.stdout
            print(f"      WiFi 활성화: {'✅ 예' if result['wifi_enabled'] else '❌ 아니오'}")

            # WiFi 스캔 실행
            print(f"      WiFi 스캔 시작...")
            scan_result = self._adb_command(device_id, ['shell', 'cmd', 'wifi', 'start-scan'])
            result['scan_command_success'] = scan_result.returncode == 0

            if scan_result.returncode != 0:
                print(f"      ❌ 스캔 명령 실패: {scan_result.stderr}")
                result['scan_error'] = scan_result.stderr

            # 스캔 대기 (10초)
            time.sleep(10)

            # 스캔 결과 조회
            scan_list_result = self._adb_command(device_id, ['shell', 'cmd', 'wifi', 'list-scan-results'])
            result['scan_results_retrieved'] = scan_list_result.returncode == 0

            if scan_list_result.returncode == 0:
                networks = scan_list_result.stdout.strip().split('\n')[1:]  # 헤더 제외
                result['networks_found'] = len([n for n in networks if n.strip()])
                print(f"      📡 발견된 WiFi: {result['networks_found']}개")
                result['networks_list'] = scan_list_result.stdout

                # 네트워크 상세 정보
                if result['networks_found'] > 0:
                    print(f"      상위 3개 네트워크:")
                    for i, network in enumerate(networks[:3], 1):
                        if network.strip():
                            parts = network.split('\t')
                            if len(parts) >= 1:
                                print(f"         {i}. {parts[0]}")
            else:
                print(f"      ❌ 스캔 결과 조회 실패: {scan_list_result.stderr}")
                result['scan_list_error'] = scan_list_result.stderr

            # 현재 WiFi 연결 상태 확인
            conn_result = self._adb_command(device_id, ['shell', 'dumpsys', 'connectivity'])
            if conn_result.returncode == 0:
                is_connected = 'CONNECTED' in conn_result.stdout
                result['currently_connected'] = is_connected
                print(f"      현재 연결: {'✅ 연결됨' if is_connected else '❌ 미연결'}")

            # 인터넷 연결 테스트
            ping_result = self._adb_command(device_id, ['shell', 'ping', '-c', '2', '-W', '3', '8.8.8.8'])
            result['internet_available'] = ping_result.returncode == 0
            print(f"      인터넷: {'✅ 사용가능' if result['internet_available'] else '❌ 불가능'}")

        except Exception as e:
            result['error'] = str(e)
            print(f"      ❌ 진단 실패: {e}")

        return result

    def _test_adb_commands(self, device_id: Optional[str]) -> Dict:
        """ADB 명령어 실행 테스트"""
        result = {}

        if not device_id:
            result['error'] = "No device available for testing"
            print(f"   ❌ 테스트할 디바이스 없음")
            return result

        try:
            # 1. 기본 명령어 테스트 (split 방식)
            print(f"   테스트 1: 기본 split 방식")
            cmd_str = 'shell cmd wifi list-scan-results'
            test1 = self._adb_command_old_way(device_id, cmd_str)
            result['test1_split_method'] = {
                'success': test1.returncode == 0,
                'command': cmd_str.split(),
                'error': test1.stderr if test1.returncode != 0 else None
            }
            print(f"      결과: {'✅ 성공' if test1.returncode == 0 else '❌ 실패'}")

            # 2. 리스트 방식 테스트
            print(f"   테스트 2: 리스트 직접 구성 방식")
            cmd_list = ['shell', 'cmd', 'wifi', 'list-scan-results']
            test2 = self._adb_command(device_id, cmd_list)
            result['test2_list_method'] = {
                'success': test2.returncode == 0,
                'command': cmd_list,
                'error': test2.stderr if test2.returncode != 0 else None
            }
            print(f"      결과: {'✅ 성공' if test2.returncode == 0 else '❌ 실패'}")

            # 3. 따옴표 포함 명령어 테스트 (문제가 되는 케이스)
            print(f"   테스트 3: 따옴표 포함 명령어 (split 방식)")
            cmd_str_quoted = 'shell cmd wifi connect-network "TestNetwork" open'
            test3 = self._adb_command_old_way(device_id, cmd_str_quoted)
            result['test3_quoted_split'] = {
                'command_string': cmd_str_quoted,
                'parsed_result': cmd_str_quoted.split(),
                'issue': '따옴표 안의 공백도 분리됨'
            }
            print(f"      파싱 결과: {cmd_str_quoted.split()}")
            print(f"      ⚠️ 문제: 따옴표가 제거되지 않고 공백이 분리됨")

            # 4. shlex 방식 테스트
            print(f"   테스트 4: shlex.split 방식")
            parsed_with_shlex = shlex.split(cmd_str_quoted)
            result['test4_shlex_method'] = {
                'command_string': cmd_str_quoted,
                'parsed_result': parsed_with_shlex,
                'correct': '따옴표 제거되고 내용 유지됨'
            }
            print(f"      파싱 결과: {parsed_with_shlex}")
            print(f"      ✅ 개선: 따옴표가 제거되고 내용이 유지됨")

            # 5. Windows 파이프 명령어 테스트
            print(f"   테스트 5: Windows 파이프 명령어")
            cmd_with_pipe = 'shell dumpsys wifi | grep mNetworkInfo'
            test5 = self._adb_command_old_way(device_id, cmd_with_pipe)
            result['test5_pipe_command'] = {
                'success': test5.returncode == 0,
                'command': cmd_with_pipe,
                'issue': 'Windows에서 파이프가 작동하지 않을 수 있음'
            }
            print(f"      결과: {'✅ 성공' if test5.returncode == 0 else '❌ 실패 (예상됨)'}")
            if test5.returncode != 0:
                print(f"      ⚠️ Windows에서 파이프 명령어는 작동하지 않습니다")

        except Exception as e:
            result['error'] = str(e)
            print(f"   ❌ 명령어 테스트 실패: {e}")

        return result

    def _analyze_results(self) -> Dict:
        """진단 결과 종합 분석"""
        analysis = {
            'issues_found': [],
            'recommendations': [],
            'severity': 'unknown'
        }

        # PC WiFi 어댑터 문제
        pc_wifi = self.diagnostic_results.get('pc_wifi', {})
        if not pc_wifi.get('adapter_present', False):
            analysis['issues_found'].append({
                'issue': 'PC WiFi 어댑터 없음',
                'severity': 'critical',
                'description': 'PC에 WiFi 어댑터가 없거나 비활성화 상태입니다.'
            })
            analysis['recommendations'].append('USB WiFi 어댑터를 설치하거나 기존 어댑터를 활성화하세요.')
        elif not pc_wifi.get('hosting_supported', False):
            analysis['issues_found'].append({
                'issue': 'WiFi 호스팅 미지원',
                'severity': 'high',
                'description': 'WiFi 어댑터가 호스팅 모드를 지원하지 않습니다.'
            })
            analysis['recommendations'].append('대안: USB 역방향 테더링 또는 외부 WiFi 라우터를 사용하세요.')

        # 디바이스 WiFi 스캔 문제
        devices = self.diagnostic_results.get('devices', {})
        for device_id, device_info in devices.items():
            if not device_info.get('wifi_enabled', False):
                analysis['issues_found'].append({
                    'issue': f'디바이스 WiFi 비활성화 ({device_id[:8]})',
                    'severity': 'high',
                    'description': '디바이스에서 WiFi가 꺼져 있습니다.'
                })
                analysis['recommendations'].append(f'{device_id[:8]}: WiFi를 활성화하세요.')

            if not device_info.get('scan_command_success', False):
                analysis['issues_found'].append({
                    'issue': f'WiFi 스캔 명령 실패 ({device_id[:8]})',
                    'severity': 'high',
                    'description': 'ADB WiFi 스캔 명령어가 실패했습니다. 권한 문제일 수 있습니다.'
                })
                analysis['recommendations'].append(f'{device_id[:8]}: USB 디버깅 권한을 확인하세요.')

            if device_info.get('networks_found', 0) == 0 and device_info.get('wifi_enabled', False):
                analysis['issues_found'].append({
                    'issue': f'WiFi 네트워크 발견 안됨 ({device_id[:8]})',
                    'severity': 'medium',
                    'description': '스캔 결과 사용 가능한 WiFi가 없습니다.'
                })
                analysis['recommendations'].append(f'{device_id[:8]}: WiFi 라우터가 켜져 있는지 확인하세요.')

        # ADB 명령어 파싱 문제
        adb_test = self.diagnostic_results.get('adb_test', {})
        if 'test3_quoted_split' in adb_test:
            analysis['issues_found'].append({
                'issue': 'ADB 명령어 파싱 오류',
                'severity': 'critical',
                'description': '따옴표 포함 명령어가 잘못 파싱됩니다.'
            })
            analysis['recommendations'].append('코드 수정 필요: command.split()을 shlex.split() 또는 리스트로 변경')

        # 심각도 판단
        critical_count = len([i for i in analysis['issues_found'] if i['severity'] == 'critical'])
        high_count = len([i for i in analysis['issues_found'] if i['severity'] == 'high'])

        if critical_count > 0:
            analysis['severity'] = 'critical'
        elif high_count > 0:
            analysis['severity'] = 'high'
        elif len(analysis['issues_found']) > 0:
            analysis['severity'] = 'medium'
        else:
            analysis['severity'] = 'low'

        return analysis

    def _print_diagnostic_report(self):
        """진단 결과 리포트 출력"""
        print("\n" + "="*70)
        print("📊 WiFi 연결 문제 진단 결과")
        print("="*70)

        analysis = self.diagnostic_results.get('analysis', {})
        issues = analysis.get('issues_found', [])
        recommendations = analysis.get('recommendations', [])
        severity = analysis.get('severity', 'unknown')

        # 심각도 표시
        severity_emoji = {
            'critical': '🔴',
            'high': '🟠',
            'medium': '🟡',
            'low': '🟢',
            'unknown': '⚪'
        }
        print(f"\n{severity_emoji.get(severity, '⚪')} 심각도: {severity.upper()}")

        # 발견된 문제들
        if issues:
            print(f"\n❌ 발견된 문제: {len(issues)}개")
            for i, issue in enumerate(issues, 1):
                print(f"\n   [{i}] {issue['issue']}")
                print(f"       심각도: {issue['severity']}")
                print(f"       설명: {issue['description']}")
        else:
            print(f"\n✅ 발견된 문제 없음")

        # 권장사항
        if recommendations:
            print(f"\n💡 권장사항: {len(recommendations)}개")
            for i, rec in enumerate(recommendations, 1):
                print(f"   {i}. {rec}")

        # 다음 단계
        print(f"\n📋 다음 단계:")
        if severity in ['critical', 'high']:
            print(f"   1. 위의 권장사항을 먼저 해결하세요")
            print(f"   2. 문제 해결 후 다시 진단을 실행하세요")
            print(f"   3. 필요시 코드를 수정하세요")
        else:
            print(f"   ✅ 문제가 경미하거나 없습니다")
            print(f"   📋 WiFi 자동 연결을 시도할 수 있습니다")

        print(f"\n" + "="*70)

    def _adb_command(self, device_id: str, command_list: List[str]) -> subprocess.CompletedProcess:
        """개선된 ADB 명령어 실행 (리스트 방식)"""
        try:
            adb_path = self._get_adb_path()
            full_command = [adb_path, '-s', device_id] + command_list

            return subprocess.run(
                full_command,
                capture_output=True,
                text=True,
                timeout=30
            )
        except Exception as e:
            return subprocess.CompletedProcess([], 1, "", str(e))

    def _adb_command_old_way(self, device_id: str, command: str) -> subprocess.CompletedProcess:
        """기존 ADB 명령어 실행 방식 (split 방식) - 비교용"""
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
    from adapters.app_logger import AppLogger
    from phoneboard_manager import PhoneBoardManager

    logger = AppLogger()
    phoneboard = PhoneBoardManager(logger)

    print("🔍 PhoneBoard WiFi 연결 문제 진단 시스템")
    print("="*70)

    # 연결된 디바이스 확인
    devices = phoneboard.scan_devices()
    if not devices:
        print("\n❌ 연결된 디바이스가 없습니다!")
        print("💡 해결방법:")
        print("   1. USB 케이블로 Android 디바이스 연결")
        print("   2. 개발자 옵션 > USB 디버깅 활성화")
        print("   3. 'adb devices' 명령어로 연결 확인")
        return

    print(f"\n✅ {len(devices)}대 디바이스 발견")
    for i, device_id in enumerate(devices, 1):
        print(f"   [{i}] {device_id}")

    # 진단 시작
    diagnostics = WiFiIssueDiagnostics(logger)
    results = diagnostics.run_full_diagnostics(devices)

    # 결과 저장
    import json
    output_file = Path("./wifi_diagnostic_results.json")
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(results, f, indent=2, ensure_ascii=False)

    print(f"\n💾 진단 결과가 저장되었습니다: {output_file}")


if __name__ == "__main__":
    main()
