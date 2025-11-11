"""
Manual Input 선택 후 화면 구조 확인
어떤 옵션들이 나오는지 정확히 확인
"""

import subprocess
import time
import xml.etree.ElementTree as ET
import sys
import io

# UTF-8 인코딩 설정
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

DEVICE_ID = "988919484344525849"

def tap(x, y, wait=3.0):
    cmd = ["adb", "-s", DEVICE_ID, "shell", f"input tap {x} {y}"]
    subprocess.run(cmd, capture_output=True)
    print(f"[TAP] ({x}, {y})")
    time.sleep(wait)

def screenshot(filename):
    subprocess.run(["adb", "-s", DEVICE_ID, "shell", "screencap -p /sdcard/screen.png"], capture_output=True)
    subprocess.run(["adb", "-s", DEVICE_ID, "pull", "/sdcard/screen.png", f"screenshots/{filename}"], capture_output=True)
    print(f"[SCREENSHOT] {filename}")

def dump_ui(filename):
    subprocess.run(["adb", "-s", DEVICE_ID, "shell", "uiautomator dump /sdcard/window_dump.xml"], capture_output=True)
    time.sleep(0.5)
    subprocess.run(["adb", "-s", DEVICE_ID, "pull", "/sdcard/window_dump.xml", filename], capture_output=True)
    print(f"[UI DUMP] {filename}")

def analyze_ui(filename):
    """UI 분석해서 클릭 가능한 모든 요소 출력"""
    try:
        tree = ET.parse(filename)
        root = tree.getroot()

        print("\n" + "="*60)
        print("클릭 가능한 요소들:")
        print("="*60)

        clickable_items = []
        for node in root.findall(".//node[@clickable='true']"):
            text = node.get('text', '')
            content_desc = node.get('content-desc', '')
            resource_id = node.get('resource-id', '')
            bounds = node.get('bounds', '')

            if bounds:
                import re
                match = re.match(r'\[(\d+),(\d+)\]\[(\d+),(\d+)\]', bounds)
                if match:
                    x1, y1, x2, y2 = map(int, match.groups())
                    center_x = (x1 + x2) // 2
                    center_y = (y1 + y2) // 2

                    display_text = text or content_desc or resource_id.split(':id/')[-1] if ':id/' in resource_id else resource_id

                    if display_text:
                        clickable_items.append({
                            'text': text,
                            'content_desc': content_desc,
                            'resource_id': resource_id,
                            'center': (center_x, center_y),
                            'bounds': bounds
                        })

                        print(f"\n[{len(clickable_items)}] {display_text}")
                        print(f"    좌표: tap({center_x}, {center_y})")
                        if text and content_desc:
                            print(f"    Text: {text}")
                            print(f"    Desc: {content_desc}")

        return clickable_items

    except Exception as e:
        print(f"Error: {e}")
        return []

print("="*60)
print("  Manual Input 선택 후 화면 디버깅")
print("="*60)

# 1. NekoBox 실행
print("\n[1] NekoBox 실행...")
subprocess.run(["adb", "-s", DEVICE_ID, "shell", "am start -n moe.nb4a/io.nekohasekai.sagernet.ui.MainActivity"], capture_output=True)
time.sleep(3)

# 2. 메뉴 버튼
print("\n[2] 메뉴 버튼 클릭...")
tap(1030, 117, wait=3)
screenshot("debug_01_menu.png")

# 3. 添加服务器配置
print("\n[3] 添加服务器配置 클릭...")
tap(667, 211, wait=4)
screenshot("debug_02_add_config.png")
dump_ui("debug_02_add_config.xml")

print("\n[분석] 添加服务器配置 클릭 후 화면:")
items = analyze_ui("debug_02_add_config.xml")

# 4. Manual Input 선택 (있다면)
print("\n[4] Manual Input 선택 시도...")
tap(681, 882, wait=4)
screenshot("debug_03_manual_input.png")
dump_ui("debug_03_manual_input.xml")

print("\n[분석] Manual Input 선택 후 화면:")
items = analyze_ui("debug_03_manual_input.xml")

# SOCKS가 어디 있는지 확인
print("\n" + "="*60)
print("SOCKS 관련 항목 찾기:")
print("="*60)

for i, item in enumerate(items, 1):
    text = item['text'].lower()
    desc = item['content_desc'].lower()
    rid = item['resource_id'].lower()

    if 'socks' in text or 'socks' in desc or 'socks' in rid:
        print(f"\n[발견!] SOCKS 관련 항목 #{i}")
        print(f"  Text: {item['text']}")
        print(f"  Desc: {item['content_desc']}")
        print(f"  ID: {item['resource_id']}")
        print(f"  좌표: tap({item['center'][0]}, {item['center'][1]})")

print("\n완료! screenshots와 XML 파일을 확인하세요.")