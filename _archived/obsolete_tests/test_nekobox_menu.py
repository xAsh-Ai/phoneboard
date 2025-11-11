"""
NekoBox 메뉴 클릭 후 UI 확인
"""

import subprocess
import time
import xml.etree.ElementTree as ET
from pathlib import Path

def run_adb(device_id, command):
    """ADB 명령 실행"""
    if isinstance(command, str):
        command = command.split()
    full_cmd = ["adb", "-s", device_id] + command
    result = subprocess.run(full_cmd, capture_output=True, text=True, timeout=30)
    return result

def tap_coordinates(device_id, x, y):
    """좌표 터치"""
    result = run_adb(device_id, ["shell", "input", "tap", str(x), str(y)])
    return result.returncode == 0

def main():
    # 디바이스 가져오기
    result = subprocess.run(["adb", "devices"], capture_output=True, text=True)
    lines = result.stdout.strip().split('\n')[1:]
    devices = [line.split('\t')[0] for line in lines if '\tdevice' in line]

    if not devices:
        print("디바이스가 없습니다!")
        return

    device_id = devices[0]
    print(f"테스트 디바이스: {device_id}\n")

    # NekoBox 실행
    print("[1] NekoBox 실행...")
    run_adb(device_id, ["shell", "am", "start", "-n", "moe.nb4a/io.nekohasekai.sagernet.ui.MainActivity"])
    time.sleep(4)
    print("✅ NekoBox 실행됨")

    # 더보기 메뉴 클릭 (更多选项 위치: [940,98][1080,266])
    print("\n[2] 더보기 메뉴 클릭...")
    center_x = (940 + 1080) // 2
    center_y = (98 + 266) // 2
    print(f"   좌표: ({center_x}, {center_y})")

    if tap_coordinates(device_id, center_x, center_y):
        print("✅ 메뉴 클릭됨")
    else:
        print("❌ 메뉴 클릭 실패")
        return

    time.sleep(2)

    # 메뉴 클릭 후 UI 덤프
    print("\n[3] 메뉴 열린 후 UI 덤프...")
    run_adb(device_id, ["shell", "uiautomator", "dump", "/sdcard/window_dump.xml"])
    subprocess.run(
        ["adb", "-s", device_id, "pull", "/sdcard/window_dump.xml", "./nekobox_menu_opened.xml"],
        capture_output=True, text=True, timeout=10
    )
    print("✅ UI 덤프 완료: nekobox_menu_opened.xml")

    # XML 분석
    print("\n[4] 메뉴 항목 분석...")
    xml_path = Path("./nekobox_menu_opened.xml")

    try:
        tree = ET.parse(xml_path)
        root = tree.getroot()

        # 모든 텍스트 요소 찾기
        text_elements = []
        for element in root.iter():
            text = element.get('text', '')
            content_desc = element.get('content-desc', '')

            if text or content_desc:
                text_elements.append({
                    'text': text,
                    'content-desc': content_desc,
                    'resource-id': element.get('resource-id', ''),
                    'class': element.get('class', ''),
                    'clickable': element.get('clickable', 'false'),
                    'bounds': element.get('bounds', '')
                })

        print(f"\n발견된 텍스트 요소 ({len(text_elements)}개):")
        for i, elem in enumerate(text_elements, 1):
            print(f"\n[{i}]")
            if elem['text']:
                print(f"  텍스트: {elem['text']}")
            if elem['content-desc']:
                print(f"  설명: {elem['content-desc']}")
            if elem['resource-id']:
                print(f"  ID: {elem['resource-id']}")
            print(f"  클릭 가능: {elem['clickable']}")
            print(f"  위치: {elem['bounds']}")

        # 프로필/서버 관련 키워드 검색
        print("\n[5] 프로필/서버 관련 항목 검색...")
        keywords = ['添加', '配置', '服务器', 'Add', 'add', 'Server', 'server', 'Profile', 'profile', '프로필', '추가']

        found = []
        for elem in text_elements:
            text = elem['text'].lower()
            desc = elem['content-desc'].lower()

            for keyword in keywords:
                if keyword.lower() in text or keyword.lower() in desc:
                    found.append(elem)
                    break

        if found:
            print(f"\n✅ 관련 항목 발견 ({len(found)}개):")
            for i, elem in enumerate(found, 1):
                print(f"\n[{i}]")
                print(f"  텍스트: {elem['text']}")
                print(f"  설명: {elem['content-desc']}")
                print(f"  클릭 가능: {elem['clickable']}")
                print(f"  위치: {elem['bounds']}")
        else:
            print("\n❌ 프로필 추가 관련 항목을 찾을 수 없습니다!")
            print("\n가능한 원인:")
            print("  1. 메뉴 구조가 다름")
            print("  2. NekoBox 버전이 다름")
            print("  3. 프로필 추가 방법이 다름 (예: FAB 길게 누르기)")

        print("\n" + "="*60)
        print("✅ 분석 완료!")
        print("\n확인할 파일:")
        print("  - nekobox_menu_opened.xml (메뉴 열린 상태)")

    except Exception as e:
        print(f"❌ XML 분석 실패: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
