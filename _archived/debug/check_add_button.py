"""
NekoBox Add Profile 버튼 정확한 위치 찾기
디바이스: 98891948434452584
"""

import subprocess
import time
import xml.etree.ElementTree as ET
from pathlib import Path
import sys
import io

# UTF-8 인코딩 설정
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

DEVICE_ID = "988919484344525849"  # 수정된 디바이스 ID

def run_adb(command):
    """ADB 명령 실행"""
    cmd = ["adb", "-s", DEVICE_ID] + command.split()
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
    return result

def dump_and_analyze():
    """UI 덤프하고 분석"""
    print("="*60)
    print("  NekoBox Add Profile 버튼 위치 확인")
    print("="*60)
    print(f"\n디바이스: {DEVICE_ID}\n")

    # 1. NekoBox 실행
    print("[1] NekoBox 실행...")
    result = run_adb("shell am start -n moe.nb4a/io.nekohasekai.sagernet.ui.MainActivity")
    if result.returncode != 0:
        print(f"❌ NekoBox 실행 실패: {result.stderr}")
        return
    print("✅ NekoBox 실행됨")
    time.sleep(3)

    # 2. UI 덤프
    print("\n[2] UI 덤프...")
    result = run_adb("shell uiautomator dump /sdcard/window_dump.xml")
    if result.returncode != 0:
        print(f"❌ UI 덤프 실패: {result.stderr}")
        return
    print("✅ UI 덤프 성공")

    # 3. XML 파일 가져오기
    print("\n[3] XML 분석...")
    result = subprocess.run(
        ["adb", "-s", DEVICE_ID, "pull", "/sdcard/window_dump.xml", "nekobox_main_ui.xml"],
        capture_output=True, text=True
    )

    if result.returncode != 0:
        print(f"❌ XML 가져오기 실패: {result.stderr}")
        return

    # 4. XML 파싱
    tree = ET.parse("nekobox_main_ui.xml")
    root = tree.getroot()

    print("\n[4] Add/Plus/FAB 버튼 찾기...")
    print("-"*60)

    # 가능한 Add 버튼 패턴들
    possible_patterns = [
        # FAB (Floating Action Button)
        "moe.nb4a:id/fab",
        "moe.nb4a:id/action_add",
        "moe.nb4a:id/add",
        "moe.nb4a:id/add_profile",
        "moe.nb4a:id/btn_add",

        # 툴바/액션바 버튼
        "moe.nb4a:id/action_add_profile",
        "moe.nb4a:id/menu_add",
        "moe.nb4a:id/toolbar_add",

        # 일반적인 Android 패턴
        "android:id/fab",
        "android:id/action_add",
    ]

    found_buttons = []

    # resource-id로 찾기
    for pattern in possible_patterns:
        for node in root.findall(f".//node[@resource-id='{pattern}']"):
            bounds = node.get('bounds', '')
            clickable = node.get('clickable', '')
            content_desc = node.get('content-desc', '')

            if bounds:
                # bounds 파싱: [x1,y1][x2,y2]
                import re
                match = re.match(r'\[(\d+),(\d+)\]\[(\d+),(\d+)\]', bounds)
                if match:
                    x1, y1, x2, y2 = map(int, match.groups())
                    center_x = (x1 + x2) // 2
                    center_y = (y1 + y2) // 2

                    found_buttons.append({
                        'resource_id': pattern,
                        'bounds': bounds,
                        'center': (center_x, center_y),
                        'clickable': clickable,
                        'content_desc': content_desc
                    })

                    print(f"✅ 발견: {pattern}")
                    print(f"   Bounds: {bounds}")
                    print(f"   Center: ({center_x}, {center_y})")
                    print(f"   Clickable: {clickable}")
                    print(f"   Content: {content_desc}")
                    print()

    # content-desc로 찾기 (플러스 아이콘, 추가 등)
    print("\n[5] Content-desc로 추가 검색...")
    print("-"*60)

    desc_patterns = ['add', 'plus', '添加', '新增', '新建', 'create', 'new']

    for node in root.findall(".//node[@clickable='true']"):
        content_desc = node.get('content-desc', '').lower()
        resource_id = node.get('resource-id', '')

        for pattern in desc_patterns:
            if pattern in content_desc and 'moe.nb4a' in resource_id:
                bounds = node.get('bounds', '')

                if bounds:
                    import re
                    match = re.match(r'\[(\d+),(\d+)\]\[(\d+),(\d+)\]', bounds)
                    if match:
                        x1, y1, x2, y2 = map(int, match.groups())
                        center_x = (x1 + x2) // 2
                        center_y = (y1 + y2) // 2

                        # 중복 체크
                        is_duplicate = any(
                            btn['center'] == (center_x, center_y)
                            for btn in found_buttons
                        )

                        if not is_duplicate:
                            found_buttons.append({
                                'resource_id': resource_id,
                                'bounds': bounds,
                                'center': (center_x, center_y),
                                'clickable': 'true',
                                'content_desc': node.get('content-desc', '')
                            })

                            print(f"✅ Content-desc 발견: {node.get('content-desc', '')}")
                            print(f"   Resource ID: {resource_id}")
                            print(f"   Bounds: {bounds}")
                            print(f"   Center: ({center_x}, {center_y})")
                            print()
                        break

    # 우측 하단 FAB 영역 검색 (일반적인 FAB 위치)
    print("\n[6] FAB 영역 (우측 하단) 버튼 검색...")
    print("-"*60)

    for node in root.findall(".//node[@clickable='true']"):
        bounds = node.get('bounds', '')
        if bounds:
            import re
            match = re.match(r'\[(\d+),(\d+)\]\[(\d+),(\d+)\]', bounds)
            if match:
                x1, y1, x2, y2 = map(int, match.groups())
                center_x = (x1 + x2) // 2
                center_y = (y1 + y2) // 2

                # FAB는 보통 우측 하단에 있음
                # x > 800, y > 1600 정도 (1080x1920 기준)
                if center_x > 800 and center_y > 1600:
                    resource_id = node.get('resource-id', '')
                    if 'moe.nb4a' in resource_id or 'fab' in resource_id.lower():

                        # 중복 체크
                        is_duplicate = any(
                            btn['center'] == (center_x, center_y)
                            for btn in found_buttons
                        )

                        if not is_duplicate:
                            found_buttons.append({
                                'resource_id': resource_id,
                                'bounds': bounds,
                                'center': (center_x, center_y),
                                'clickable': 'true',
                                'content_desc': node.get('content-desc', ''),
                                'class': node.get('class', '')
                            })

                            print(f"✅ FAB 영역 버튼 발견")
                            print(f"   Resource ID: {resource_id}")
                            print(f"   Class: {node.get('class', '')}")
                            print(f"   Bounds: {bounds}")
                            print(f"   Center: ({center_x}, {center_y})")
                            print()

    # 결과 정리
    print("\n" + "="*60)
    print("  분석 결과")
    print("="*60)

    if found_buttons:
        print(f"\n✅ 총 {len(found_buttons)}개의 Add 버튼 후보 발견:\n")

        for i, btn in enumerate(found_buttons, 1):
            print(f"[{i}] {btn['resource_id']}")
            print(f"    좌표: {btn['center']}")
            print(f"    Bounds: {btn['bounds']}")
            if btn.get('content_desc'):
                print(f"    설명: {btn['content_desc']}")
            print()

        # 가장 가능성 높은 버튼 추천
        print("\n📍 추천 클릭 좌표:")
        if any('fab' in btn['resource_id'].lower() for btn in found_buttons):
            fab_btn = next(btn for btn in found_buttons if 'fab' in btn['resource_id'].lower())
            print(f"   tap({fab_btn['center'][0]}, {fab_btn['center'][1]})  # FAB 버튼")
        else:
            print(f"   tap({found_buttons[0]['center'][0]}, {found_buttons[0]['center'][1]})  # {found_buttons[0]['resource_id']}")

    else:
        print("\n❌ Add 버튼을 찾지 못했습니다.")
        print("\n가능한 원인:")
        print("1. NekoBox 메인 화면이 아님")
        print("2. 프로필이 이미 있어서 다른 UI")
        print("3. 버전이 다름")

        # 기존 코드의 좌표 확인
        print("\n[7] 기존 코드 좌표 (889, 136) 위치 확인...")
        print("-"*60)

        for node in root.findall(".//node"):
            bounds = node.get('bounds', '')
            if bounds:
                import re
                match = re.match(r'\[(\d+),(\d+)\]\[(\d+),(\d+)\]', bounds)
                if match:
                    x1, y1, x2, y2 = map(int, match.groups())
                    center_x = (x1 + x2) // 2
                    center_y = (y1 + y2) // 2

                    # 889, 136 근처 요소 찾기 (오차 50픽셀)
                    if abs(center_x - 889) < 50 and abs(center_y - 136) < 50:
                        print(f"⚠️ (889, 136) 근처 요소:")
                        print(f"   Resource ID: {node.get('resource-id', 'none')}")
                        print(f"   Content: {node.get('content-desc', 'none')}")
                        print(f"   Text: {node.get('text', 'none')}")
                        print(f"   Clickable: {node.get('clickable', 'false')}")
                        print(f"   실제 중심: ({center_x}, {center_y})")
                        print(f"   Bounds: {bounds}")
                        print()

    print("\n💡 다음 단계:")
    print("1. 위에서 찾은 좌표로 테스트")
    print("2. 스크린샷 찍어서 시각적 확인")
    print("3. 실제 클릭해서 동작 확인")

if __name__ == "__main__":
    dump_and_analyze()