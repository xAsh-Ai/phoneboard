#!/usr/bin/env python3
"""
YouTube APK 일괄 설치 스크립트
모든 연결된 Android 디바이스에 YouTube v18.05.40 설치
"""

import subprocess
import sys
import os
from pathlib import Path


def run_adb_command(device_id, cmd):
    """ADB 명령 실행"""
    full_cmd = ['adb', '-s', device_id] + cmd
    try:
        result = subprocess.run(
            full_cmd,
            capture_output=True,
            text=True,
            timeout=120,
            encoding='utf-8',
            errors='ignore'
        )
        return result.stdout.strip(), result.stderr.strip(), result.returncode
    except subprocess.TimeoutExpired:
        return "", "Timeout", 1
    except Exception as e:
        return "", str(e), 1


def get_connected_devices():
    """연결된 디바이스 목록 가져오기"""
    result = subprocess.run(
        ['adb', 'devices'],
        capture_output=True,
        text=True,
        encoding='utf-8',
        errors='ignore'
    )

    devices = []
    for line in result.stdout.strip().split('\n')[1:]:  # Skip header
        if '\tdevice' in line:
            device_id = line.split('\t')[0]
            devices.append(device_id)

    return devices


def install_youtube_apk(device_id, apk_path):
    """YouTube APK 설치"""
    print(f"\n[{device_id}] YouTube 설치 시작...")

    # 기존 YouTube 제거 (선택사항)
    # stdout, stderr, code = run_adb_command(device_id, ['uninstall', 'com.google.android.youtube'])

    # APK 설치
    stdout, stderr, code = run_adb_command(
        device_id,
        ['install', '-r', apk_path]
    )

    if code == 0 and 'Success' in stdout:
        print(f"[{device_id}] [OK] 설치 성공")
        return True
    else:
        print(f"[{device_id}] [FAIL] 설치 실패: {stderr}")
        return False


def verify_installation(device_id):
    """설치 확인"""
    stdout, stderr, code = run_adb_command(
        device_id,
        ['shell', 'pm', 'list', 'packages', '|', 'grep', 'youtube']
    )

    if 'com.google.android.youtube' in stdout:
        print(f"[{device_id}] [OK] YouTube 패키지 확인됨")
        return True
    else:
        print(f"[{device_id}] [FAIL] YouTube 패키지 없음")
        return False


def main():
    print("=" * 70)
    print("YouTube APK 일괄 설치")
    print("=" * 70)

    # APK 파일 경로
    apk_filename = "com.google.android.youtube_18.05.40-1535903168_minAPI26(arm64-v8a,armeabi-v7a,x86,x86_64)(nodpi)_apkmirror.com.apk"
    apk_path = os.path.join(
        os.path.dirname(__file__),
        'apks',
        apk_filename
    )

    if not os.path.exists(apk_path):
        print(f"[ERROR] APK 파일을 찾을 수 없습니다: {apk_path}")
        return 1

    print(f"\nAPK 파일: {apk_filename}")
    print(f"파일 크기: {os.path.getsize(apk_path) / (1024*1024):.1f} MB")

    # 연결된 디바이스 목록
    devices = get_connected_devices()

    if not devices:
        print("\n[ERROR] 연결된 디바이스가 없습니다.")
        return 1

    print(f"\n연결된 디바이스: {len(devices)}개")
    for i, device_id in enumerate(devices, 1):
        print(f"  {i}. {device_id}")

    # 각 디바이스에 설치
    print("\n" + "=" * 70)
    print("설치 시작")
    print("=" * 70)

    success_count = 0
    fail_count = 0

    for device_id in devices:
        try:
            if install_youtube_apk(device_id, apk_path):
                if verify_installation(device_id):
                    success_count += 1
                else:
                    fail_count += 1
            else:
                fail_count += 1
        except Exception as e:
            print(f"[{device_id}] [ERROR] 예외 발생: {e}")
            fail_count += 1

    # 결과 요약
    print("\n" + "=" * 70)
    print("설치 완료")
    print("=" * 70)
    print(f"성공: {success_count}개")
    print(f"실패: {fail_count}개")
    print(f"전체: {len(devices)}개")
    print("=" * 70)

    return 0 if fail_count == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
