"""
NekoBox UI 구조 확인 및 프로필 생성 디버깅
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
    result = run_adb(device_id, ["shell", "am", "start", "-n", "moe.nb4a/io.nekohasekai.sagernet.ui.MainActivity"])
    if result.returncode == 0:
        print("✅ NekoBox 실행됨")
    else:
        print(f"❌ 실행 실패: {result.stderr}")
        return

    time.sleep(4)  # UI 로딩 대기

    # UI 덤프
    print("\n[2] UI 덤프 중...")
    result = run_adb(device_id, ["shell", "uiautomator", "dump", "/sdcard/window_dump.xml"])
    if result.returncode != 0:
        print(f"❌ UI 덤프 실패: {result.stderr}")
        return

    # XML 가져오기
    result = subprocess.run(
        ["adb", "-s", device_id, "pull", "/sdcard/window_dump.xml", "./nekobox_ui_debug.xml"],
        capture_output=True, text=True, timeout=10
    )

    if result.returncode != 0:
        print(f"❌ XML 가져오기 실패: {result.stderr}")
        return

    print("✅ UI 덤프 완료: nekobox_ui_debug.xml")

    # XML 분석
    print("\n[3] UI 요소 분석...")
    xml_path = Path("./nekobox_ui_debug.xml")

    try:
        tree = ET.parse(xml_path)
        root = tree.getroot()

        # 클릭 가능한 요소 찾기
        clickable_elements = []
        for element in root.iter():
            if element.get('clickable') == 'true':
                text = element.get('text', '')
                content_desc = element.get('content-desc', '')
                resource_id = element.get('resource-id', '')
                class_name = element.get('class', '')

                if text or content_desc or 'moe.nb4a' in resource_id:
                    clickable_elements.append({
                        'text': text,
                        'content-desc': content_desc,
                        'resource-id': resource_id,
                        'class': class_name,
                        'bounds': element.get('bounds', '')
                    })

        print(f"\n발견된 클릭 가능한 요소 ({len(clickable_elements)}개):")
        for i, elem in enumerate(clickable_elements[:20], 1):  # 처음 20개만
            print(f"\n[{i}]")
            if elem['text']:
                print(f"  텍스트: {elem['text']}")
            if elem['content-desc']:
                print(f"  설명: {elem['content-desc']}")
            if elem['resource-id']:
                print(f"  ID: {elem['resource-id']}")
            print(f"  클래스: {elem['class']}")
            print(f"  위치: {elem['bounds']}")

        # 중요 요소 검색
        print("\n[4] 중요 UI 요소 검색...")

        important_keywords = [
            '更多选项', 'More options', 'menu', '메뉴',
            '添加', 'Add', 'add', '추가',
            '服务器', 'Server', 'server',
            '配置', 'Config', 'config', '설정',
            'FloatingActionButton', 'FAB'
        ]

        found_important = []
        for element in root.iter():
            text = element.get('text', '').lower()
            content_desc = element.get('content-desc', '').lower()
            resource_id = element.get('resource-id', '').lower()
            class_name = element.get('class', '').lower()

            for keyword in important_keywords:
                keyword_lower = keyword.lower()
                if keyword_lower in text or keyword_lower in content_desc or keyword_lower in resource_id or keyword_lower in class_name:
                    found_important.append({
                        'keyword': keyword,
                        'element': element.attrib
                    })
                    break

        if found_important:
            print(f"\n중요 요소 발견 ({len(found_important)}개):")
            for item in found_important:
                print(f"\n키워드: {item['keyword']}")
                elem = item['element']
                if elem.get('text'):
                    print(f"  텍스트: {elem['text']}")
                if elem.get('content-desc'):
                    print(f"  설명: {elem['content-desc']}")
                if elem.get('resource-id'):
                    print(f"  ID: {elem['resource-id']}")
                print(f"  클래스: {elem.get('class', 'N/A')}")
                print(f"  위치: {elem.get('bounds', 'N/A')}")
        else:
            print("\n⚠️  중요 요소를 찾을 수 없습니다!")

        # FAB (플로팅 액션 버튼) 특별 검색
        print("\n[5] FloatingActionButton 검색...")
        fab_elements = []
        for element in root.iter():
            class_name = element.get('class', '')
            if 'FloatingActionButton' in class_name:
                fab_elements.append(element.attrib)

        if fab_elements:
            print(f"✅ FAB 버튼 발견 ({len(fab_elements)}개):")
            for i, fab in enumerate(fab_elements, 1):
                print(f"\n  [{i}]")
                print(f"    ID: {fab.get('resource-id', 'N/A')}")
                print(f"    설명: {fab.get('content-desc', 'N/A')}")
                print(f"    위치: {fab.get('bounds', 'N/A')}")
        else:
            print("❌ FAB 버튼 없음")

        print("\n" + "="*60)
        print("✅ 분석 완료!")
        print("\n다음 단계:")
        print("1. nekobox_ui_debug.xml 파일 확인")
        print("2. 위의 요소 정보를 바탕으로 코드 수정")
        print("3. 프로필 추가 버튼의 정확한 resource-id 또는 content-desc 확인")

    except Exception as e:
        print(f"❌ XML 분석 실패: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
