"""
NekoBox SOCKS5 프로필 생성 - 디바이스 988b19394652323039 (3039)
기존 nekobox_profile_manager.py를 활용한 자동화 스크립트
"""

import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from nekobox.nekobox_profile_manager import NekoBoxProfileManager, ProxyProfile
from adapters.app_logger import AppLogger


def main():
    """메인 실행 함수"""
    print("=" * 70)
    print("NekoBox SOCKS5 프로필 자동 생성 - 디바이스 3039")
    print("=" * 70)

    # Logger 초기화
    logger = AppLogger()

    # NekoBoxProfileManager 초기화
    profile_manager = NekoBoxProfileManager(logger)

    # 대상 디바이스
    device_id = "988b19394652323039"

    # 프로필 정보
    profile = ProxyProfile(
        name="SOCKS5_211.254.24.43",
        proxy_type="socks",
        server="211.254.24.43",
        port=4020,
        username="nicegolf",
        password="1234"
    )

    print(f"\n[DEVICE] {device_id}")
    print(f"[PROFILE] {profile.name}")
    print(f"  - Type: {profile.proxy_type.upper()}")
    print(f"  - Server: {profile.server}:{profile.port}")
    print(f"  - Username: {profile.username}")
    print(f"  - Password: {'*' * len(profile.password)}")
    print()

    # 프로필 생성 시작
    logger.info("=" * 60)
    logger.info(f"[START] 프로필 생성 시작: {device_id}")
    logger.info("=" * 60)

    try:
        success = profile_manager.configure_proxy_profile(
            device_id=device_id,
            profile=profile,
            method="ui_automator"
        )

        print()
        print("=" * 70)
        if success:
            print("[SUCCESS] NekoBox SOCKS5 profile created!")
            print(f"   Device: {device_id[-4:]}")
            print(f"   Server: {profile.server}:{profile.port}")
            logger.info("[SUCCESS] Profile creation completed")
        else:
            print("[FAILED] Profile creation failed")
            print("   Check logs for details")
            logger.error("[FAILED] Profile creation failed")
        print("=" * 70)

        return success

    except Exception as e:
        print()
        print("=" * 70)
        print(f"[EXCEPTION] Error occurred: {e}")
        print("=" * 70)
        logger.error(f"[EXCEPTION] Exception during profile creation: {e}")
        return False


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
