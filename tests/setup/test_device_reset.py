"""
Google Detection Evasion - Device Reset Test Script
디바이스 초기화 테스트 (구글 탐지 회피용)

사용 시나리오:
1. Google 2FA/본인인증 뜨면 이 스크립트 실행
2. 디바이스 완전 초기화
3. 새 IP + 새 계정으로 재시작
"""

import sys
from pathlib import Path

project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from src.youtube.google_detection_evasion import (
    DeviceResetManager,
    ResetConfig,
    VPNRotationStrategy
)
from src.youtube.account_manager import AccountManager
from adapters.app_logger import AppLogger
import subprocess


def get_connected_devices() -> list[str]:
    """연결된 디바이스 목록 가져오기"""
    result = subprocess.run(
        ["adb", "devices"],
        capture_output=True,
        text=True
    )

    device_lines = [line for line in result.stdout.split('\n')
                   if '\tdevice' in line]
    device_ids = [line.split('\t')[0] for line in device_lines]

    return device_ids


def test_single_device_reset():
    """단일 디바이스 초기화 테스트"""
    logger = AppLogger()

    print("=" * 60)
    print("🔄 디바이스 완전 초기화 테스트")
    print("🎯 목표: 구글 탐지 회피")
    print("=" * 60)

    # 연결된 디바이스 확인
    devices = get_connected_devices()

    if not devices:
        print("\n❌ 연결된 디바이스가 없습니다.")
        return False

    print(f"\n📱 연결된 디바이스: {len(devices)}대")
    for i, device_id in enumerate(devices, 1):
        print(f"   {i}. {device_id}")

    # 테스트 디바이스 선택
    choice = input(f"\n초기화할 디바이스 번호 (1-{len(devices)}): ").strip()
    try:
        idx = int(choice) - 1
        if idx < 0 or idx >= len(devices):
            print("❌ 잘못된 선택입니다.")
            return False
        test_device = devices[idx]
    except ValueError:
        print("❌ 숫자를 입력하세요.")
        return False

    print(f"\n✅ 선택된 디바이스: {test_device}")

    # VPN 프로필 입력
    print("\n📝 VPN 프로필 정보:")
    vpn_profile = input("   새 VPN 프로필 이름: ").strip()

    if not vpn_profile:
        print("⚠️ VPN 프로필을 입력하지 않았습니다. 기본값 사용: US-Server-01")
        vpn_profile = "US-Server-01"

    # 새 계정 정보
    print("\n📝 새 Google 계정 정보:")
    new_account = input("   새 계정 이메일: ").strip()

    if not new_account:
        print("❌ 계정 이메일을 입력해야 합니다.")
        return False

    # 쿨다운 시간
    print("\n⏱️ 쿨다운 설정:")
    print("   (Google 탐지를 피하기 위한 대기 시간)")
    cooldown_input = input("   쿨다운 시간(초) [기본: 300]: ").strip()

    try:
        cooldown = int(cooldown_input) if cooldown_input else 300
    except ValueError:
        cooldown = 300

    # 최종 확인
    print("\n" + "=" * 60)
    print("📋 초기화 설정 확인:")
    print(f"   디바이스: {test_device}")
    print(f"   VPN 프로필: {vpn_profile}")
    print(f"   새 계정: {new_account}")
    print(f"   쿨다운: {cooldown}초 ({cooldown // 60}분)")
    print("=" * 60)

    confirm = input("\n⚠️  계속 진행하시겠습니까? (y/n): ").strip().lower()

    if confirm != 'y':
        print("❌ 초기화 취소됨")
        return False

    # 초기화 실행
    manager = DeviceResetManager(logger)

    config = ResetConfig(
        device_id=test_device,
        new_vpn_profile=vpn_profile,
        new_account_email=new_account,
        cooldown_seconds=cooldown,
        randomize_timing=True
    )

    print("\n🚀 초기화 시작...\n")

    success = manager.reset_device_completely(config)

    if success:
        print("\n" + "=" * 60)
        print("✅ 디바이스 초기화 완료!")
        print(f"🆕 새 계정으로 로그인 가능: {new_account}")
        print(f"🔐 VPN 프로필: {vpn_profile}")
        print("\n💡 다음 단계:")
        print("   1. test_browser_youtube.py 실행")
        print("   2. 새 계정으로 로그인 시도")
        print("=" * 60)
        return True
    else:
        print("\n❌ 디바이스 초기화 실패")
        print("💡 로그를 확인하여 문제를 진단하세요.")
        return False


def test_vpn_rotation():
    """VPN 로테이션 전략 테스트"""
    print("=" * 60)
    print("🔐 VPN 로테이션 전략 테스트")
    print("=" * 60)

    # 예제 VPN 프로필 리스트
    available_profiles = [
        "US-Server-01",
        "US-Server-02",
        "JP-Server-01",
        "JP-Server-02",
        "KR-Server-01",
        "SG-Server-01",
    ]

    print(f"\n📋 사용 가능한 VPN 프로필: {len(available_profiles)}개")
    for profile in available_profiles:
        print(f"   - {profile}")

    strategy = VPNRotationStrategy(available_profiles)

    # 테스트 계정 리스트
    test_accounts = [
        "account1@gmail.com",
        "account2@gmail.com",
        "account3@gmail.com",
        "account4@gmail.com",
    ]

    print(f"\n📝 테스트 계정: {len(test_accounts)}개")

    print("\n🔄 VPN 프로필 할당 시뮬레이션:")
    print("-" * 60)

    for account in test_accounts:
        profile = strategy.get_profile_for_account(account)
        if profile:
            print(f"✅ {account}")
            print(f"   → VPN: {profile}")
        else:
            print(f"❌ {account}")
            print(f"   → 사용 가능한 VPN 없음")

    # 실패 시뮬레이션
    print("\n\n⚠️ 실패 시뮬레이션:")
    print("-" * 60)

    failed_profile = "US-Server-01"
    print(f"❌ {failed_profile} 실패 (Google 탐지됨)")
    strategy.mark_profile_failed(failed_profile)

    # 새 계정에 프로필 할당
    print("\n📝 새 계정에 VPN 할당:")
    new_account = "account5@gmail.com"
    profile = strategy.get_profile_for_account(new_account)

    if profile:
        print(f"✅ {new_account}")
        print(f"   → VPN: {profile}")
        print(f"   (실패한 {failed_profile}는 제외됨)")
    else:
        print(f"❌ {new_account}")
        print(f"   → 사용 가능한 VPN 없음")

    print("\n" + "=" * 60)
    print("✅ VPN 로테이션 전략 테스트 완료")
    print("=" * 60)


def test_account_ip_tracking():
    """계정-IP 바인딩 추적 테스트"""
    logger = AppLogger()
    manager = DeviceResetManager(logger)

    print("=" * 60)
    print("📊 계정-IP 바인딩 추적 테스트")
    print("=" * 60)

    # 테스트 데이터
    test_bindings = [
        ("account1@gmail.com", "US-Server-01", "988b19394652323039"),
        ("account2@gmail.com", "US-Server-02", "98891a424446354950"),
        ("account3@gmail.com", "JP-Server-01", "988954364953444545"),
    ]

    print("\n📝 바인딩 기록 생성:")
    print("-" * 60)

    for email, vpn, device in test_bindings:
        print(f"📌 {email}")
        print(f"   VPN: {vpn}")
        print(f"   Device: {device}")

        manager.track_account_ip_binding(email, vpn, device)

        print()

    # 바인딩 파일 확인
    tracking_file = Path("config/account_ip_tracking.json")

    if tracking_file.exists():
        print("\n✅ 바인딩 파일 생성 완료:")
        print(f"   {tracking_file}")

        import json
        with open(tracking_file, 'r', encoding='utf-8') as f:
            data = json.load(f)

        print("\n📋 저장된 바인딩 정보:")
        print(json.dumps(data, indent=2, ensure_ascii=False))
    else:
        print("\n❌ 바인딩 파일 생성 실패")

    print("\n" + "=" * 60)
    print("✅ 계정-IP 바인딩 추적 테스트 완료")
    print("=" * 60)


def interactive_menu():
    """대화형 메뉴"""
    print("=" * 60)
    print("🔄 Google Detection Evasion - 테스트 메뉴")
    print("=" * 60)
    print()
    print("테스트 모드 선택:")
    print("1. 단일 디바이스 완전 초기화 테스트")
    print("2. VPN 로테이션 전략 테스트")
    print("3. 계정-IP 바인딩 추적 테스트")
    print()

    choice = input("선택 (1-3): ").strip()

    if choice == '1':
        test_single_device_reset()
    elif choice == '2':
        test_vpn_rotation()
    elif choice == '3':
        test_account_ip_tracking()
    else:
        print("❌ 잘못된 선택입니다.")


if __name__ == "__main__":
    try:
        interactive_menu()
    except KeyboardInterrupt:
        print("\n\n⚠️ 테스트 중단됨")
    except Exception as e:
        print(f"\n❌ 오류 발생: {e}")
        import traceback
        traceback.print_exc()