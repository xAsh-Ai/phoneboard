"""
수정된 profile creator 테스트
"""
import sys
from pathlib import Path

# 프로젝트 루트를 sys.path에 추가
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))
sys.path.insert(0, str(project_root / "src"))

from nekobox.hybrid_nekobox_profile_creator import HybridNekoBoxProfileCreator
from utils.simple_proxy import SimpleProxyProfile

# 테스트할 디바이스 (끝자리 4545)
DEVICE_ID = "988954364953444545"

# 테스트 프로필
profile = SimpleProxyProfile(
    name="PhoneBoard_Test",
    server="211.254.24.43",
    port=4043,
    username="nicegolf",
    password="1234"
)

print("=" * 80)
print("수정된 Profile Creator 테스트")
print("=" * 80)
print(f"디바이스: {DEVICE_ID}")
print(f"프로필: {profile.name}")
print(f"서버: {profile.server}:{profile.port}")
print("=" * 80)
print()

# Profile Creator 생성
creator = HybridNekoBoxProfileCreator(DEVICE_ID)

# 프로필 생성
success, result = creator.create_profile(profile)

print()
print("=" * 80)
if success:
    print(f"✓ 프로필 생성 성공!")
    print(f"  프로필 이름: {result}")
else:
    print(f"✗ 프로필 생성 실패")
print("=" * 80)
