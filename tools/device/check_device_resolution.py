"""
Device screen resolution checker script.
"""

import subprocess
import sys
from pathlib import Path

# Ensure the project src directory is on sys.path
REPO_ROOT = Path(__file__).resolve().parents[2]
SRC_ROOT = REPO_ROOT / "src"
if str(SRC_ROOT) not in sys.path:
    sys.path.insert(0, str(SRC_ROOT))

from adapters.app_logger import AppLogger
from device.phoneboard_manager import PhoneBoardManager


def check_resolution(device_id: str):
    """디바이스 화면 해상도 확인"""
    try:
        print(f"\n{'='*60}")
        print(f"디바이스: {device_id}")
        print(f"{'='*60}")

        # wm size로 화면 크기 확인
        result = subprocess.run(
            ['adb', '-s', device_id, 'shell', 'wm', 'size'],
            capture_output=True,
            text=True,
            timeout=10
        )

        if result.returncode == 0:
            print(f"[SCREEN SIZE]")
            print(result.stdout)

        # wm density로 화면 밀도 확인
        result = subprocess.run(
            ['adb', '-s', device_id, 'shell', 'wm', 'density'],
            capture_output=True,
            text=True,
            timeout=10
        )

        if result.returncode == 0:
            print(f"[SCREEN DENSITY]")
            print(result.stdout)

        # dumpsys window로 상세 정보 확인
        result = subprocess.run(
            ['adb', '-s', device_id, 'shell', 'dumpsys', 'window', 'displays'],
            capture_output=True,
            text=True,
            timeout=10
        )

        if result.returncode == 0:
            print(f"[DISPLAY INFO]")
            lines = result.stdout.split('\n')
            for line in lines[:20]:  # 첫 20줄만 출력
                if line.strip():
                    print(line)

    except Exception as e:
        print(f"[ERROR] 해상도 확인 실패: {e}")


def main():
    """메인 실행"""
    logger = AppLogger()
    phoneboard = PhoneBoardManager(logger)

    print("=" * 60)
    print("디바이스 화면 해상도 확인")
    print("=" * 60)

    # 연결된 디바이스 스캔
    device_ids = phoneboard.scan_devices()

    if not device_ids:
        print("[ERROR] 연결된 디바이스가 없습니다!")
        return

    print(f"\n[FOUND] {len(device_ids)}대 디바이스 발견")

    # 첫 번째 디바이스 확인
    check_resolution(device_ids[0])

    print(f"\n{'='*60}")
    print("해상도 확인 완료")
    print(f"{'='*60}\n")


if __name__ == "__main__":
    main()
