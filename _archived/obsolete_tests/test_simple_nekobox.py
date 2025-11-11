"""
간단한 NekoBox 테스트
"""

import subprocess
import time

def run_adb(device_id, command):
    """ADB 명령 실행"""
    full_cmd = ["adb", "-s", device_id] + command.split()
    result = subprocess.run(full_cmd, capture_output=True, text=True, timeout=10)
    return result

def main():
    # 디바이스 목록
    result = subprocess.run(["adb", "devices"], capture_output=True, text=True)
    lines = result.stdout.strip().split('\n')[1:]
    devices = [line.split('\t')[0] for line in lines if '\tdevice' in line]

    if not devices:
        print("디바이스가 없습니다!")
        return

    device_id = devices[0]
    print(f"테스트 디바이스: {device_id}\n")

    # 1. NekoBox 패키지 확인
    print("[1] NekoBox 패키지 확인...")
    result = run_adb(device_id, "shell pm list packages | findstr nb4a")
    if result.returncode == 0 and result.stdout:
        print(f"✅ 설치됨: {result.stdout.strip()}")
    else:
        print(f"❌ NekoBox 미설치")
        print(f"   설치 명령: adb -s {device_id} install nekobox.apk")
        return

    # 2. NekoBox 실행
    print("\n[2] NekoBox 실행...")
    result = run_adb(device_id, "shell am start -n moe.nb4a/io.nekohasekai.sagernet.ui.MainActivity")
    if result.returncode == 0:
        print(f"✅ 실행됨")
    else:
        print(f"❌ 실행 실패: {result.stderr}")
        # Activity 이름이 다를 수 있으니 확인
        print("\n[INFO] Activity 이름 확인 중...")
        result = run_adb(device_id, "shell dumpsys package moe.nb4a | findstr Activity")
        print(result.stdout)
        return

    time.sleep(3)

    # 3. UI 덤프
    print("\n[3] UI 덤프...")
    result = run_adb(device_id, "shell uiautomator dump /sdcard/window_dump.xml")
    if result.returncode == 0:
        print(f"✅ UI 덤프 성공")

        # XML 가져오기
        result = subprocess.run(
            ["adb", "-s", device_id, "pull", "/sdcard/window_dump.xml", "./nekobox_ui.xml"],
            capture_output=True, text=True
        )

        if result.returncode == 0:
            print(f"✅ XML 저장됨: nekobox_ui.xml")

            # XML 내용 미리보기
            with open("./nekobox_ui.xml", "r", encoding="utf-8") as f:
                content = f.read()

            # 주요 UI 요소 찾기
            print("\n[4] UI 요소 분석...")

            if "更多选项" in content or "More options" in content:
                print("✅ 메뉴 버튼 발견")
            else:
                print("❌ 메뉴 버튼 없음")

            if "moe.nb4a" in content:
                print("✅ NekoBox UI 확인")
            else:
                print("⚠️  다른 앱 UI일 수 있음")

            # resource-id 찾기
            import re
            resource_ids = re.findall(r'resource-id="([^"]+)"', content)
            unique_ids = set(resource_ids)

            print(f"\n발견된 resource-id ({len(unique_ids)}개):")
            for rid in sorted(unique_ids)[:10]:
                print(f"  - {rid}")

            if len(unique_ids) > 10:
                print(f"  ... 외 {len(unique_ids) - 10}개")

            print("\n✅ 테스트 완료!")
            print("\n다음 단계:")
            print("1. nekobox_ui.xml 파일 확인")
            print("2. 메뉴 버튼 또는 추가 버튼의 resource-id 확인")
            print("3. 실제 UI 요소 이름을 코드에 반영")

        else:
            print(f"❌ XML 가져오기 실패")
    else:
        print(f"❌ UI 덤프 실패: {result.stderr}")

if __name__ == "__main__":
    main()
