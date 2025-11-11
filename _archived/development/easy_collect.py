"""
NekoBox 쉬운 좌표 수집 도구
간단한 대화형 인터페이스로 좌표 데이터 수집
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


class EasyCollector:
    """쉬운 좌표 수집기"""

    def __init__(self, device_id: str):
        self.device_id = device_id
        self.logger = AppLogger()
        self.snapshot_dir = Path("coordinate_snapshots")
        self.snapshot_dir.mkdir(exist_ok=True)
        self.dataset_dir = Path("coordinate_datasets")
        self.dataset_dir.mkdir(exist_ok=True)

    def print_banner(self, text: str):
        """예쁜 배너 출력"""
        print(f"\n{'='*60}")
        print(f"  {text}")
        print(f"{'='*60}\n")

    def print_step(self, step_num: int):
        """단계 표시"""
        print(f"\n┌{'─'*58}┐")
        print(f"│  📍 Step {step_num:02d}{'  '*20}│")
        print(f"└{'─'*58}┘")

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
            print(f"❌ UI dump 실패: {e}")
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
            print(f"❌ 스크린샷 실패: {e}")
            return False

    def find_clickable_elements(self, root: ET.Element) -> List[Dict]:
        """클릭 가능한 요소 찾기 (간단하게)"""
        clickable = []
        idx = 0

        for node in root.findall('.//node[@clickable="true"]'):
            resource_id = node.get('resource-id', '')
            content_desc = node.get('content-desc', '')
            text = node.get('text', '')
            bounds = node.get('bounds', '')

            # 의미 있는 요소만
            if resource_id or content_desc or text:
                # 간단한 표시명 생성
                display_name = ""
                if text:
                    display_name = text[:30]
                elif content_desc:
                    display_name = content_desc[:30]
                elif resource_id:
                    # resource_id에서 마지막 부분만 추출
                    display_name = resource_id.split('/')[-1][:30]

                element = {
                    'index': idx,
                    'display_name': display_name,
                    'resource_id': resource_id,
                    'content_desc': content_desc,
                    'text': text,
                    'bounds': bounds,
                    'class': node.get('class', '')
                }
                clickable.append(element)
                idx += 1

        return clickable

    def show_elements_simple(self, elements: List[Dict]):
        """요소를 간단하게 표시"""
        print("🎯 클릭 가능한 요소:")
        print()
        for elem in elements[:20]:  # 최대 20개만 표시
            print(f"  [{elem['index']:2d}] {elem['display_name']}")

        if len(elements) > 20:
            print(f"\n  ... 외 {len(elements) - 20}개 더 있음")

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

    def collect_simple(self, version: str):
        """간단한 수집 프로세스"""
        self.print_banner("NekoBox 쉬운 좌표 수집")

        print("📱 사용법:")
        print("  1. 각 단계마다 화면을 준비합니다")
        print("  2. 클릭할 요소 번호를 선택합니다")
        print("  3. 핸드폰에서 직접 클릭합니다")
        print("  4. 모든 단계를 반복합니다")
        print()

        input("📍 준비되면 Enter를 누르세요...")

        device_width, device_height = self.get_device_resolution()
        print(f"\n📱 디바이스 해상도: {device_width}x{device_height}")

        workflow = []
        step_num = 1

        # 자주 사용하는 단계 이름
        common_steps = [
            "메뉴 열기",
            "프로필 추가",
            "서버 입력",
            "포트 입력",
            "사용자명 입력",
            "비밀번호 입력",
            "저장",
            "연결"
        ]

        while True:
            self.print_step(step_num)

            # Step 이름 선택
            print("📝 이 단계는 무엇인가요?")
            for i, name in enumerate(common_steps, 1):
                print(f"  [{i}] {name}")
            print(f"  [0] 직접 입력")

            try:
                choice = int(input("\n선택: ").strip())
                if choice == 0:
                    step_name = input("단계 이름: ").strip()
                elif 1 <= choice <= len(common_steps):
                    step_name = common_steps[choice - 1]
                else:
                    print("❌ 잘못된 선택")
                    continue
            except ValueError:
                print("❌ 숫자를 입력하세요")
                continue

            print(f"\n✨ Step {step_num}: {step_name}")
            input("\n📸 화면 준비되면 Enter...")

            # Before 캡처
            print("⏳ 화면 분석 중...")
            before_dump = self.capture_ui_dump(f"step{step_num}_before")
            self.capture_screenshot(f"step{step_num}_before")

            if not before_dump:
                print("❌ 화면 분석 실패!")
                if input("다시 시도? (y/n): ").lower() == 'y':
                    continue
                else:
                    break

            # 클릭 가능한 요소 표시
            elements = self.find_clickable_elements(before_dump)

            if not elements:
                print("\n⚠️  클릭 가능한 요소가 없습니다!")
                if input("계속? (y/n): ").lower() != 'y':
                    break
                continue

            self.show_elements_simple(elements)

            # 요소 선택
            try:
                element_idx = int(input("\n클릭할 요소 번호: ").strip())
                if element_idx < 0 or element_idx >= len(elements):
                    print("❌ 잘못된 번호")
                    continue

                selected = elements[element_idx]
                print(f"\n✓ 선택: {selected['display_name']}")

            except ValueError:
                print("❌ 숫자를 입력하세요")
                continue

            # 좌표 계산
            bounds = self.parse_bounds(selected['bounds'])
            normalized_coords = {
                'x': bounds['center_x'] / device_width,
                'y': bounds['center_y'] / device_height
            }

            print(f"\n👆 화면에서 [{selected['display_name']}]를 클릭하세요!")
            print(f"   (예상 위치: {bounds['center_x']}, {bounds['center_y']})")
            input("\n클릭 완료 후 Enter...")

            # 대기
            print("⏳ 1.5초 대기 중...")
            time.sleep(1.5)

            # After 캡처
            print("📸 결과 확인 중...")
            after_dump = self.capture_ui_dump(f"step{step_num}_after")
            self.capture_screenshot(f"step{step_num}_after")

            if not after_dump:
                print("❌ 결과 확인 실패!")
                continue

            # Selector 생성
            primary_selector = {}
            if selected['resource_id']:
                primary_selector['resource_id'] = selected['resource_id']
            if selected['content_desc']:
                primary_selector['content_desc'] = selected['content_desc']
            if selected['text']:
                primary_selector['text'] = selected['text']

            # 입력 필요 여부 확인
            input_required = False
            input_type = None

            if "입력" in step_name:
                print("\n⌨️  이 단계에 텍스트 입력이 필요한가요?")
                if input("(y/n): ").lower() == 'y':
                    input_required = True
                    print("\n입력 타입:")
                    print("  [1] 서버 주소")
                    print("  [2] 포트 번호")
                    print("  [3] 사용자명")
                    print("  [4] 비밀번호")
                    choice = input("선택: ").strip()
                    input_types = {'1': 'server', '2': 'port', '3': 'username', '4': 'password'}
                    input_type = input_types.get(choice, 'text')

            # Step 데이터 저장
            step_data = {
                'step': step_num,
                'name': step_name.lower().replace(' ', '_'),
                'description': step_name,

                'pre_verification': {
                    'required_elements': [],
                    'forbidden_elements': ['android:id/alertTitle']
                },

                'click_target': {
                    'primary_selector': primary_selector,
                    'fallback_selectors': [],
                    'expected_coords': normalized_coords,
                    'tolerance': 50
                },

                'post_verification': {
                    'wait_ms': 1500,
                    'success_conditions': [
                        {'type': 'screen_changed', 'min_percent': 5}
                    ],
                    'failure_conditions': [
                        {'type': 'element_exists', 'text': 'Error'},
                        {'type': 'element_exists', 'resource_id': 'android:id/alertTitle'}
                    ]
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

            print(f"\n✅ Step {step_num} 저장 완료!")

            # 계속 여부
            cont = input("\n다음 단계 진행? (y/n): ").lower()
            if cont != 'y':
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

            self.print_banner("완료!")
            print(f"✅ 데이터셋 저장 완료!")
            print(f"📁 파일: {dataset_file}")
            print(f"📊 총 {len(workflow)}개 단계 수집됨")
            print()
        else:
            print("\n⚠️  수집된 데이터가 없습니다")


def main():
    """메인 실행 함수"""
    print("\n" + "="*60)
    print("  🎯 NekoBox 쉬운 좌표 수집 도구")
    print("="*60 + "\n")

    # 디바이스 자동 감지
    result = subprocess.run(
        ["adb", "devices"],
        capture_output=True,
        text=True
    )

    lines = result.stdout.strip().split('\n')[1:]
    device_ids = [line.split('\t')[0] for line in lines if '\tdevice' in line]

    if not device_ids:
        print("❌ 연결된 디바이스가 없습니다!")
        print("\n해결 방법:")
        print("  1. USB 케이블 확인")
        print("  2. 핸드폰에서 USB 디버깅 허용")
        print("  3. 'adb devices' 명령으로 디바이스 확인")
        return

    print(f"📱 디바이스 {len(device_ids)}대 발견:")
    for i, device_id in enumerate(device_ids, 1):
        print(f"  [{i}] {device_id}")

    # 디바이스 선택
    if len(device_ids) == 1:
        device_id = device_ids[0]
        print(f"\n✓ 사용할 디바이스: {device_id}")
    else:
        try:
            idx = int(input("\n디바이스 선택: ").strip()) - 1
            device_id = device_ids[idx]
        except:
            print("❌ 잘못된 선택")
            return

    # 버전 입력
    print("\n버전 이름을 입력하세요 (예: version_1, version_2)")
    version = input("버전: ").strip() or "version_1"

    print(f"\n✓ 버전: {version}")
    print()

    # 수집 시작
    collector = EasyCollector(device_id)
    collector.collect_simple(version)


if __name__ == "__main__":
    main()
