"""
NekoBox 프로필 생성 테스트 스크립트
프로필 생성 실패 원인을 진단합니다
"""

import sys
from pathlib import Path

# src 디렉토리 추가
sys.path.insert(0, str(Path(__file__).parent / "src"))

from adapters.app_logger import AppLogger
from nekobox.nekobox_profile_manager import NekoBoxProfileManager, ProxyProfile
import subprocess
import logging

# 로그 레벨을 DEBUG로 설정
logging.basicConfig(
    level=logging.DEBUG,
    format='[%(asctime)s] [%(levelname)s] %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)

def check_nekobox_installed(device_id: str) -> bool:
    """NekoBox 앱 설치 확인"""
    print(f"\n[CHECK] {device_id} NekoBox 설치 확인...")

    result = subprocess.run(
        ["adb", "-s", device_id, "shell", "pm", "list", "packages", "moe.nb4a"],
        capture_output=True,
        text=True,
        timeout=10
    )

    if "moe.nb4a" in result.stdout:
        print(f"[OK] {device_id} NekoBox 설치됨")
        return True
    else:
        print(f"[ERROR] {device_id} NekoBox 미설치")
        return False

def test_ui_dump(device_id: str) -> bool:
    """UI 덤프 테스트"""
    print(f"\n[TEST] {device_id} UI 덤프 테스트...")

    # NekoBox 실행
    result = subprocess.run(
        ["adb", "-s", device_id, "shell", "am", "start", "-n", "moe.nb4a/io.nekohasekai.sagernet.ui.MainActivity"],
        capture_output=True,
        text=True,
        timeout=10
    )

    if result.returncode != 0:
        print(f"[ERROR] NekoBox 실행 실패: {result.stderr}")
        return False

    print(f"[OK] NekoBox 실행됨")

    import time
    time.sleep(3)  # UI 로딩 대기

    # UI 덤프
    result = subprocess.run(
        ["adb", "-s", device_id, "shell", "uiautomator", "dump", "/sdcard/window_dump.xml"],
        capture_output=True,
        text=True,
        timeout=10
    )

    if result.returncode == 0:
        print(f"[OK] UI 덤프 성공")

        # XML 파일 가져오기
        result = subprocess.run(
            ["adb", "-s", device_id, "pull", "/sdcard/window_dump.xml", f"./test_ui_{device_id[:8]}.xml"],
            capture_output=True,
            text=True,
            timeout=10
        )

        if result.returncode == 0:
            print(f"[OK] UI 덤프 파일 저장됨: test_ui_{device_id[:8]}.xml")

            # XML 파일 내용 확인
            xml_path = Path(f"./test_ui_{device_id[:8]}.xml")
            if xml_path.exists():
                print(f"[OK] XML 파일 크기: {xml_path.stat().st_size} bytes")

                # 첫 200자 출력
                content = xml_path.read_text(encoding='utf-8')
                print(f"[XML Preview] {content[:200]}...")
                return True
        else:
            print(f"[ERROR] XML 파일 가져오기 실패: {result.stderr}")
            return False
    else:
        print(f"[ERROR] UI 덤프 실패: {result.stderr}")
        return False

def test_profile_creation(device_id: str):
    """프로필 생성 테스트"""
    print(f"\n[TEST] {device_id} 프로필 생성 테스트...")

    logger = AppLogger()
    profile_manager = NekoBoxProfileManager(logger)

    # 테스트 프로필
    profile = ProxyProfile(
        name="TestProfile",
        proxy_type="socks",
        server="211.241.190.9",
        port=5009,
        username="nicegolf",
        password="1234"
    )

    print(f"[PROFILE] 테스트 프로필:")
    print(f"  이름: {profile.name}")
    print(f"  타입: {profile.proxy_type}")
    print(f"  서버: {profile.server}:{profile.port}")
    print(f"  인증: {profile.username}:****")

    # 프로필 생성 시도
    success = profile_manager.configure_proxy_profile(device_id, profile, method="ui_automator")

    if success:
        print(f"[SUCCESS] {device_id} 프로필 생성 성공!")
    else:
        print(f"[ERROR] {device_id} 프로필 생성 실패")

        # 로거의 모든 로그 출력
        print(f"\n[LOGS] 상세 로그:")
        for log in logger._logs:
            print(f"  {log}")

    return success

def main():
    """메인 실행 함수"""
    print("=" * 80)
    print("NekoBox 프로필 생성 진단 테스트")
    print("=" * 80)

    # 디바이스 목록 가져오기
    result = subprocess.run(
        ["adb", "devices"],
        capture_output=True,
        text=True
    )

    lines = result.stdout.strip().split('\n')[1:]
    device_ids = []

    for line in lines:
        if '\tdevice' in line:
            device_id = line.split('\t')[0]
            device_ids.append(device_id)

    if not device_ids:
        print("[ERROR] 연결된 디바이스가 없습니다!")
        return

    print(f"\n[DEVICES] {len(device_ids)}대 디바이스 발견:")
    for i, device_id in enumerate(device_ids, 1):
        print(f"  [{i}] {device_id}")

    # 첫 번째 디바이스로 테스트
    device_id = device_ids[0]
    print(f"\n[SELECT] 테스트 디바이스: {device_id}")

    # 1단계: NekoBox 설치 확인
    if not check_nekobox_installed(device_id):
        print("\n[ERROR] NekoBox가 설치되어 있지 않습니다!")
        print("[INFO] NekoBox APK를 설치하세요:")
        print("  1. APKMirror에서 NekoBox APK 다운로드")
        print("  2. adb install <nekobox.apk>")
        return

    # 2단계: UI 덤프 테스트
    if not test_ui_dump(device_id):
        print("\n[ERROR] UI 덤프 테스트 실패!")
        print("[INFO] 가능한 원인:")
        print("  1. uiautomator가 작동하지 않음")
        print("  2. 디바이스 권한 문제")
        print("  3. NekoBox UI가 로딩되지 않음")
        return

    # 3단계: 프로필 생성 테스트
    if test_profile_creation(device_id):
        print("\n[SUCCESS] 모든 테스트 통과! ✅")
    else:
        print("\n[ERROR] 프로필 생성 실패")
        print("[INFO] 위의 상세 로그를 확인하여 실패 원인을 파악하세요")

if __name__ == "__main__":
    main()
