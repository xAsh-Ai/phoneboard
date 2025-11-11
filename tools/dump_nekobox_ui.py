"""
NekoBox UI 덤프 수집 도구

두 가지 다른 UI 레이아웃을 가진 디바이스들의 UI를 덤프하여 비교 분석
"""

import subprocess
import sys
import time
from pathlib import Path


def get_adb_path():
    """ADB 경로 찾기"""
    possible_paths = [
        r"C:\Program Files\Laixi\tools\platform-tools\adb.exe",
        r"C:\Android\platform-tools\adb.exe",
        "adb"
    ]

    for path in possible_paths:
        if Path(path).exists() or path == "adb":
            return path

    raise FileNotFoundError("ADB not found")


def get_connected_devices():
    """연결된 디바이스 목록 가져오기"""
    adb = get_adb_path()
    result = subprocess.run(
        [adb, 'devices'],
        capture_output=True,
        text=True
    )

    devices = []
    for line in result.stdout.strip().split('\n')[1:]:
        if '\tdevice' in line:
            device_id = line.split('\t')[0]
            devices.append(device_id)

    return devices


def launch_nekobox(device_id):
    """NekoBox 실행"""
    adb = get_adb_path()
    subprocess.run(
        [adb, '-s', device_id, 'shell', 'am', 'start', '-n',
         'moe.nb4a/io.nekohasekai.sagernet.ui.MainActivity'],
        capture_output=True
    )
    print(f"  {device_id}: NekoBox 실행 중...")
    time.sleep(3)


def dump_ui(device_id, output_file):
    """UI 덤프 생성"""
    adb = get_adb_path()

    # 1. 디바이스에 UI 덤프
    subprocess.run(
        [adb, '-s', device_id, 'shell', 'uiautomator', 'dump', '/sdcard/window_dump.xml'],
        capture_output=True
    )

    # 2. PC로 가져오기
    result = subprocess.run(
        [adb, '-s', device_id, 'pull', '/sdcard/window_dump.xml', str(output_file)],
        capture_output=True,
        text=True
    )

    if result.returncode == 0:
        print(f"  [OK] {device_id}: UI 덤프 저장 완료 -> {output_file}")
        return True
    else:
        print(f"  [FAIL] {device_id}: UI 덤프 실패")
        return False


def extract_toolbar_icons(xml_file):
    """Toolbar 아이콘 정보 추출"""
    import xml.etree.ElementTree as ET

    tree = ET.parse(xml_file)
    root = tree.getroot()

    # Toolbar 찾기
    toolbar = None
    for node in root.iter():
        if node.get('resource-id') == 'moe.nb4a:id/toolbar':
            toolbar = node
            break

    if not toolbar:
        return None

    icons = []

    # Toolbar 내의 모든 클릭 가능한 요소 찾기
    for element in toolbar.iter():
        clickable = element.get('clickable')
        if clickable == 'true':
            bounds = element.get('bounds', '')
            resource_id = element.get('resource-id', '')
            content_desc = element.get('content-desc', '')
            class_name = element.get('class', '')

            # 좌표 파싱
            import re
            match = re.match(r'\[(\d+),(\d+)\]\[(\d+),(\d+)\]', bounds)
            if match:
                x1, y1, x2, y2 = map(int, match.groups())
                center_x = (x1 + x2) // 2
                center_y = (y1 + y2) // 2

                icons.append({
                    'resource_id': resource_id,
                    'content_desc': content_desc,
                    'class': class_name,
                    'bounds': bounds,
                    'center': (center_x, center_y),
                    'x1': x1,
                    'x2': x2
                })

    # X 좌표 순서로 정렬
    icons.sort(key=lambda x: x['x1'])

    return icons


def main():
    """메인 실행"""
    import sys
    import io

    # UTF-8 출력 설정
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

    print("=" * 80)
    print("NekoBox UI 덤프 수집 및 비교 분석")
    print("=" * 80)
    print()

    # 연결된 디바이스 확인
    devices = get_connected_devices()

    if len(devices) < 2:
        print(f"[ERROR] 최소 2대 이상의 디바이스가 필요합니다. (현재: {len(devices)}대)")
        return

    print(f"[OK] {len(devices)}대 디바이스 발견")
    print()

    # 출력 디렉토리 생성
    output_dir = Path(__file__).parent.parent / "ui_dumps" / "nekobox_comparison"
    output_dir.mkdir(parents=True, exist_ok=True)

    print("Step 1: NekoBox 실행 및 UI 덤프 수집")
    print("-" * 80)

    dumps = {}

    for i, device_id in enumerate(devices[:5], 1):  # 최대 5대만 테스트
        print(f"\n[{i}/{min(5, len(devices))}] {device_id}")

        # NekoBox 실행
        launch_nekobox(device_id)

        # UI 덤프
        output_file = output_dir / f"{device_id[:8]}_ui_dump.xml"
        if dump_ui(device_id, output_file):
            dumps[device_id] = output_file

    print()
    print("=" * 80)
    print("Step 2: Toolbar 아이콘 분석")
    print("=" * 80)
    print()

    analysis_results = {}

    for device_id, xml_file in dumps.items():
        print(f"\n디바이스: {device_id}")
        print("-" * 80)

        icons = extract_toolbar_icons(xml_file)

        if not icons:
            print("  [FAIL] Toolbar를 찾을 수 없습니다")
            continue

        analysis_results[device_id] = icons

        print(f"  발견된 아이콘: {len(icons)}개")
        print()

        for idx, icon in enumerate(icons, 1):
            print(f"  [{idx}번째 아이콘]")
            print(f"    Resource ID: {icon['resource_id']}")
            print(f"    Content-Desc: {icon['content_desc']}")
            print(f"    Class: {icon['class']}")
            print(f"    Bounds: {icon['bounds']}")
            print(f"    Center: {icon['center']}")
            print()

    print()
    print("=" * 80)
    print("Step 3: 패턴 비교 및 분류")
    print("=" * 80)
    print()

    # 패턴별로 그룹화
    patterns = {}

    for device_id, icons in analysis_results.items():
        # 패턴 시그니처 생성 (resource_id 순서)
        pattern_sig = tuple(icon['resource_id'] for icon in icons)

        if pattern_sig not in patterns:
            patterns[pattern_sig] = []

        patterns[pattern_sig].append({
            'device_id': device_id,
            'icons': icons
        })

    print(f"[OK] {len(patterns)}가지 UI 패턴 발견")
    print()

    for pattern_idx, (pattern_sig, devices_with_pattern) in enumerate(patterns.items(), 1):
        print(f"패턴 {pattern_idx}: {len(devices_with_pattern)}대 디바이스")
        print("-" * 80)
        print(f"디바이스 목록:")
        for device_info in devices_with_pattern:
            print(f"  - {device_info['device_id']}")
        print()
        print("아이콘 배치:")

        # 첫 번째 디바이스의 아이콘 정보 출력
        sample_icons = devices_with_pattern[0]['icons']
        for idx, icon in enumerate(sample_icons, 1):
            print(f"  [{idx}] {icon['content_desc'] or icon['resource_id']} - {icon['center']}")
        print()

    # 결과 저장
    import json

    result_file = output_dir / "analysis_result.json"

    result_data = {
        'total_devices': len(devices),
        'analyzed_devices': len(analysis_results),
        'patterns': []
    }

    for pattern_idx, (pattern_sig, devices_with_pattern) in enumerate(patterns.items(), 1):
        pattern_data = {
            'pattern_id': pattern_idx,
            'device_count': len(devices_with_pattern),
            'devices': [d['device_id'] for d in devices_with_pattern],
            'icon_layout': [
                {
                    'index': idx,
                    'resource_id': icon['resource_id'],
                    'content_desc': icon['content_desc'],
                    'bounds': icon['bounds'],
                    'center': icon['center']
                }
                for idx, icon in enumerate(devices_with_pattern[0]['icons'], 1)
            ]
        }
        result_data['patterns'].append(pattern_data)

    with open(result_file, 'w', encoding='utf-8') as f:
        json.dump(result_data, f, indent=2, ensure_ascii=False)

    print("=" * 80)
    print(f"[OK] 분석 완료! 결과 저장: {result_file}")
    print("=" * 80)


if __name__ == '__main__':
    main()