"""
메뉴 열린 후 항목 확인
"""

import subprocess
import time
import xml.etree.ElementTree as ET

DEVICE_ID = "988919484344525849"

def dump_ui():
    """UI 덤프"""
    subprocess.run(["adb", "-s", DEVICE_ID, "shell", "uiautomator dump /sdcard/window_dump.xml"], capture_output=True)
    time.sleep(0.5)

    result = subprocess.run(
        ["adb", "-s", DEVICE_ID, "pull", "/sdcard/window_dump.xml", "menu_opened.xml"],
        capture_output=True, text=True
    )

    if result.returncode == 0:
        print("[OK] UI dump saved: menu_opened.xml")
        return True
    return False

def analyze_menu():
    """메뉴 항목 분석"""
    print("\n메뉴 항목 분석...")
    print("-"*60)

    try:
        tree = ET.parse("menu_opened.xml")
        root = tree.getroot()

        # 텍스트가 있는 모든 노드 찾기
        items = []
        for node in root.findall(".//node"):
            text = node.get('text', '')
            if text and text.strip():
                bounds = node.get('bounds', '')
                clickable = node.get('clickable', '')
                resource_id = node.get('resource-id', '')

                # bounds 파싱
                if bounds:
                    import re
                    match = re.match(r'\[(\d+),(\d+)\]\[(\d+),(\d+)\]', bounds)
                    if match:
                        x1, y1, x2, y2 = map(int, match.groups())
                        center_x = (x1 + x2) // 2
                        center_y = (y1 + y2) // 2

                        items.append({
                            'text': text,
                            'center': (center_x, center_y),
                            'bounds': bounds,
                            'clickable': clickable,
                            'resource_id': resource_id
                        })

        # 메뉴 항목 출력
        print("\n발견된 메뉴 항목:")
        for item in items:
            print(f"\n텍스트: {item['text']}")
            print(f"  좌표: {item['center']}")
            print(f"  클릭 가능: {item['clickable']}")
            if item['resource_id']:
                print(f"  ID: {item['resource_id']}")

        # 프로필 추가 관련 항목 찾기
        print("\n" + "="*60)
        print("프로필 추가 관련 항목 찾기...")
        print("-"*60)

        add_keywords = [
            "添加", "新增", "新建", "创建",  # 중국어
            "Add", "New", "Create", "Import",  # 영어
            "서버", "프로필", "구성", "설정"  # 한국어
        ]

        for item in items:
            text_lower = item['text'].lower()
            for keyword in add_keywords:
                if keyword.lower() in text_lower:
                    print(f"\n[발견!] {item['text']}")
                    print(f"  클릭 좌표: tap({item['center'][0]}, {item['center'][1]})")
                    break

    except Exception as e:
        print(f"Error: {e}")

# 실행
print("="*60)
print("  메뉴 항목 확인")
print("="*60)

if dump_ui():
    analyze_menu()
else:
    print("[ERROR] UI dump 실패")

print("\n다음 단계:")
print("1. 메뉴에서 프로필 추가 관련 항목 찾기")
print("2. 해당 좌표 클릭")
print("3. 프로필 생성 진행")