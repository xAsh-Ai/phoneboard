"""
NekoBox 다중 UI 버전 지원 테스트 스크립트
UI 버전 감지 및 자동화 성공률 검증
"""

import sys
import subprocess
import time
from pathlib import Path
from typing import Dict, List

# src 디렉토리 추가
sys.path.insert(0, str(Path(__file__).parent / "src"))

from adapters.app_logger import AppLogger
from nekobox.nekobox_profile_manager_v2 import NekoBoxProfileManagerV2
from nekobox.ui_strategies import ProxyProfile
from nekobox.ui_version_detector import UIVersion


class MultiVersionTester:
    """다중 버전 지원 테스터"""

    def __init__(self):
        self.logger = AppLogger()
        self.profile_manager = NekoBoxProfileManagerV2(self.logger)

    def get_connected_devices(self) -> List[str]:
        """연결된 디바이스 목록 조회"""
        try:
            result = subprocess.run(
                ["adb", "devices"],
                capture_output=True,
                text=True,
                timeout=10
            )

            devices = []
            lines = result.stdout.strip().split('\n')[1:]

            for line in lines:
                if '\tdevice' in line:
                    device_id = line.split('\t')[0]
                    devices.append(device_id)

            return devices

        except Exception as e:
            self.logger.error(f"디바이스 목록 조회 실패: {e}")
            return []

    def test_version_detection(self, device_ids: List[str]) -> Dict[str, UIVersion]:
        """UI 버전 감지 테스트"""
        print("\n" + "="*80)
        print("1단계: UI 버전 감지 테스트")
        print("="*80 + "\n")

        version_map = {}

        for i, device_id in enumerate(device_ids, 1):
            print(f"[{i}/{len(device_ids)}] {device_id} 버전 감지 중...")

            # NekoBox 실행
            subprocess.run(
                ["adb", "-s", device_id, "shell", "am", "start", "-n",
                 "moe.nb4a/io.nekohasekai.sagernet.ui.MainActivity"],
                capture_output=True,
                timeout=10
            )

            time.sleep(3)

            # 버전 감지
            version = self.profile_manager._detect_ui_version(device_id)
            version_map[device_id] = version

            print(f"  감지 결과: {version.value}")

        # 버전별 통계
        print("\n" + "-"*80)
        print("버전 감지 통계:")

        version_counts = {}
        for version in version_map.values():
            version_counts[version] = version_counts.get(version, 0) + 1

        for version, count in version_counts.items():
            print(f"  {version.value}: {count}대")

        return version_map

    def test_profile_creation(
        self,
        device_ids: List[str],
        version_map: Dict[str, UIVersion]
    ) -> Dict[str, bool]:
        """프로필 생성 테스트"""
        print("\n" + "="*80)
        print("2단계: 프로필 생성 테스트")
        print("="*80 + "\n")

        # 테스트 프로필 (실제 서버 정보 사용)
        test_profile = ProxyProfile(
            name="TestAutoProfile",
            proxy_type="socks",
            server="211.254.24.120",
            port=4020,
            username="nicegolf",
            password="1234"
        )

        print(f"테스트 프로필:")
        print(f"  이름: {test_profile.name}")
        print(f"  서버: {test_profile.server}:{test_profile.port}")
        print()

        results = {}

        for i, device_id in enumerate(device_ids, 1):
            version = version_map.get(device_id, UIVersion.UNKNOWN)
            print(f"[{i}/{len(device_ids)}] {device_id} ({version.value}) 프로필 생성 중...")

            try:
                success = self.profile_manager.configure_proxy_profile(
                    device_id,
                    test_profile
                )
                results[device_id] = success

                if success:
                    print(f"  ✅ 성공")
                else:
                    print(f"  ❌ 실패")

            except Exception as e:
                print(f"  ❌ 예외: {e}")
                results[device_id] = False

            # 다음 디바이스로 넘어가기 전 대기
            time.sleep(2)

        return results

    def analyze_results(
        self,
        version_map: Dict[str, UIVersion],
        results: Dict[str, bool]
    ):
        """결과 분석 및 출력"""
        print("\n" + "="*80)
        print("3단계: 결과 분석")
        print("="*80 + "\n")

        # 전체 통계
        total_devices = len(results)
        success_count = sum(results.values())
        fail_count = total_devices - success_count

        print(f"전체 통계:")
        print(f"  총 디바이스: {total_devices}대")
        print(f"  성공: {success_count}대 ({success_count/total_devices*100:.1f}%)")
        print(f"  실패: {fail_count}대 ({fail_count/total_devices*100:.1f}%)")
        print()

        # 버전별 통계
        version_stats = {}
        for device_id, success in results.items():
            version = version_map.get(device_id, UIVersion.UNKNOWN)

            if version not in version_stats:
                version_stats[version] = {'total': 0, 'success': 0, 'fail': 0}

            version_stats[version]['total'] += 1
            if success:
                version_stats[version]['success'] += 1
            else:
                version_stats[version]['fail'] += 1

        print(f"버전별 통계:")
        for version, stats in version_stats.items():
            success_rate = stats['success'] / stats['total'] * 100 if stats['total'] > 0 else 0
            print(f"  {version.value}:")
            print(f"    총: {stats['total']}대")
            print(f"    성공: {stats['success']}대 ({success_rate:.1f}%)")
            print(f"    실패: {stats['fail']}대")

        # 실패한 디바이스 목록
        if fail_count > 0:
            print(f"\n실패한 디바이스:")
            for device_id, success in results.items():
                if not success:
                    version = version_map.get(device_id, UIVersion.UNKNOWN)
                    print(f"  - {device_id} ({version.value})")

    def run_full_test(self):
        """전체 테스트 실행"""
        print("=" * 80)
        print("NekoBox 다중 UI 버전 지원 테스트")
        print("=" * 80)

        # 디바이스 목록 가져오기
        device_ids = self.get_connected_devices()

        if not device_ids:
            print("\n[ERROR] 연결된 디바이스가 없습니다!")
            return

        print(f"\n[INFO] {len(device_ids)}대 디바이스 발견")
        for i, device_id in enumerate(device_ids, 1):
            print(f"  [{i}] {device_id}")

        # 사용자 확인
        print("\n[WARNING] 이 테스트는 실제 프로필을 생성합니다.")
        confirm = input("계속하시겠습니까? (y/n): ").strip().lower()

        if confirm != 'y':
            print("\n테스트 취소됨")
            return

        # 1단계: 버전 감지
        version_map = self.test_version_detection(device_ids)

        # 2단계: 프로필 생성
        results = self.test_profile_creation(device_ids, version_map)

        # 3단계: 결과 분석
        self.analyze_results(version_map, results)

        print("\n" + "="*80)
        print("테스트 완료!")
        print("="*80)


def main():
    """메인 실행 함수"""
    tester = MultiVersionTester()
    tester.run_full_test()


if __name__ == "__main__":
    main()