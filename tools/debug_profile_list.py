"""
NekoBox 프로필 목록 디버깅 스크립트
현재 화면의 모든 TextView를 분석하여 프로필 이름 찾기
"""

import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path
import sys


def run_adb(device_id, command):
    """ADB 명령 실행"""
    adb_path = "C:\\Program Files\\Laixi\\tools\\platform-tools\\adb.exe"
    full_cmd = [adb_path, "-s", device_id] + command.split()

    try:
        result = subprocess.run(
            full_cmd,
            capture_output=True,
            text=False,  # Get bytes to handle encoding manually
            timeout=15
        )
        return result
    except Exception as e:
        print(f"[ERROR] ADB 명령 실패: {e}")
        return None


def dump_ui(device_id):
    """UI 계층 구조 덤프"""
    print(f"[INFO] UI 덤프 중...")

    # Dump UI
    result = run_adb(device_id, "shell uiautomator dump /sdcard/window_dump.xml")
    if not result or result.returncode != 0:
        print(f"[ERROR] UI 덤프 실패")
        return None

    # Read XML via shell cat
    result = run_adb(device_id, "shell cat /sdcard/window_dump.xml")
    if not result or result.returncode != 0:
        print(f"[ERROR] XML 읽기 실패")
        return None

    # Parse XML
    try:
        # Decode bytes with UTF-8
        xml_text = result.stdout.decode('utf-8', errors='ignore')

        # Skip first line if it contains "UI hierchary dumped to:"
        if xml_text and xml_text.startswith("UI hierchary dumped"):
            xml_text = '\n'.join(xml_text.split('\n')[1:])

        root = ET.fromstring(xml_text)
        return root
    except Exception as e:
        print(f"[ERROR] XML 파싱 실패: {e}")
        print(f"  Raw output: {result.stdout[:200]}")
        return None


def analyze_all_textviews(root):
    """모든 TextView 분석"""
    print("\n" + "=" * 70)
    print("모든 TextView 분석")
    print("=" * 70)

    textviews = root.findall(".//node[@class='android.widget.TextView']")
    print(f"\n발견된 TextView: {len(textviews)}개\n")

    for i, tv in enumerate(textviews, 1):
        text = tv.get('text', '').strip()
        bounds = tv.get('bounds', '')
        resource_id = tv.get('resource-id', '')

        if text:  # 텍스트가 있는 것만 출력
            print(f"[{i}] Text: '{text}'")
            print(f"    Bounds: {bounds}")
            print(f"    Resource-ID: {resource_id}")
            print()


def analyze_recyclerview(root):
    """RecyclerView 내부 분석"""
    print("\n" + "=" * 70)
    print("RecyclerView 분석")
    print("=" * 70)

    recyclerview = root.find(".//node[@class='androidx.recyclerview.widget.RecyclerView']")

    if recyclerview is None:
        print("[WARNING] RecyclerView 없음")
        return

    print(f"\n[OK] RecyclerView 발견")
    print(f"  Bounds: {recyclerview.get('bounds', '')}")
    print(f"  Scrollable: {recyclerview.get('scrollable', '')}")
    print(f"  Clickable: {recyclerview.get('clickable', '')}")

    # 자식 노드 분석
    children = list(recyclerview)
    print(f"  자식 노드: {len(children)}개")

    if len(children) == 0:
        print("\n[WARNING] RecyclerView에 자식 노드가 없습니다!")
        print("  가능한 원인:")
        print("    1. 프로필이 실제로 없음")
        print("    2. UI가 아직 로딩 중")
        print("    3. RecyclerView의 자식이 가상화되어 덤프에 안 잡힘")
        print()
        return

    # 자식 노드 상세 분석
    print("\n자식 노드 상세:")
    for i, child in enumerate(children, 1):
        print(f"\n  [{i}] {child.get('class', 'Unknown')}")
        print(f"      Bounds: {child.get('bounds', '')}")

        # 이 자식의 TextView 찾기
        child_textviews = child.findall(".//node[@class='android.widget.TextView']")
        if child_textviews:
            print(f"      TextViews: {len(child_textviews)}개")
            for tv in child_textviews:
                print(f"        - '{tv.get('text', '')}'")


def check_nekobox_elements(root):
    """NekoBox 핵심 요소 확인"""
    print("\n" + "=" * 70)
    print("NekoBox 핵심 요소 확인")
    print("=" * 70)

    # Connect 버튼
    connect_fab = root.find(".//node[@content-desc='Connect']")
    if connect_fab:
        print("\n[OK] Connect 버튼 발견")
        print(f"  Bounds: {connect_fab.get('bounds', '')}")
    else:
        print("\n[WARNING] Connect 버튼 없음")

    # action_add (Add Profile 버튼)
    action_add = root.find(".//node[@resource-id='moe.nb4a:id/action_add']")
    if action_add:
        print("\n[OK] Add Profile 버튼 발견 (Main Screen)")
        print(f"  Bounds: {action_add.get('bounds', '')}")
    else:
        print("\n[INFO] Add Profile 버튼 없음 (QR Screen일 수 있음)")

    # action_misc
    action_misc = root.find(".//node[@resource-id='moe.nb4a:id/action_misc']")
    if action_misc:
        print("\n[OK] Menu 버튼 발견")
        print(f"  Bounds: {action_misc.get('bounds', '')}")


def main():
    device_id = "988954364953444545"

    print("=" * 70)
    print("NekoBox 프로필 목록 디버깅")
    print("=" * 70)
    print(f"Device: {device_id}\n")

    # UI 덤프
    root = dump_ui(device_id)
    if not root:
        print("[ERROR] UI 덤프 실패, 종료")
        return

    # 분석 실행
    check_nekobox_elements(root)
    analyze_recyclerview(root)
    analyze_all_textviews(root)

    print("\n" + "=" * 70)
    print("분석 완료")
    print("=" * 70)


if __name__ == "__main__":
    main()
