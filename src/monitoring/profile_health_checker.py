"""
Profile Health Checker
주기적으로 모든 디바이스의 NekoBox 프로필 상태를 검증하고 누락된 경우 자동 복구
"""

import subprocess
import xml.etree.ElementTree as ET
import time
from datetime import datetime
from typing import List, Dict, Tuple
from pathlib import Path


class ProfileHealthChecker:
    """NekoBox 프로필 상태 검증 및 자동 복구"""

    def __init__(self, adb_path: str = None, profile_config: dict = None):
        """
        Args:
            adb_path: ADB 실행 파일 경로
            profile_config: 기본 프로필 설정 (server, port, username, password)
        """
        self.adb_path = adb_path or r"C:\Program Files\Laixi\tools\platform-tools\adb.exe"
        self.profile_config = profile_config or {
            'server': '211.254.24.43',
            'port': 4020,
            'username': 'nicegolf',
            'password': '1234'
        }
        self.temp_xml_path = Path("temp_health_check.xml")

    def get_connected_devices(self) -> List[str]:
        """연결된 디바이스 목록 조회"""
        result = subprocess.run(
            [self.adb_path, 'devices'],
            capture_output=True,
            text=True,
            timeout=10
        )

        devices = []
        for line in result.stdout.split('\n')[1:]:
            line = line.strip()
            if line and '\t' in line:
                device_id, status = line.split('\t')
                if status == 'device':
                    devices.append(device_id)

        return devices

    def check_profile_exists(self, device_id: str) -> Tuple[bool, Dict[str, bool]]:
        """
        디바이스의 프로필 존재 여부 확인

        Returns:
            (전체_존재_여부, 상세_검증_결과)
        """
        try:
            # NekoBox 앱 실행
            subprocess.run(
                [self.adb_path, '-s', device_id, 'shell', 'am', 'start', '-n',
                 'moe.nb4a/io.nekohasekai.sagernet.ui.MainActivity'],
                capture_output=True,
                timeout=5
            )
            time.sleep(1.5)

            # UI 덤프 생성
            subprocess.run(
                [self.adb_path, '-s', device_id, 'shell', 'uiautomator', 'dump', '/sdcard/health_check.xml'],
                capture_output=True,
                timeout=5
            )

            # UI 덤프 가져오기
            subprocess.run(
                [self.adb_path, '-s', device_id, 'pull', '/sdcard/health_check.xml', str(self.temp_xml_path)],
                capture_output=True,
                timeout=5
            )

            # UI 파싱
            tree = ET.parse(str(self.temp_xml_path))
            root = tree.getroot()

            # 프로필 요소 검증
            checks = {
                'server_port': False,
                'server_ip': False,
                'protocol': False
            }

            for elem in root.iter():
                text = elem.get('text', '')

                if f"{self.profile_config['server']}:{self.profile_config['port']}" in text:
                    checks['server_port'] = True

                if self.profile_config['server'] in text:
                    checks['server_ip'] = True

                if 'SOCKS5' in text or 'SOCKS' in text:
                    checks['protocol'] = True

            # 프로필 존재 판정: server:port 또는 (server_ip AND protocol)
            profile_exists = checks['server_port'] or (checks['server_ip'] and checks['protocol'])

            return profile_exists, checks

        except Exception as e:
            print(f"  [ERROR] Failed to check device {device_id[-4:]}: {e}")
            return False, {'error': str(e)}

        finally:
            # 임시 파일 정리
            if self.temp_xml_path.exists():
                self.temp_xml_path.unlink()

    def restore_profile(self, device_id: str) -> bool:
        """
        누락된 프로필 자동 복구

        Returns:
            True if successful, False otherwise
        """
        try:
            print(f"  [RESTORE] Restoring profile on device {device_id[-4:]}...")

            from ..nekobox.profile_creator import RobustNekoBoxAutomation
            from ..nekobox.deployment.batch_deployer import BatchNekoBoxDeployment

            # Display 설정 표준화
            deployer = BatchNekoBoxDeployment(self.adb_path)
            deployer.standardize_display_settings(device_id)

            # 프로필 생성
            automation = RobustNekoBoxAutomation(device_id)
            success = automation.create_socks5_profile(
                server=self.profile_config['server'],
                port=self.profile_config['port'],
                username=self.profile_config['username'],
                password=self.profile_config['password']
            )

            if success:
                print(f"  [SUCCESS] Profile restored on device {device_id[-4:]}")
            else:
                print(f"  [FAILED] Profile restoration failed on device {device_id[-4:]}")

            return success

        except Exception as e:
            print(f"  [ERROR] Restoration exception on device {device_id[-4:]}: {e}")
            return False

    def run_health_check(self, auto_restore: bool = True) -> Dict[str, any]:
        """
        전체 디바이스 건강 체크 실행

        Args:
            auto_restore: True면 누락된 프로필 자동 복구

        Returns:
            검증 결과 딕셔너리
        """
        print("\n" + "=" * 80)
        print(f"[PROFILE HEALTH CHECK] {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("=" * 80)

        devices = self.get_connected_devices()
        print(f"Total devices: {len(devices)}")
        print()

        results = {
            'timestamp': datetime.now().isoformat(),
            'total_devices': len(devices),
            'healthy': [],
            'missing': [],
            'restored': [],
            'failed_restore': []
        }

        for i, device_id in enumerate(devices, 1):
            print(f"[{i}/{len(devices)}] Checking device {device_id[-4:]}...")

            exists, checks = self.check_profile_exists(device_id)

            if exists:
                print(f"  [OK] Profile OK")
                results['healthy'].append(device_id)
            else:
                print(f"  [MISSING] Profile MISSING")
                results['missing'].append(device_id)

                if auto_restore:
                    success = self.restore_profile(device_id)
                    if success:
                        results['restored'].append(device_id)
                    else:
                        results['failed_restore'].append(device_id)

            time.sleep(0.5)

        # 요약 출력
        print("\n" + "=" * 80)
        print("[SUMMARY]")
        print("=" * 80)
        print(f"  Healthy: {len(results['healthy'])}/{results['total_devices']}")
        print(f"  Missing: {len(results['missing'])}/{results['total_devices']}")

        if auto_restore:
            print(f"  Restored: {len(results['restored'])}/{len(results['missing'])}")
            print(f"  Failed Restore: {len(results['failed_restore'])}/{len(results['missing'])}")

        if results['missing']:
            print("\nMissing profiles:")
            for device_id in results['missing']:
                print(f"  - {device_id[-4:]}")

        if results['restored']:
            print("\nRestored profiles:")
            for device_id in results['restored']:
                print(f"  - {device_id[-4:]}")

        if results['failed_restore']:
            print("\nFailed restorations:")
            for device_id in results['failed_restore']:
                print(f"  - {device_id[-4:]}")

        print("=" * 80)

        return results


def main():
    """CLI 실행"""
    import argparse

    parser = argparse.ArgumentParser(description='NekoBox Profile Health Checker')
    parser.add_argument('--no-restore', action='store_true', help='Disable auto-restore')
    parser.add_argument('--server', default='211.254.24.43', help='SOCKS5 server IP')
    parser.add_argument('--port', type=int, default=4020, help='SOCKS5 server port')
    parser.add_argument('--username', default='nicegolf', help='SOCKS5 username')
    parser.add_argument('--password', default='1234', help='SOCKS5 password')

    args = parser.parse_args()

    profile_config = {
        'server': args.server,
        'port': args.port,
        'username': args.username,
        'password': args.password
    }

    checker = ProfileHealthChecker(profile_config=profile_config)
    results = checker.run_health_check(auto_restore=not args.no_restore)

    # 종료 코드: 복구 실패가 있으면 1, 아니면 0
    exit_code = 1 if results['failed_restore'] else 0
    exit(exit_code)


if __name__ == '__main__':
    main()
