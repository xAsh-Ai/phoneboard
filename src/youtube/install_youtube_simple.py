#!/usr/bin/env python3
"""
YouTube APK 간단 설치 스크립트
"""

import subprocess
import os
from pathlib import Path

# YouTube APK 파일 경로
APK_DIR = Path("apks")
YOUTUBE_APK = APK_DIR / "youtube.apk"

def get_connected_devices():
    """연결된 ADB 기기 목록"""
    result = subprocess.run(['adb', 'devices'], capture_output=True, text=True)
    devices = []
    for line in result.stdout.strip().split('\n')[1:]:
        if '\tdevice' in line:
            device_id = line.split('\t')[0]
            devices.append(device_id)
    return devices

def install_youtube_apk(device_id, apk_path):
    """YouTube APK 설치"""
    try:
        print(f"[{device_id[:8]}] YouTube APK 설치 중...")

        result = subprocess.run(
            ['adb', '-s', device_id, 'install', '-r', str(apk_path)],
            capture_output=True, text=True, timeout=120
        )

        if result.returncode == 0 or 'Success' in result.stdout:
            print(f"[{device_id[:8]}] [OK] 설치 완료")
            return True
        else:
            print(f"[{device_id[:8]}] [FAIL] 설치 실패: {result.stderr}")
            return False

    except Exception as e:
        print(f"[{device_id[:8]}] [ERROR] {e}")
        return False

def main():
    print("\n" + "="*60)
    print("YouTube APK 설치")
    print("="*60 + "\n")

    # APK 파일 확인
    if not YOUTUBE_APK.exists():
        print(f"[ERROR] APK 파일을 찾을 수 없습니다: {YOUTUBE_APK}")
        print("\n다음 위치에 youtube.apk 파일을 다운로드하세요:")
        print("https://www.apkmirror.com/apk/google-inc/youtube/")
        print(f"저장 위치: {YOUTUBE_APK.absolute()}")
        return

    print(f"[OK] APK 파일 발견: {YOUTUBE_APK}")
    print(f"파일 크기: {YOUTUBE_APK.stat().st_size / 1024 / 1024:.1f} MB\n")

    # 기기 목록
    devices = get_connected_devices()
    print(f"연결된 기기: {len(devices)}대\n")

    if not devices:
        print("[ERROR] 연결된 기기가 없습니다.")
        return

    # 모든 기기에 설치
    print(f"모든 기기에 설치를 시작합니다...\n")

    success_count = 0
    failed_devices = []

    for i, device_id in enumerate(devices, 1):
        print(f"\n[{i}/{len(devices)}] {device_id}")
        if install_youtube_apk(device_id, YOUTUBE_APK):
            success_count += 1
        else:
            failed_devices.append(device_id)

    print("\n" + "="*60)
    print(f"설치 결과: {success_count}/{len(devices)}대 성공")

    if success_count == len(devices):
        print("[SUCCESS] 모든 기기에 YouTube 설치 완료!")
    elif success_count > 0:
        print(f"[PARTIAL] 일부 기기 설치 성공 ({success_count}/{len(devices)})")
        if failed_devices:
            print("\n실패한 기기:")
            for device_id in failed_devices:
                print(f"  - {device_id}")
    else:
        print("[FAIL] 모든 기기 설치 실패")
        print("APK 파일이 유효한지 확인하세요.")
    print("="*60 + "\n")

if __name__ == '__main__':
    main()
