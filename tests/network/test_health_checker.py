"""
Profile Health Checker 테스트
"""

from src.monitoring.profile_health_checker import ProfileHealthChecker


def test_health_check():
    """건강 체크 테스트 (자동 복구 비활성화)"""
    print("\n" + "=" * 80)
    print("TESTING PROFILE HEALTH CHECKER (DRY RUN)")
    print("=" * 80)

    profile_config = {
        'server': '211.254.24.43',
        'port': 4020,
        'username': 'nicegolf',
        'password': '1234'
    }

    checker = ProfileHealthChecker(profile_config=profile_config)

    # 자동 복구 비활성화 모드로 실행
    results = checker.run_health_check(auto_restore=False)

    print("\n[TEST RESULTS]")
    print(f"  Total devices scanned: {results['total_devices']}")
    print(f"  Healthy profiles: {len(results['healthy'])}")
    print(f"  Missing profiles: {len(results['missing'])}")

    if results['total_devices'] > 0:
        success_rate = (len(results['healthy']) / results['total_devices']) * 100
        print(f"  Success rate: {success_rate:.1f}%")

    return results


if __name__ == '__main__':
    test_health_check()
