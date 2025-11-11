#!/usr/bin/env python3
"""
PhoneBoard 기기들을 WiFi에 연결하는 스크립트
"""

import subprocess
import time
from typing import List

def get_connected_devices() -> List[str]:
    """연결된 ADB 기기 목록"""
    result = subprocess.run(['adb', 'devices'], capture_output=True, text=True)
    devices = []
    for line in result.stdout.strip().split('\n')[1:]:
        if '\tdevice' in line:
            device_id = line.split('\t')[0]
            devices.append(device_id)
    return devices

def enable_wifi(device_id: str) -> bool:
    """WiFi 활성화"""
    try:
        print(f"[{device_id[:8]}] WiFi 활성화 중...")

        # WiFi 켜기
        result = subprocess.run(
            ['adb', '-s', device_id, 'shell', 'svc', 'wifi', 'enable'],
            capture_output=True, text=True, timeout=10
        )
        time.sleep(2)

        # WiFi 상태 확인
        result = subprocess.run(
            ['adb', '-s', device_id, 'shell', 'dumpsys', 'wifi', '|', 'grep', 'Wi-Fi', 'is'],
            capture_output=True, text=True, timeout=10
        )

        print(f"[{device_id[:8]}] WiFi 활성화 완료")
        return True

    except Exception as e:
        print(f"[{device_id[:8]}] WiFi 활성화 실패: {e}")
        return False

def enable_mobile_data(device_id: str) -> bool:
    """모바일 데이터 활성화"""
    try:
        print(f"[{device_id[:8]}] 모바일 데이터 활성화 중...")

        # 모바일 데이터 켜기
        result = subprocess.run(
            ['adb', '-s', device_id, 'shell', 'svc', 'data', 'enable'],
            capture_output=True, text=True, timeout=10
        )
        time.sleep(2)

        print(f"[{device_id[:8]}] 모바일 데이터 활성화 완료")
        return True

    except Exception as e:
        print(f"[{device_id[:8]}] 모바일 데이터 활성화 실패: {e}")
        return False

def check_internet_connection(device_id: str, retries: int = 3) -> bool:
    """인터넷 연결 확인 (재시도 포함)"""
    for attempt in range(retries):
        try:
            if attempt > 0:
                print(f"[{device_id[:8]}] 재시도 {attempt}/{retries-1}...")
                time.sleep(2)

            print(f"[{device_id[:8]}] 인터넷 연결 확인 중...")

            # Google DNS로 ping 테스트
            result = subprocess.run(
                ['adb', '-s', device_id, 'shell', 'ping', '-c', '1', '8.8.8.8'],
                capture_output=True, text=True, timeout=10
            )

            if result.returncode == 0:
                print(f"[{device_id[:8]}] [OK] 인터넷 연결됨")
                return True
            else:
                if attempt < retries - 1:
                    print(f"[{device_id[:8]}] 연결 실패, 재시도 중...")

        except Exception as e:
            if attempt < retries - 1:
                print(f"[{device_id[:8]}] 오류 발생: {e}, 재시도 중...")
            else:
                print(f"[{device_id[:8]}] 연결 확인 실패: {e}")

    print(f"[{device_id[:8]}] [FAIL] 인터넷 연결 안됨 ({retries}회 시도)")
    return False

def main():
    print("\n" + "="*60)
    print("PhoneBoard 네트워크 연결 설정")
    print("="*60 + "\n")

    devices = get_connected_devices()
    print(f"연결된 기기: {len(devices)}대\n")

    if not devices:
        print("오류: 연결된 기기가 없습니다.")
        return

    # 모든 기기 연결
    print(f"모든 기기 연결을 시작합니다...\n")

    success_count = 0
    failed_devices = []

    for i, device_id in enumerate(devices, 1):
        print(f"\n--- 기기 {i}/{len(devices)}: {device_id[:8]}... ---")

        # 1. WiFi 활성화
        enable_wifi(device_id)

        # 2. 모바일 데이터도 활성화 (백업)
        enable_mobile_data(device_id)

        # 3. 연결 확인 (재시도 포함)
        time.sleep(3)
        if check_internet_connection(device_id, retries=3):
            success_count += 1
        else:
            failed_devices.append(device_id)

        print()

    # 결과 요약
    print("="*60)
    print(f"네트워크 연결 결과: {success_count}/{len(devices)}대 성공")
    print("="*60 + "\n")

    if success_count == len(devices):
        print("[SUCCESS] 모든 기기가 인터넷에 연결되었습니다!")
        print("이제 test_real_devices_ui_detection.py를 다시 실행할 수 있습니다.")
    elif success_count > 0:
        print(f"[PARTIAL] 일부 기기만 연결되었습니다 ({success_count}/{len(devices)})")
        if failed_devices:
            print("\n연결 실패한 기기:")
            for device_id in failed_devices:
                print(f"  - {device_id}")
        print("\nWiFi 설정을 수동으로 확인하거나 SIM 카드를 확인하세요.")
    else:
        print("[FAIL] 모든 기기의 네트워크 연결 실패")
        print("다음을 확인하세요:")
        print("  1. WiFi 라우터가 켜져 있는지")
        print("  2. 기기에 SIM 카드가 있는지")
        print("  3. ADB 권한이 있는지")

if __name__ == '__main__':
    main()
