"""
NekoBox 빠른 설정 테스트 - 1대 디바이스
"""

from adapters.app_logger import AppLogger
from phoneboard_manager import PhoneBoardManager
from nekobox_profile_manager import NekoBoxProfileManager, ProxyProfile
from nekobox_vpn_controller import NekoBoxVPNController, VPNStatus

def main():
    logger = AppLogger()
    phoneboard = PhoneBoardManager(logger)

    print("=" * 60)
    print("[TEST] NekoBox 설정 빠른 테스트")
    print("=" * 60)

    # 연결된 디바이스 확인
    device_ids = phoneboard.scan_devices()

    if not device_ids:
        print("[ERROR] 연결된 디바이스가 없습니다!")
        return

    print(f"\n[DEVICE] {len(device_ids)}대 디바이스 발견")

    # 첫 번째 디바이스만 테스트
    test_device = device_ids[0]
    print(f"[TEST] 테스트 디바이스: {test_device}")

    # 프록시 프로필 설정
    proxy_profile = ProxyProfile(
        name="PhoneBoard_Test",
        proxy_type="socks",
        server="211.241.190.9",
        port=1080
    )

    print(f"\n[PROFILE] 프록시 설정:")
    print(f"  이름: {proxy_profile.name}")
    print(f"  타입: {proxy_profile.proxy_type}")
    print(f"  서버: {proxy_profile.server}:{proxy_profile.port}")

    # Step 1: 프로필 구성 테스트
    print("\n" + "=" * 60)
    print("[STEP 1] 프로필 구성 테스트")
    print("=" * 60)

    profile_manager = NekoBoxProfileManager(logger)

    print(f"[TEST] {test_device} 프로필 구성 중...")
    success = profile_manager.configure_proxy_profile(test_device, proxy_profile)

    if success:
        print(f"[OK] 프로필 구성 성공!")
    else:
        print(f"[FAIL] 프로필 구성 실패")
        print("[INFO] 수동으로 NekoBox 앱을 확인해주세요")
        return

    # Step 2: VPN 활성화 테스트
    print("\n" + "=" * 60)
    print("[STEP 2] VPN 활성화 테스트")
    print("=" * 60)

    vpn_controller = NekoBoxVPNController(logger)

    print(f"[TEST] {test_device} VPN 활성화 중...")
    success = vpn_controller.activate_vpn(test_device, timeout=30)

    if success:
        print(f"[OK] VPN 활성화 성공!")
    else:
        print(f"[FAIL] VPN 활성화 실패")
        print("[INFO] 수동으로 NekoBox 앱을 확인해주세요")
        return

    # Step 3: VPN 상태 확인
    print("\n" + "=" * 60)
    print("[STEP 3] VPN 상태 확인")
    print("=" * 60)

    import time
    time.sleep(3)  # VPN 안정화 대기

    vpn_status = vpn_controller.get_vpn_status(test_device)
    print(f"[STATUS] VPN 상태: {vpn_status.value}")

    if vpn_status == VPNStatus.CONNECTED:
        print(f"[OK] VPN 연결 확인!")
    else:
        print(f"[WARNING] VPN 연결 상태 불명확")

    # Step 4: 네트워크 연결 테스트
    print("\n" + "=" * 60)
    print("[STEP 4] 네트워크 연결 테스트")
    print("=" * 60)

    import subprocess

    print(f"[TEST] {test_device} Ping 테스트 (8.8.8.8)...")
    result = subprocess.run(
        ['adb', '-s', test_device, 'shell', 'ping', '-c', '3', '-W', '2', '8.8.8.8'],
        capture_output=True,
        text=True,
        timeout=15
    )

    if result.returncode == 0:
        print(f"[OK] 네트워크 연결 정상!")
        print(f"[OUTPUT] {result.stdout.strip()}")
    else:
        print(f"[FAIL] 네트워크 연결 실패")
        print(f"[ERROR] {result.stderr.strip()}")

    # 최종 결과
    print("\n" + "=" * 60)
    print("[SUMMARY] 테스트 결과")
    print("=" * 60)
    print(f"[1] 프로필 구성: {'OK' if success else 'FAIL'}")
    print(f"[2] VPN 활성화: {'OK' if success else 'FAIL'}")
    print(f"[3] VPN 상태: {vpn_status.value}")
    print(f"[4] 네트워크 연결: {'OK' if result.returncode == 0 else 'FAIL'}")
    print("=" * 60)

    if vpn_status == VPNStatus.CONNECTED and result.returncode == 0:
        print("\n[SUCCESS] NekoBox 설정 테스트 성공!")
        print("[READY] 다른 15대 디바이스도 설정 가능합니다")

        print("\n[NEXT] 전체 디바이스 설정:")
        print("  python test_nekobox_all_devices.py")
    else:
        print("\n[WARNING] 일부 테스트 실패")
        print("[INFO] 디바이스를 확인해주세요")


if __name__ == "__main__":
    main()
