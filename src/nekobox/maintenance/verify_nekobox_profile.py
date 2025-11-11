"""
NekoBox 프로필 생성 확인 스크립트
프로필이 실제로 생성되었는지 UI를 캡처하고 분석
"""

import subprocess
import sys
import time
from pathlib import Path

# src 경로 추가
sys.path.insert(0, str(Path(__file__).parent / "src"))

from adapters.app_logger import AppLogger
from phoneboard_manager import PhoneBoardManager


def verify_profile(device_id: str):
    """프로필 생성 확인"""
    try:
        print(f"\n{'='*60}")
        print(f"디바이스: {device_id}")
        print(f"{'='*60}")

        # 1. NekoBox 실행
        print("\n[1/3] NekoBox 실행 중...")
        subprocess.run(
            ['adb', '-s', device_id, 'shell', 'am', 'start', '-n',
             'moe.nb4a/io.nekohasekai.sagernet.ui.MainActivity'],
            capture_output=True,
            timeout=10
        )
        time.sleep(3)

        # 2. 스크린샷 캡처
        print("[2/3] 스크린샷 캡처 중...")
        screenshot_path = f"nekobox_profile_{device_id[:8]}.png"

        subprocess.run(
            ['adb', '-s', device_id, 'shell', 'screencap', '-p', '/sdcard/screenshot.png'],
            capture_output=True,
            timeout=10
        )

        subprocess.run(
            ['adb', '-s', device_id, 'pull', '/sdcard/screenshot.png', screenshot_path],
            capture_output=True,
            timeout=10
        )

        if Path(screenshot_path).exists():
            print(f"[OK] 스크린샷 저장됨: {screenshot_path}")
        else:
            print(f"[ERROR] 스크린샷 저장 실패")

        # 3. UI 계층 구조 덤프
        print("[3/3] UI 계층 구조 분석 중...")
        subprocess.run(
            ['adb', '-s', device_id, 'shell', 'uiautomator', 'dump', '/sdcard/window_dump.xml'],
            capture_output=True,
            timeout=10
        )

        xml_path = f"nekobox_ui_{device_id[:8]}.xml"
        subprocess.run(
            ['adb', '-s', device_id, 'pull', '/sdcard/window_dump.xml', xml_path],
            capture_output=True,
            timeout=10
        )

        if Path(xml_path).exists():
            print(f"[OK] UI 덤프 저장됨: {xml_path}")

            # XML 파일에서 프로필 관련 정보 추출
            with open(xml_path, 'r', encoding='utf-8') as f:
                xml_content = f.read()

            print("\n[ANALYSIS] 프로필 관련 UI 요소:")
            if 'PhoneBoard_' in xml_content:
                print("  ✅ PhoneBoard_ 프로필 발견!")
                # 프로필 이름 추출
                import re
                profiles = re.findall(r'PhoneBoard_[\d\.]+_\d+', xml_content)
                if profiles:
                    print(f"  발견된 프로필: {set(profiles)}")
            else:
                print("  ❌ PhoneBoard_ 프로필 없음")

            # 서버 구성 개수 확인
            profile_count = xml_content.count('android.widget.LinearLayout')
            print(f"  프로필 컨테이너 수: {profile_count}")

        else:
            print(f"[ERROR] UI 덤프 저장 실패")

    except Exception as e:
        print(f"[ERROR] 프로필 확인 실패: {e}")


def main():
    """메인 실행"""
    logger = AppLogger()
    phoneboard = PhoneBoardManager(logger)

    print("=" * 60)
    print("NekoBox 프로필 생성 확인")
    print("=" * 60)

    # 연결된 디바이스 스캔
    device_ids = phoneboard.scan_devices()

    if not device_ids:
        print("[ERROR] 연결된 디바이스가 없습니다!")
        return

    print(f"\n[FOUND] {len(device_ids)}대 디바이스 발견")

    # 첫 번째 디바이스 확인
    verify_profile(device_ids[0])

    print(f"\n{'='*60}")
    print("프로필 확인 완료")
    print(f"{'='*60}\n")


if __name__ == "__main__":
    main()
