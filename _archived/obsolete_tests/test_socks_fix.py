"""
SOCKS 선택 수정 테스트
IP 설정까지 완료되는지 확인
"""

import sys
import logging
from pathlib import Path

# 프로젝트 루트를 Python 경로에 추가
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root / 'src'))

from nekobox.hybrid_nekobox_profile_creator import HybridNekoBoxProfileCreator, SimpleProxyProfile

# 로깅 설정
logging.basicConfig(
    level=logging.INFO,
    format='%(levelname)s:%(name)s:%(message)s'
)

def main():
    device_id = "988954364953444545"

    print("=" * 70)
    print("SOCKS 선택 수정 테스트")
    print("=" * 70)
    print(f"Device: {device_id}\n")

    # 프로필 생성기 초기화
    creator = HybridNekoBoxProfileCreator(device_id)

    # 테스트 프로필 (ip.txt의 첫 번째 IP 사용)
    test_profile = SimpleProxyProfile(
        name="PhoneBoard_Test_IP",
        server="211.254.24.43",
        port=4043,
        username="nicegolf",
        password="1234"
    )

    print(f"\n[TEST] 프로필 생성 시작...")
    print(f"  서버: {test_profile.server}:{test_profile.port}")
    print(f"  인증: {test_profile.username} / {test_profile.password}")
    print()

    # 프로필 생성
    success, profile_name = creator.create_profile(test_profile)

    if success:
        print(f"\n[SUCCESS] ✅ 프로필 생성 성공!")
        print(f"  생성된 프로필: {profile_name}")
        print("\n이제 NekoBox 앱에서 프로필이 보이고, Connect 버튼을 눌러 연결할 수 있습니다.")
    else:
        print(f"\n[FAIL] ❌ 프로필 생성 실패")
        print("  UI 덤프를 확인하여 어디서 실패했는지 분석하세요.")

    print("\n" + "=" * 70)


if __name__ == "__main__":
    main()
