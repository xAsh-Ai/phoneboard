"""
NekoBox 검증된 좌표 수집 도구
사용자가 수동으로 프로필 생성 플로우를 진행하면서 정확한 데이터 수집
"""

import sys
import subprocess
import time
import json
from pathlib import Path
from typing import List, Dict, Optional
import xml.etree.ElementTree as ET

# src 디렉토리 추가
sys.path.insert(0, str(Path(__file__).parent / "src"))

from adapters.app_logger import AppLogger


class CoordinateCollector:
    """좌표 수집기"""

    def __init__(self, device_id: str):
        self.device_id = device_id
        self.logger = AppLogger()
        self.snapshot_dir = Path("coordinate_snapshots")
        self.snapshot_dir.mkdir(exist_ok=True)
        self.dataset_dir = Path("coordinate_datasets")
        self.dataset_dir.mkdir(exist_ok=True)

    def get_device_resolution(self) -> tuple:
        """디바이스 해상도"""
        try:
            result = subprocess.run(
                ["adb", "-s", self.device_id, "shell", "wm", "size"],
                capture_output=True,
                text=True,
                timeout=5
            )

            if result.returncode == 0:
                output = result.stdout.strip()
                if 'x' in output:
                    size_str = output.split(':')[-1].strip()
                    width, height = map(int, size_str.split('x'))
                    return width, height

        except:
            pass

        return 1080, 1920  # 기본값

    def capture_ui_dump(self, filename: str) -> Optional[ET.Element]:
        """UI 덤프 캡처"""
        try:
            # UI 덤프
            subprocess.run(
                ["adb", "-s", self.device_id, "shell", "rm", "-f", "/sdcard/window_dump.xml"],
                capture_output=True,
                timeout=5
            )
            time.sleep(0.3)

            result = subprocess.run(
                ["adb", "-s", self.device_id, "shell", "uiautomator", "dump", "/sdcard/window_dump.xml"],
                capture_output=True,
                text=True,
                timeout=15
            )

            if result.returncode != 0:
                return None

            # 로컬로 저장
            local_file = self.snapshot_dir / f"{filename}.xml"
            result = subprocess.run(
                ["adb", "-s", self.device_id, "pull", "/sdcard/window_dump.xml", str(local_file)],
                capture_output=True,
                timeout=10
            )

            if result.returncode == 0 and local_file.exists():
                tree = ET.parse(local_file)
                return tree.getroot()

            return None

        except Exception as e:
            print(f"UI dump error: {e}")
            return None

    def capture_screenshot(self, filename: str) -> bool:
        """스크린샷 캡처"""
        try:
            local_file = self.snapshot_dir / f"{filename}.png"

            # 스크린샷
            subprocess.run(
                ["adb", "-s", self.device_id, "shell", "screencap", "-p", "/sdcard/screenshot.png"],
                capture_output=True,
                timeout=10
            )

            # 로컬로 저장
            result = subprocess.run(
                ["adb", "-s", self.device_id, "pull", "/sdcard/screenshot.png", str(local_file)],
                capture_output=True,
                timeout=10
            )

            return result.returncode == 0 and local_file.exists()

        except Exception as e:
            print(f"Screenshot error: {e}")
            return False

    def display_clickable_elements(self, root: ET.Element) -> List[Dict]:
        """클릭 가능한 요소 표시"""
        clickable = []
        idx = 0

        for node in root.findall('.//node[@clickable="true"]'):
            resource_id = node.get('resource-id', '')
            content_desc = node.get('content-desc', '')
            text = node.get('text', '')
            bounds = node.get('bounds', '')
            class_name = node.get('class', '')

            # 의미 있는 요소만
            if resource_id or content_desc or text:
                element = {
                    'index': idx,
                    'resource_id': resource_id,
                    'content_desc': content_desc,
                    'text': text,
                    'bounds': bounds,
                    'class': class_name
                }
                clickable.append(element)

                # 표시
                print(f"\n[{idx}]")
                if resource_id:
                    print(f"  resource-id: {resource_id}")
                if content_desc:
                    print(f"  content-desc: {content_desc}")
                if text:
                    print(f"  text: {text}")
                print(f"  class: {class_name}")
                print(f"  bounds: {bounds}")

                idx += 1

        return clickable

    def parse_bounds(self, bounds_str: str):
        """bounds 파싱"""
        try:
            import re
            match = re.match(r'\[(\d+),(\d+)\]\[(\d+),(\d+)\]', bounds_str)
            if match:
                x1, y1, x2, y2 = map(int, match.groups())
                return {
                    'x1': x1, 'y1': y1,
                    'x2': x2, 'y2': y2,
                    'center_x': (x1 + x2) // 2,
                    'center_y': (y1 + y2) // 2
                }
        except:
            pass
        return None

    def analyze_changes(self, before_root: ET.Element, after_root: ET.Element) -> Dict:
        """화면 변화 분석"""
        def get_signatures(root):
            sigs = set()
            for node in root.findall('.//node'):
                rid = node.get('resource-id', '')
                text = node.get('text', '')
                if rid or text:
                    sigs.add(f"{rid}:{text}")
            return sigs

        before_sigs = get_signatures(before_root)
        after_sigs = get_signatures(after_root)

        added = list(after_sigs - before_sigs)[:10]  # 상위 10개
        removed = list(before_sigs - after_sigs)[:10]

        total = len(before_sigs)
        changed = len(added) + len(removed)
        percent = (changed / total * 100) if total > 0 else 0

        return {
            'added': added,
            'removed': removed,
            'percent': percent
        }

    def collect_workflow(self, version: str):
        """워크플로우 수집"""
        print("="*80)
        print("NekoBox 검증된 좌표 수집 도구")
        print("="*80)
        print("\n사용자가 수동으로 프로필 생성을 진행하면서 각 단계를 기록합니다.")
        print("정확한 검증 조건과 함께 좌표 데이터셋을 생성합니다.\n")

        device_width, device_height = self.get_device_resolution()
        print(f"디바이스 해상도: {device_width}x{device_height}\n")

        workflow = []
        step_num = 1

        while True:
            print(f"\n{'='*60}")
            print(f"Step {step_num}")
            print(f"{'='*60}")

            input("\n[준비] 다음 단계를 준비하고 Enter를 누르세요...")

            # Before 상태 캡처
            print("[캡처] Before 상태 캡처 중...")
            before_dump = self.capture_ui_dump(f"step{step_num}_before")
            before_screenshot = self.capture_screenshot(f"step{step_num}_before")

            if not before_dump:
                print("[ERROR] UI 덤프 실패")
                if input("재시도? (y/n): ").lower() == 'y':
                    continue
                else:
                    break

            # 클릭 가능한 요소 표시
            print("\n[클릭 가능한 요소]")
            clickable_elements = self.display_clickable_elements(before_dump)

            if not clickable_elements:
                print("\n[WARNING] 클릭 가능한 요소가 없습니다!")
                if input("계속? (y/n): ").lower() != 'y':
                    break

            # Step 정보 입력
            print(f"\n[Step {step_num} 정보]")
            step_name = input("Step 이름 (예: open_menu): ").strip()
            description = input("설명: ").strip()

            # 클릭할 요소 선택
            try:
                element_idx = int(input("\n클릭할 요소 번호: ").strip())
                if element_idx < 0 or element_idx >= len(clickable_elements):
                    print("[ERROR] 잘못된 번호")
                    continue

                selected_element = clickable_elements[element_idx]
            except ValueError:
                print("[ERROR] 숫자를 입력하세요")
                continue

            # Primary selector 생성
            primary_selector = {}
            if selected_element['resource_id']:
                primary_selector['resource_id'] = selected_element['resource_id']
            if selected_element['content_desc']:
                primary_selector['content_desc'] = selected_element['content_desc']
            if selected_element['text']:
                primary_selector['text'] = selected_element['text']

            # Fallback selectors (수동 입력)
            fallback_selectors = []
            print("\n[선택] Fallback selector 추가? (y/n): ")
            if input().lower() == 'y':
                while True:
                    print("\nFallback selector:")
                    fb_rid = input("  resource-id (엔터로 건너뛰기): ").strip()
                    fb_desc = input("  content-desc (엔터로 건너뛰기): ").strip()
                    fb_text = input("  text (엔터로 건너뛰기): ").strip()

                    fb_selector = {}
                    if fb_rid:
                        fb_selector['resource_id'] = fb_rid
                    if fb_desc:
                        fb_selector['content_desc'] = fb_desc
                    if fb_text:
                        fb_selector['text'] = fb_text

                    if fb_selector:
                        fallback_selectors.append(fb_selector)

                    if input("\n  더 추가? (y/n): ").lower() != 'y':
                        break

            # 좌표 정보
            bounds = self.parse_bounds(selected_element['bounds'])
            normalized_coords = {
                'x': bounds['center_x'] / device_width,
                'y': bounds['center_y'] / device_height
            }

            print(f"\n[ACTION] 요소를 클릭하세요!")
            print(f"  위치: ({bounds['center_x']}, {bounds['center_y']})")
            input("\n클릭 완료 후 Enter를 누르세요...")

            # After 상태 캡처
            wait_ms = int(input("\n대기 시간 (ms, 기본 1500): ").strip() or "1500")
            print(f"[대기] {wait_ms}ms 대기 중...")
            time.sleep(wait_ms / 1000)

            print("[캡처] After 상태 캡처 중...")
            after_dump = self.capture_ui_dump(f"step{step_num}_after")
            after_screenshot = self.capture_screenshot(f"step{step_num}_after")

            if not after_dump:
                print("[ERROR] After UI 덤프 실패")
                continue

            # 변화 분석
            changes = self.analyze_changes(before_dump, after_dump)
            print(f"\n[변화 분석]")
            print(f"  화면 변화율: {changes['percent']:.1f}%")
            print(f"  새로 나타난 요소 (상위 5개):")
            for sig in changes['added'][:5]:
                print(f"    - {sig}")

            # Success 조건 입력
            print(f"\n[검증] Success 조건 설정")
            print("  새로 나타난 요소 중 성공 조건으로 사용할 것을 선택하세요")

            success_conditions = []

            # Element exists 조건
            print("\n  검증할 텍스트 (여러 개는 쉼표로 구분, 엔터로 건너뛰기):")
            texts = input("  텍스트: ").strip()
            if texts:
                for text in texts.split(','):
                    text = text.strip()
                    if text:
                        success_conditions.append({
                            'type': 'element_exists',
                            'text': text
                        })

            # Screen changed 조건
            min_change = input(f"\n  최소 화면 변화율 (%, 기본 10): ").strip() or "10"
            success_conditions.append({
                'type': 'screen_changed',
                'min_percent': float(min_change)
            })

            # Failure 조건
            failure_conditions = [
                {'type': 'element_exists', 'text': 'Error'},
                {'type': 'element_exists', 'text': '错误'},
                {'type': 'element_exists', 'resource_id': 'android:id/alertTitle'}
            ]

            # 동적 입력 여부
            input_required = input("\n[입력] 동적 입력 필요? (y/n): ").lower() == 'y'
            input_type = None
            if input_required:
                print("  입력 타입:")
                print("    [1] server")
                print("    [2] port")
                print("    [3] username")
                print("    [4] password")
                choice = input("  선택: ").strip()
                input_types = {'1': 'server', '2': 'port', '3': 'username', '4': 'password'}
                input_type = input_types.get(choice)

            # Step 데이터 구성
            step_data = {
                'step': step_num,
                'name': step_name,
                'description': description,

                'pre_verification': {
                    'required_elements': [],  # 필요 시 나중에 추가
                    'forbidden_elements': ['android:id/alertTitle']
                },

                'click_target': {
                    'primary_selector': primary_selector,
                    'fallback_selectors': fallback_selectors,
                    'expected_coords': normalized_coords,
                    'tolerance': 50
                },

                'post_verification': {
                    'wait_ms': wait_ms,
                    'success_conditions': success_conditions,
                    'failure_conditions': failure_conditions
                },

                'recovery': {
                    'max_retries': 2,
                    'strategy': 'back_and_retry',
                    'fallback': 'restart_app'
                }
            }

            if input_required:
                step_data['input_required'] = True
                step_data['input_type'] = input_type

            workflow.append(step_data)

            print(f"\n[OK] Step {step_num} 저장됨")

            # 계속 여부
            if input("\n다음 Step 진행? (y/n): ").lower() != 'y':
                break

            step_num += 1

        # 데이터셋 저장
        if workflow:
            dataset = {
                'version': version,
                'device_info': {
                    'device_id': self.device_id,
                    'resolution': {
                        'width': device_width,
                        'height': device_height
                    }
                },
                'workflow': workflow
            }

            dataset_file = self.dataset_dir / f"{version}.json"
            with open(dataset_file, 'w', encoding='utf-8') as f:
                json.dump(dataset, f, indent=2, ensure_ascii=False)

            print(f"\n{'='*80}")
            print(f"✓ 데이터셋 저장 완료!")
            print(f"  파일: {dataset_file}")
            print(f"  Steps: {len(workflow)}개")
            print(f"{'='*80}")
        else:
            print("\n[WARNING] 수집된 데이터가 없습니다")


def main():
    """메인 실행 함수"""
    # 디바이스 선택
    result = subprocess.run(
        ["adb", "devices"],
        capture_output=True,
        text=True
    )

    lines = result.stdout.strip().split('\n')[1:]
    device_ids = []

    for line in lines:
        if '\tdevice' in line:
            device_id = line.split('\t')[0]
            device_ids.append(device_id)

    if not device_ids:
        print("[ERROR] 연결된 디바이스가 없습니다!")
        return

    print(f"[DEVICES] {len(device_ids)}대 디바이스 발견:")
    for i, device_id in enumerate(device_ids, 1):
        print(f"  [{i}] {device_id}")

    # 디바이스 선택
    if len(device_ids) == 1:
        device_id = device_ids[0]
        print(f"\n[SELECT] 사용: {device_id}")
    else:
        try:
            idx = int(input("\n디바이스 선택: ").strip()) - 1
            device_id = device_ids[idx]
        except:
            print("[ERROR] 잘못된 선택")
            return

    # 버전 입력
    version = input("\n버전 (예: version_1): ").strip() or "version_1"

    # 수집 시작
    collector = CoordinateCollector(device_id)
    collector.collect_workflow(version)


if __name__ == "__main__":
    main()
