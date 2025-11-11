"""
NekoBox 우측 상단 메뉴 버튼 찾기
프로필이 있을 때 Add 옵션이 메뉴에 있을 가능성
"""

import subprocess
import time
import xml.etree.ElementTree as ET
from pathlib import Path
import sys
import io

# UTF-8 인코딩 설정
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

DEVICE_ID = "988919484344525849"

def run_adb(command):
    """ADB 명령 실행"""
    cmd = ["adb", "-s", DEVICE_ID] + command.split()
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
    return result

def find_menu_and_add():
    """메뉴 버튼 찾고 프로필 추가 옵션 확인"""
    print("="*60)
    print("  NekoBox 메뉴에서 프로필 추가 찾기")
    print("="*60)
    print(f"\n디바이스: {DEVICE_ID}\n")

    # 1. 스크린샷 먼저 찍기
    print("[1] 현재 화면 스크린샷...")
    run_adb("shell screencap -p /sdcard/current_screen.png")
    subprocess.run(
        ["adb", "-s", DEVICE_ID, "pull", "/sdcard/current_screen.png", "screenshots/nekobox_main.png"],
        capture_output=True
    )
    print("✅ 스크린샷 저장: screenshots/nekobox_main.png")

    # 2. UI 덤프
    print("\n[2] UI 분석...")
    run_adb("shell uiautomator dump /sdcard/window_dump.xml")

    result = subprocess.run(
        ["adb", "-s", DEVICE_ID, "pull", "/sdcard/window_dump.xml", "nekobox_main_ui.xml"],
        capture_output=True, text=True
    )

    # 3. XML 파싱
    tree = ET.parse("nekobox_main_ui.xml")
    root = tree.getroot()

    # 4. 우측 상단 영역 버튼 찾기 (x > 800, y < 300)
    print("\n[3] 우측 상단 영역 버튼 찾기...")
    print("-"*60)

    top_right_buttons = []

    for node in root.findall(".//node[@clickable='true']"):
        bounds = node.get('bounds', '')
        if bounds:
            import re
            match = re.match(r'\[(\d+),(\d+)\]\[(\d+),(\d+)\]', bounds)
            if match:
                x1, y1, x2, y2 = map(int, match.groups())
                center_x = (x1 + x2) // 2
                center_y = (y1 + y2) // 2

                # 우측 상단 영역 (x > 800, y < 300)
                if center_x > 800 and center_y < 300:
                    resource_id = node.get('resource-id', '')
                    content_desc = node.get('content-desc', '')
                    text = node.get('text', '')

                    top_right_buttons.append({
                        'resource_id': resource_id,
                        'bounds': bounds,
                        'center': (center_x, center_y),
                        'content_desc': content_desc,
                        'text': text
                    })

                    print(f"✅ 우측 상단 버튼 발견:")
                    print(f"   좌표: ({center_x}, {center_y})")
                    print(f"   Resource ID: {resource_id}")
                    print(f"   Content: {content_desc}")
                    print(f"   Text: {text}")
                    print()

    # 5. 메뉴 관련 버튼 찾기
    print("\n[4] 메뉴/More 버튼 찾기...")
    print("-"*60)

    menu_patterns = [
        "更多选项",  # 중국어: 더 많은 옵션
        "More options",
        "menu",
        "overflow",
        "action_misc",
        "action_menu"
    ]

    for node in root.findall(".//node"):
        resource_id = node.get('resource-id', '').lower()
        content_desc = node.get('content-desc', '').lower()
        clickable = node.get('clickable', '')

        for pattern in menu_patterns:
            if pattern.lower() in resource_id or pattern.lower() in content_desc:
                bounds = node.get('bounds', '')
                if bounds and clickable == 'true':
                    import re
                    match = re.match(r'\[(\d+),(\d+)\]\[(\d+),(\d+)\]', bounds)
                    if match:
                        x1, y1, x2, y2 = map(int, match.groups())
                        center_x = (x1 + x2) // 2
                        center_y = (y1 + y2) // 2

                        print(f"✅ 메뉴 버튼 발견: {pattern}")
                        print(f"   좌표: ({center_x}, {center_y})")
                        print(f"   Resource ID: {node.get('resource-id', '')}")
                        print(f"   Content: {node.get('content-desc', '')}")
                        print()

    # 6. 기존 코드의 좌표들 확인
    print("\n[5] 기존 코드 좌표 위치 확인...")
    print("-"*60)

    test_coords = [
        (889, 136, "Add Profile 버튼"),
        (1010, 182, "메뉴 버튼"),
        (540, 1598, "FAB 버튼")
    ]

    for tx, ty, desc in test_coords:
        print(f"\n검증: {desc} ({tx}, {ty})")
        found = False

        for node in root.findall(".//node"):
            bounds = node.get('bounds', '')
            if bounds:
                import re
                match = re.match(r'\[(\d+),(\d+)\]\[(\d+),(\d+)\]', bounds)
                if match:
                    x1, y1, x2, y2 = map(int, match.groups())

                    # 좌표가 bounds 안에 있는지 확인
                    if x1 <= tx <= x2 and y1 <= ty <= y2:
                        print(f"  ✅ 요소 발견:")
                        print(f"     Resource ID: {node.get('resource-id', 'none')}")
                        print(f"     Content: {node.get('content-desc', 'none')}")
                        print(f"     Text: {node.get('text', 'none')}")
                        print(f"     Clickable: {node.get('clickable', 'false')}")
                        print(f"     Bounds: {bounds}")
                        found = True
                        break

        if not found:
            print(f"  ❌ 해당 좌표에 요소 없음")

    # 7. 메뉴 클릭 테스트
    print("\n" + "="*60)
    print("  메뉴 클릭 테스트")
    print("="*60)

    if top_right_buttons:
        btn = top_right_buttons[0]
        x, y = btn['center']
        print(f"\n우측 상단 버튼 클릭: ({x}, {y})")
        run_adb(f"shell input tap {x} {y}")
        time.sleep(2)

        # 메뉴 열린 후 다시 덤프
        print("\n메뉴 열린 후 UI 덤프...")
        run_adb("shell uiautomator dump /sdcard/window_dump.xml")

        result = subprocess.run(
            ["adb", "-s", DEVICE_ID, "pull", "/sdcard/window_dump.xml", "nekobox_menu_ui.xml"],
            capture_output=True, text=True
        )

        # 메뉴 항목 분석
        tree2 = ET.parse("nekobox_menu_ui.xml")
        root2 = tree2.getroot()

        print("\n메뉴 항목 찾기...")
        print("-"*60)

        add_patterns = [
            "添加服务器配置",  # 중국어: 서버 구성 추가
            "Add server configuration",
            "Add profile",
            "New profile",
            "添加",
            "新建"
        ]

        for node in root2.findall(".//node"):
            text = node.get('text', '')
            for pattern in add_patterns:
                if pattern in text:
                    bounds = node.get('bounds', '')
                    if bounds:
                        import re
                        match = re.match(r'\[(\d+),(\d+)\]\[(\d+),(\d+)\]', bounds)
                        if match:
                            x1, y1, x2, y2 = map(int, match.groups())
                            center_x = (x1 + x2) // 2
                            center_y = (y1 + y2) // 2

                            print(f"✅ 프로필 추가 메뉴 발견!")
                            print(f"   텍스트: {text}")
                            print(f"   좌표: ({center_x}, {center_y})")
                            print(f"   Bounds: {bounds}")
                            print()

    print("\n💡 결론:")
    print("1. FAB 버튼은 '连接'(연결) 버튼입니다")
    print("2. 프로필 추가는 메뉴를 통해야 합니다")
    print("3. 우측 상단 메뉴 버튼 → '添加服务器配置' 선택")

if __name__ == "__main__":
    Path("screenshots").mkdir(exist_ok=True)
    find_menu_and_add()