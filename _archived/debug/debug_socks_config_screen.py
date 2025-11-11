"""
SOCKS 설정 화면에서 정확한 좌표 확인
서버, 포트, 사용자명, 비밀번호 항목의 정확한 위치
"""

import subprocess
import time
import xml.etree.ElementTree as ET
import sys
import io

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

DEVICE_ID = "988919484344525849"

def tap(x, y, wait=3.0):
    cmd = ["adb", "-s", DEVICE_ID, "shell", f"input tap {x} {y}"]
    subprocess.run(cmd, capture_output=True)
    print(f"[TAP] ({x}, {y})")
    time.sleep(wait)

def dump_and_analyze():
    """현재 화면 덤프"""
    print("SOCKS 설정 화면 UI 덤프 중...")

    subprocess.run(["adb", "-s", DEVICE_ID, "shell", "uiautomator dump /sdcard/window_dump.xml"], capture_output=True)
    time.sleep(0.5)

    subprocess.run(["adb", "-s", DEVICE_ID, "pull", "/sdcard/window_dump.xml", "socks_config.xml"], capture_output=True)

    print("[OK] UI dump saved: socks_config.xml\n")

    # 분석
    tree = ET.parse("socks_config.xml")
    root = tree.getroot()

    print("="*60)
    print("클릭 가능한 항목들:")
    print("="*60)

    items = []
    for node in root.findall(".//node[@clickable='true']"):
        text = node.get('text', '')
        bounds = node.get('bounds', '')
        resource_id = node.get('resource-id', '')

        if bounds:
            import re
            match = re.match(r'\[(\d+),(\d+)\]\[(\d+),(\d+)\]', bounds)
            if match:
                x1, y1, x2, y2 = map(int, match.groups())
                center_x = (x1 + x2) // 2
                center_y = (y1 + y2) // 2

                # 의미 있는 항목만
                if text or 'moe.nb4a' in resource_id:
                    items.append({
                        'text': text,
                        'resource_id': resource_id,
                        'center': (center_x, center_y),
                        'bounds': bounds
                    })

    # 출력
    for i, item in enumerate(items, 1):
        print(f"\n[{i}] {item['text'] if item['text'] else item['resource_id'].split(':id/')[-1]}")
        print(f"    좌표: tap({item['center'][0]}, {item['center'][1]})")
        print(f"    Bounds: {item['bounds']}")

    print("\n" + "="*60)
    print("주요 항목 찾기:")
    print("="*60)

    # 서버 관련 텍스트 찾기
    keywords = {
        '服务器': 'Server',
        '端口': 'Port',
        '用户': 'Username',
        '密码': 'Password',
        '127.0.0.1': 'Default Server IP',
        '1080': 'Default Port'
    }

    for node in root.findall(".//node"):
        text = node.get('text', '')
        for keyword, eng in keywords.items():
            if keyword in text:
                bounds = node.get('bounds', '')
                clickable = node.get('clickable', '')

                if bounds:
                    import re
                    match = re.match(r'\[(\d+),(\d+)\]\[(\d+),(\d+)\]', bounds)
                    if match:
                        x1, y1, x2, y2 = map(int, match.groups())
                        center_x = (x1 + x2) // 2
                        center_y = (y1 + y2) // 2

                        print(f"\n[{eng}] {text}")
                        print(f"  좌표: ({center_x}, {center_y})")
                        print(f"  클릭 가능: {clickable}")
                        print(f"  Bounds: {bounds}")

dump_and_analyze()
print("\n완료!")