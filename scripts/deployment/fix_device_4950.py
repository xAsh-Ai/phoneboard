"""
Device 4950 NekoBox 프로필 수정 스크립트
NekoBoxProfileManagerV2를 사용하여 자동화
"""

import sys
sys.path.insert(0, 'src')

from adapters.app_logger import AppLogger
from nekobox.nekobox_profile_manager_v2 import NekoBoxProfileManagerV2
from nekobox.ui_strategies import ProxyProfile

def fix_device_4950():
    """Device 4950의 잘못된 프로필 수정"""

    device_id = "98891a424446354950"
    logger = AppLogger()
    manager = NekoBoxProfileManagerV2(logger)

    print("=" * 80)
    print(f"[FIX] Device 4950 NekoBox 프로필 수정")
    print("=" * 80)

    # 올바른 프로필 정보
    profile = ProxyProfile(
        name="SOCKS5_211.254.24.43",
        proxy_type="socks",
        server="211.254.24.43",
        port=4020,
        username="nicegolf",
        password="1234"
    )

    print(f"\n[INFO] 타겟 프로필:")
    print(f"  - 서버: {profile.server}:{profile.port}")
    print(f"  - 타입: {profile.proxy_type.upper()}")
    print(f"  - 계정: {profile.username}")

    print(f"\n[START] Device {device_id} 프로필 구성 시작...")

    success = manager.configure_proxy_profile(
        device_id=device_id,
        profile=profile,
        method="ui_automator"
    )

    print("\n" + "=" * 80)
    if success:
        print("[SUCCESS] ✅ 프로필 구성 성공!")
        print(f"[VERIFY] 이제 NekoBox에서 프로필을 확인하세요:")
        print(f"  예상 결과: {profile.server}:{profile.port}")
    else:
        print("[FAILED] ❌ 프로필 구성 실패")
        print("[DEBUG] 로그를 확인하여 원인을 파악하세요")
    print("=" * 80)

    return success

if __name__ == "__main__":
    fix_device_4950()
