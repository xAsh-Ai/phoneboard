"""
WiFi 연결 문제 수정 후 테스트 스크립트
개선된 WiFi 자동 연결 시스템과 네트워크 연결 매니저를 테스트합니다.
"""

from __future__ import annotations
import time
from pathlib import Path
from typing import Dict, List

from adapters.app_logger import AppLogger
from phoneboard_manager import PhoneBoardManager
from wifi_auto_connector import WiFiAutoConnector, setup_network_for_phoneboard
from network_connection_manager import NetworkConnectionManager, setup_phoneboard_network


class WiFiConnectionTester:
    """WiFi 연결 개선 사항 테스트"""

    def __init__(self):
        self.logger = AppLogger()
        self.phoneboard = PhoneBoardManager(self.logger)
        self.test_results = {}

    def run_all_tests(self, device_ids: List[str]):
        """전체 테스트 실행"""
        print("\n" + "="*70)
        print("🧪 WiFi 연결 문제 수정 테스트")
        print("="*70)

        if not device_ids:
            print("\n❌ 테스트할 디바이스가 없습니다!")
            return

        # 테스트 대상 디바이스 (처음 3대만)
        test_devices = device_ids[:3]
        print(f"\n📱 테스트 대상: {len(test_devices)}대 디바이스")
        for i, device_id in enumerate(test_devices, 1):
            print(f"   [{i}] {device_id}")

        # 테스트 1: 개선된 WiFi 자동 연결 시스템
        print("\n" + "="*70)
        print("테스트 1: 개선된 WiFi 자동 연결 시스템")
        print("="*70)
        self._test_improved_wifi_connector(test_devices)

        # 테스트 2: 우선순위 기반 네트워크 연결 매니저
        print("\n" + "="*70)
        print("테스트 2: 우선순위 기반 네트워크 연결 매니저")
        print("="*70)
        self._test_priority_network_manager(test_devices)

        # 테스트 3: 연결 안정성 확인
        print("\n" + "="*70)
        print("테스트 3: 연결 안정성 확인 (30초 대기)")
        print("="*70)
        self._test_connection_stability(test_devices)

        # 최종 결과
        self._print_final_results()

    def _test_improved_wifi_connector(self, device_ids: List[str]):
        """개선된 WiFi 자동 연결 시스템 테스트"""
        try:
            connector = WiFiAutoConnector(self.logger)

            print("\n📡 WiFi 자동 연결 시작...")
            start_time = time.time()

            results = connector.setup_network_for_all_devices(device_ids)

            elapsed = time.time() - start_time
            success_count = sum(results.values())

            self.test_results['wifi_connector'] = {
                'success_count': success_count,
                'total_count': len(device_ids),
                'success_rate': success_count / len(device_ids) * 100,
                'elapsed_time': elapsed,
                'results': results
            }

            print(f"\n✅ 테스트 완료 (소요시간: {elapsed:.1f}초)")
            print(f"📊 성공률: {success_count}/{len(device_ids)}대 ({success_count/len(device_ids)*100:.1f}%)")

            for device_id, success in results.items():
                status = "✅ 성공" if success else "❌ 실패"
                print(f"   {device_id[:10]}: {status}")

        except Exception as e:
            print(f"\n❌ 테스트 실패: {e}")
            self.test_results['wifi_connector'] = {'error': str(e)}

    def _test_priority_network_manager(self, device_ids: List[str]):
        """우선순위 기반 네트워크 연결 매니저 테스트"""
        try:
            manager = NetworkConnectionManager(self.logger)

            print("\n🔗 우선순위 기반 네트워크 연결 시작...")
            print("   우선순위 1: USB 역방향 테더링")
            print("   우선순위 2: 기존 WiFi 연결 확인")
            print("   우선순위 3: PC WiFi 핫스팟")
            print("   우선순위 4: 외부 WiFi 검색")

            start_time = time.time()

            results = manager.setup_network_for_phoneboard(device_ids)

            elapsed = time.time() - start_time
            success_count = sum(results.values())

            self.test_results['network_manager'] = {
                'success_count': success_count,
                'total_count': len(device_ids),
                'success_rate': success_count / len(device_ids) * 100,
                'elapsed_time': elapsed,
                'results': results
            }

            print(f"\n✅ 테스트 완료 (소요시간: {elapsed:.1f}초)")
            print(f"📊 성공률: {success_count}/{len(device_ids)}대 ({success_count/len(device_ids)*100:.1f}%)")

            for device_id, success in results.items():
                status = "✅ 성공" if success else "❌ 실패"
                print(f"   {device_id[:10]}: {status}")

            # 정리
            manager.cleanup()

        except Exception as e:
            print(f"\n❌ 테스트 실패: {e}")
            self.test_results['network_manager'] = {'error': str(e)}

    def _test_connection_stability(self, device_ids: List[str]):
        """연결 안정성 테스트"""
        try:
            print("\n⏱️ 30초 동안 연결 상태 모니터링...")

            stability_results = {}

            for device_id in device_ids:
                checks = []
                for i in range(3):  # 3회 확인 (10초 간격)
                    print(f"   [{i+1}/3] {device_id[:10]} 확인 중...")

                    # 인터넷 연결 확인
                    ping_result = self.phoneboard._adb_command(
                        device_id,
                        ['shell', 'ping', '-c', '1', '-W', '3', '8.8.8.8']
                    )
                    checks.append(ping_result.returncode == 0)

                    if i < 2:  # 마지막이 아니면 대기
                        time.sleep(10)

                # 안정성 계산
                success_rate = sum(checks) / len(checks) * 100
                stability_results[device_id] = {
                    'checks': checks,
                    'success_rate': success_rate,
                    'stable': success_rate >= 66.7  # 3회 중 2회 이상 성공
                }

            self.test_results['stability'] = stability_results

            print(f"\n✅ 안정성 테스트 완료")
            print(f"📊 결과:")

            for device_id, result in stability_results.items():
                stable = "✅ 안정" if result['stable'] else "⚠️ 불안정"
                print(f"   {device_id[:10]}: {stable} ({result['success_rate']:.0f}% 성공)")

        except Exception as e:
            print(f"\n❌ 안정성 테스트 실패: {e}")
            self.test_results['stability'] = {'error': str(e)}

    def _print_final_results(self):
        """최종 결과 출력"""
        print("\n" + "="*70)
        print("📊 최종 테스트 결과")
        print("="*70)

        # WiFi 자동 연결 결과
        wifi_test = self.test_results.get('wifi_connector', {})
        if 'error' not in wifi_test and wifi_test:
            print(f"\n✅ WiFi 자동 연결 시스템:")
            print(f"   성공률: {wifi_test['success_rate']:.1f}%")
            print(f"   소요시간: {wifi_test['elapsed_time']:.1f}초")
        elif 'error' in wifi_test:
            print(f"\n❌ WiFi 자동 연결 시스템: 오류 발생")

        # 네트워크 매니저 결과
        network_test = self.test_results.get('network_manager', {})
        if 'error' not in network_test and network_test:
            print(f"\n✅ 네트워크 연결 매니저:")
            print(f"   성공률: {network_test['success_rate']:.1f}%")
            print(f"   소요시간: {network_test['elapsed_time']:.1f}초")
        elif 'error' in network_test:
            print(f"\n❌ 네트워크 연결 매니저: 오류 발생")

        # 안정성 결과
        stability_test = self.test_results.get('stability', {})
        if 'error' not in stability_test and stability_test:
            stable_count = sum(1 for r in stability_test.values() if r.get('stable', False))
            total_count = len(stability_test)
            print(f"\n✅ 연결 안정성:")
            print(f"   안정적인 디바이스: {stable_count}/{total_count}대")
        elif 'error' in stability_test:
            print(f"\n❌ 연결 안정성: 오류 발생")

        # 종합 평가
        print(f"\n" + "="*70)
        print("🎯 종합 평가")
        print("="*70)

        total_score = 0
        max_score = 0

        # WiFi 점수 (40점)
        if 'error' not in wifi_test and wifi_test:
            wifi_score = wifi_test['success_rate'] * 0.4
            total_score += wifi_score
        max_score += 40

        # 네트워크 매니저 점수 (40점)
        if 'error' not in network_test and network_test:
            network_score = network_test['success_rate'] * 0.4
            total_score += network_score
        max_score += 40

        # 안정성 점수 (20점)
        if 'error' not in stability_test and stability_test:
            stable_count = sum(1 for r in stability_test.values() if r.get('stable', False))
            total_count = len(stability_test)
            stability_score = (stable_count / total_count * 100) * 0.2 if total_count > 0 else 0
            total_score += stability_score
        max_score += 20

        # 등급 계산
        percentage = (total_score / max_score * 100) if max_score > 0 else 0

        if percentage >= 90:
            grade = "🟢 우수 (A+)"
        elif percentage >= 80:
            grade = "🟢 우수 (A)"
        elif percentage >= 70:
            grade = "🟡 양호 (B)"
        elif percentage >= 60:
            grade = "🟠 보통 (C)"
        else:
            grade = "🔴 개선 필요 (D)"

        print(f"\n🎯 종합 점수: {total_score:.1f}/{max_score} ({percentage:.1f}%)")
        print(f"📈 등급: {grade}")

        # 권장사항
        print(f"\n💡 권장사항:")

        if percentage >= 80:
            print("   ✅ WiFi 연결 시스템이 정상적으로 작동합니다")
            print("   📋 이제 전체 16대 디바이스로 확장 테스트를 진행하세요")
        elif percentage >= 60:
            print("   ⚠️ 일부 디바이스에서 연결 문제가 있습니다")
            print("   📋 진단 스크립트를 실행하여 상세 원인을 파악하세요:")
            print("      python diagnose_wifi_issue.py")
        else:
            print("   ❌ WiFi 연결에 심각한 문제가 있습니다")
            print("   📋 다음 단계를 수행하세요:")
            print("      1. python diagnose_wifi_issue.py 실행")
            print("      2. 진단 결과에 따라 문제 해결")
            print("      3. USB 역방향 테더링 사용 권장")

        print(f"\n" + "="*70)

        # 결과 저장
        import json
        output_file = Path("./wifi_test_results.json")
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(self.test_results, f, indent=2, ensure_ascii=False, default=str)

        print(f"💾 테스트 결과가 저장되었습니다: {output_file}")


def main():
    """메인 실행 함수"""
    from adapters.app_logger import AppLogger
    from phoneboard_manager import PhoneBoardManager

    logger = AppLogger()
    phoneboard = PhoneBoardManager(logger)

    print("🧪 WiFi 연결 개선 사항 테스트 시스템")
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

    # 테스트 시작
    tester = WiFiConnectionTester()
    tester.run_all_tests(devices)


if __name__ == "__main__":
    main()
