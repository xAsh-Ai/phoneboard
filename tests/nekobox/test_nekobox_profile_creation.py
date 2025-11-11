"""
NekoBox 프로필 생성 테스트 (단계별)
"""

import time
from adapters.app_logger import AppLogger
from nekobox_profile_manager import NekoBoxProfileManager, ProxyProfile

def test_profile_creation():
    """프로필 생성 단계별 테스트"""

    device_id = "988919484344525849"
    logger = AppLogger()
    manager = NekoBoxProfileManager(logger)

    print("=" * 80)
    print("[TEST] NekoBox 프로필 생성 단계별 테스트")
    print("=" * 80)

    # Step 1: NekoBox 초기화
    print("\n[STEP 1] NekoBox 앱 데이터 초기화...")
    import subprocess
    result = subprocess.run(
        ["adb", "-s", device_id, "shell", "pm", "clear", "moe.nb4a"],
        capture_output=True,
        text=True
    )

    if result.returncode == 0:
        print("  [OK] NekoBox 초기화 성공")
    else:
        print(f"  [FAIL] NekoBox 초기화 실패: {result.stderr}")
        return

    time.sleep(2)

    # Step 2: NekoBox 실행
    print("\n[STEP 2] NekoBox 실행...")
    if manager._launch_nekobox(device_id):
        print("  [OK] NekoBox 실행 성공")
    else:
        print("  [FAIL] NekoBox 실행 실패")
        return

    time.sleep(5)  # UI 로딩 대기

    # Step 3: 프로필 객체 생성
    print("\n[STEP 3] 프로필 객체 생성...")
    profile = ProxyProfile(
        name="Test_Profile",
        proxy_type="socks",
        server="211.254.26.175",
        port=5075,
        username="nicegolf",
        password="1234"
    )
    print(f"  [OK] 프로필: {profile.name}")
    print(f"       서버: {profile.server}:{profile.port}")

    # Step 4: UI Automator를 통한 프로필 구성
    print("\n[STEP 4] UI Automator 프로필 구성 시도...")
    success = manager.configure_proxy_profile(
        device_id,
        profile,
        method="ui_automator"
    )

    if success:
        print("  [OK] 프로필 구성 성공!")
    else:
        print("  [FAIL] 프로필 구성 실패")

        # 디버깅: UI 스크린샷
        print("\n[DEBUG] 현재 화면 스크린샷 촬영...")
        subprocess.run(
            ["adb", "-s", device_id, "exec-out", "screencap", "-p"],
            stdout=open("nekobox_debug.png", "wb"),
            stderr=subprocess.DEVNULL
        )
        print("  [OK] 스크린샷 저장: nekobox_debug.png")

    print("\n" + "=" * 80)
    print(f"[RESULT] 테스트 {'성공' if success else '실패'}")
    print("=" * 80)


if __name__ == "__main__":
    test_profile_creation()
