"""
NekoBox 3중 검증 시스템
Pre-Click, Target, Post-Click 검증으로 불확실성 제거
"""

import subprocess
import time
import xml.etree.ElementTree as ET
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass
from pathlib import Path
import json

from adapters.app_logger import AppLogger


@dataclass
class ElementSelector:
    """UI 엘리먼트 선택자"""
    resource_id: Optional[str] = None
    content_desc: Optional[str] = None
    text: Optional[str] = None
    class_name: Optional[str] = None
    index: Optional[int] = None


@dataclass
class VerificationCondition:
    """검증 조건"""
    type: str  # element_exists, element_not_exists, text_contains, screen_changed
    selector: Optional[ElementSelector] = None
    text: Optional[str] = None
    resource_id: Optional[str] = None
    min_percent: Optional[float] = None


class UIElementExtractor:
    """UI 엘리먼트 추출 및 검증"""

    def __init__(self, device_id: str, logger: AppLogger):
        self.device_id = device_id
        self.logger = logger

    def capture_ui_dump(self) -> Optional[ET.Element]:
        """UI 덤프 캡처 (재시도 로직 포함)"""
        max_retries = 3

        for attempt in range(max_retries):
            try:
                # 기존 덤프 삭제
                subprocess.run(
                    ["adb", "-s", self.device_id, "shell", "rm", "-f", "/sdcard/window_dump.xml"],
                    capture_output=True,
                    timeout=5
                )
                time.sleep(0.3)

                # UI 덤프 생성
                result = subprocess.run(
                    ["adb", "-s", self.device_id, "shell", "uiautomator", "dump", "/sdcard/window_dump.xml"],
                    capture_output=True,
                    text=True,
                    timeout=15
                )

                if result.returncode != 0:
                    self.logger.warning(f"[Attempt {attempt+1}/{max_retries}] UI dump failed: {result.stderr}")
                    time.sleep(1)
                    continue

                # XML 내용 가져오기
                result = subprocess.run(
                    ["adb", "-s", self.device_id, "shell", "cat", "/sdcard/window_dump.xml"],
                    capture_output=True,
                    text=True,
                    timeout=10
                )

                if result.returncode == 0 and result.stdout:
                    xml_content = result.stdout

                    # XML 선언 찾기
                    xml_start = xml_content.find('<?xml')
                    if xml_start >= 0:
                        xml_content = xml_content[xml_start:]

                    root = ET.fromstring(xml_content)
                    return root

            except subprocess.TimeoutExpired:
                self.logger.warning(f"[Attempt {attempt+1}/{max_retries}] UI dump timeout")
                time.sleep(1)
            except Exception as e:
                self.logger.warning(f"[Attempt {attempt+1}/{max_retries}] UI dump error: {e}")
                time.sleep(1)

        self.logger.error(f"UI dump failed after {max_retries} attempts")
        return None

    def find_element(self, root: ET.Element, selector: ElementSelector) -> Optional[ET.Element]:
        """선택자로 엘리먼트 찾기"""
        try:
            for node in root.findall('.//node'):
                match = True

                if selector.resource_id is not None:
                    if node.get('resource-id') != selector.resource_id:
                        match = False

                if selector.content_desc is not None:
                    if node.get('content-desc') != selector.content_desc:
                        match = False

                if selector.text is not None:
                    if node.get('text') != selector.text:
                        match = False

                if selector.class_name is not None:
                    if node.get('class') != selector.class_name:
                        match = False

                if match:
                    return node

            return None

        except Exception as e:
            self.logger.error(f"Element search error: {e}")
            return None

    def element_exists(self, root: ET.Element, selector: ElementSelector) -> bool:
        """엘리먼트 존재 확인"""
        return self.find_element(root, selector) is not None

    def text_contains(self, root: ET.Element, text: str) -> bool:
        """텍스트 포함 여부"""
        try:
            for node in root.findall('.//node'):
                node_text = node.get('text', '')
                if text in node_text:
                    return True
            return False
        except:
            return False

    def parse_bounds(self, bounds_str: str) -> Optional[Tuple[int, int, int, int]]:
        """bounds 문자열 파싱: "[x1,y1][x2,y2]" -> (x1, y1, x2, y2)"""
        try:
            import re
            match = re.match(r'\[(\d+),(\d+)\]\[(\d+),(\d+)\]', bounds_str)
            if match:
                return tuple(map(int, match.groups()))
            return None
        except:
            return None

    def calculate_center(self, bounds: Tuple[int, int, int, int]) -> Dict[str, int]:
        """bounds 중심점 계산"""
        x1, y1, x2, y2 = bounds
        return {
            'x': (x1 + x2) // 2,
            'y': (y1 + y2) // 2
        }

    def get_all_clickable_elements(self, root: ET.Element) -> List[Dict]:
        """클릭 가능한 모든 엘리먼트 추출"""
        clickable_elements = []

        for node in root.findall('.//node[@clickable="true"]'):
            element_info = {
                'resource_id': node.get('resource-id', ''),
                'content_desc': node.get('content-desc', ''),
                'text': node.get('text', ''),
                'class': node.get('class', ''),
                'bounds': node.get('bounds', ''),
                'clickable': node.get('clickable', '')
            }

            # 의미 있는 엘리먼트만 (식별자가 있는 것)
            if element_info['resource_id'] or element_info['content_desc'] or element_info['text']:
                clickable_elements.append(element_info)

        return clickable_elements

    def extract_all_text(self, root: ET.Element) -> str:
        """모든 텍스트 추출"""
        texts = []
        for node in root.findall('.//node'):
            text = node.get('text', '')
            if text:
                texts.append(text)
        return ' '.join(texts)

    def calculate_screen_change(self, before_root: ET.Element, after_root: ET.Element) -> float:
        """화면 변화율 계산 (%)"""
        try:
            # 모든 노드의 resource-id와 text를 세트로 변환
            def get_element_signatures(root):
                signatures = set()
                for node in root.findall('.//node'):
                    rid = node.get('resource-id', '')
                    text = node.get('text', '')
                    if rid or text:
                        signatures.add(f"{rid}:{text}")
                return signatures

            before_sigs = get_element_signatures(before_root)
            after_sigs = get_element_signatures(after_root)

            added = after_sigs - before_sigs
            removed = before_sigs - after_sigs

            total = len(before_sigs)
            if total == 0:
                return 0.0

            changed = len(added) + len(removed)
            return (changed / total) * 100

        except Exception as e:
            self.logger.warning(f"Screen change calculation error: {e}")
            return 0.0


class VerificationSystem:
    """3중 검증 시스템"""

    def __init__(self, device_id: str, logger: AppLogger):
        self.device_id = device_id
        self.logger = logger
        self.extractor = UIElementExtractor(device_id, logger)

    def verify_pre_conditions(self, conditions: Dict) -> Tuple[bool, str]:
        """Pre-Click 검증"""
        try:
            self.logger.debug(f"[PRE-VERIFY] Starting pre-click verification...")

            ui_dump = self.extractor.capture_ui_dump()
            if ui_dump is None:
                return False, "Failed to capture UI dump"

            # 필수 요소 확인
            if 'required_elements' in conditions:
                for req in conditions['required_elements']:
                    selector = self._dict_to_selector(req)
                    if not self.extractor.element_exists(ui_dump, selector):
                        return False, f"Required element not found: {req}"

            # 금지 요소 확인 (에러 다이얼로그 등)
            if 'forbidden_elements' in conditions:
                for forbidden in conditions['forbidden_elements']:
                    selector = ElementSelector(resource_id=forbidden)
                    if self.extractor.element_exists(ui_dump, selector):
                        return False, f"Forbidden element detected: {forbidden}"

            self.logger.debug(f"[PRE-VERIFY] ✓ All pre-conditions passed")
            return True, "Pre-conditions verified"

        except Exception as e:
            self.logger.error(f"[PRE-VERIFY] Error: {e}")
            return False, f"Pre-verification error: {e}"

    def verify_and_get_target(self, target_spec: Dict) -> Tuple[bool, Optional[Dict[str, int]], str]:
        """Target 검증 및 실제 좌표 추출 (핵심!)"""
        try:
            self.logger.debug(f"[TARGET-VERIFY] Finding target element...")

            ui_dump = self.extractor.capture_ui_dump()
            if ui_dump is None:
                return False, None, "Failed to capture UI dump"

            # Primary selector 시도
            element = None
            if 'primary_selector' in target_spec:
                selector = self._dict_to_selector(target_spec['primary_selector'])
                element = self.extractor.find_element(ui_dump, selector)
                if element:
                    self.logger.debug(f"[TARGET-VERIFY] Found via primary selector")

            # Fallback selectors 시도
            if not element and 'fallback_selectors' in target_spec:
                for i, fallback in enumerate(target_spec['fallback_selectors']):
                    selector = self._dict_to_selector(fallback)
                    element = self.extractor.find_element(ui_dump, selector)
                    if element:
                        self.logger.debug(f"[TARGET-VERIFY] Found via fallback #{i+1}")
                        break

            if not element:
                return False, None, "Target element not found"

            # Clickable 확인
            if element.get('clickable') != 'true':
                return False, None, "Element is not clickable"

            # 실제 bounds에서 좌표 추출
            bounds_str = element.get('bounds', '')
            bounds = self.extractor.parse_bounds(bounds_str)
            if not bounds:
                return False, None, "Failed to parse bounds"

            actual_coords = self.extractor.calculate_center(bounds)

            # 예상 좌표와 비교 (검증용)
            if 'expected_coords' in target_spec:
                expected = target_spec['expected_coords']
                # 정규화된 좌표를 실제 좌표로 변환
                device_width, device_height = self._get_device_resolution()
                expected_actual = {
                    'x': int(expected['x'] * device_width),
                    'y': int(expected['y'] * device_height)
                }

                distance = self._euclidean_distance(actual_coords, expected_actual)
                tolerance = target_spec.get('tolerance', 50)

                if distance > tolerance:
                    self.logger.warning(
                        f"[TARGET-VERIFY] Coordinate drift detected: {distance:.1f}px "
                        f"(tolerance: {tolerance}px)"
                    )

            self.logger.debug(f"[TARGET-VERIFY] ✓ Target verified at ({actual_coords['x']}, {actual_coords['y']})")
            return True, actual_coords, "Target verified"

        except Exception as e:
            self.logger.error(f"[TARGET-VERIFY] Error: {e}")
            return False, None, f"Target verification error: {e}"

    def verify_post_conditions(
        self,
        conditions: Dict,
        before_dump: ET.Element
    ) -> Tuple[bool, str]:
        """Post-Click 검증"""
        try:
            self.logger.debug(f"[POST-VERIFY] Starting post-click verification...")

            # 대기
            wait_ms = conditions.get('wait_ms', 1500)
            time.sleep(wait_ms / 1000)

            ui_dump = self.extractor.capture_ui_dump()
            if ui_dump is None:
                return False, "Failed to capture UI dump"

            # 성공 조건 확인 (ALL must pass)
            if 'success_conditions' in conditions:
                for condition in conditions['success_conditions']:
                    passed, message = self._check_condition(condition, ui_dump, before_dump)
                    if not passed:
                        return False, f"Success condition failed: {message}"

            # 실패 조건 확인 (ANY triggers failure)
            if 'failure_conditions' in conditions:
                for condition in conditions['failure_conditions']:
                    passed, message = self._check_condition(condition, ui_dump, before_dump)
                    if passed:  # 실패 조건이 충족되면 실패
                        return False, f"Failure condition detected: {message}"

            self.logger.debug(f"[POST-VERIFY] ✓ All post-conditions passed")
            return True, "Post-conditions verified"

        except Exception as e:
            self.logger.error(f"[POST-VERIFY] Error: {e}")
            return False, f"Post-verification error: {e}"

    def _check_condition(
        self,
        condition: Dict,
        current_dump: ET.Element,
        before_dump: Optional[ET.Element] = None
    ) -> Tuple[bool, str]:
        """개별 조건 확인"""
        cond_type = condition.get('type')

        if cond_type == 'element_exists':
            # resource_id 또는 text로 확인
            if 'resource_id' in condition:
                selector = ElementSelector(resource_id=condition['resource_id'])
                exists = self.extractor.element_exists(current_dump, selector)
                return exists, f"element {condition['resource_id']}"
            elif 'text' in condition:
                selector = ElementSelector(text=condition['text'])
                exists = self.extractor.element_exists(current_dump, selector)
                if not exists:
                    # text_contains로도 확인
                    exists = self.extractor.text_contains(current_dump, condition['text'])
                return exists, f"text '{condition['text']}'"

        elif cond_type == 'element_not_exists':
            if 'resource_id' in condition:
                selector = ElementSelector(resource_id=condition['resource_id'])
                not_exists = not self.extractor.element_exists(current_dump, selector)
                return not_exists, f"element {condition['resource_id']} should not exist"

        elif cond_type == 'text_contains':
            text = condition.get('text', '')
            contains = self.extractor.text_contains(current_dump, text)
            return contains, f"text contains '{text}'"

        elif cond_type == 'screen_changed':
            if before_dump is not None:
                change_percent = self.extractor.calculate_screen_change(before_dump, current_dump)
                min_percent = condition.get('min_percent', 10)
                changed = change_percent >= min_percent
                return changed, f"screen change {change_percent:.1f}% (min: {min_percent}%)"

        return False, f"Unknown condition type: {cond_type}"

    def _dict_to_selector(self, d: Dict) -> ElementSelector:
        """딕셔너리를 ElementSelector로 변환"""
        return ElementSelector(
            resource_id=d.get('resource_id'),
            content_desc=d.get('content_desc'),
            text=d.get('text'),
            class_name=d.get('class'),
            index=d.get('index')
        )

    def _get_device_resolution(self) -> Tuple[int, int]:
        """디바이스 해상도 조회"""
        try:
            result = subprocess.run(
                ["adb", "-s", self.device_id, "shell", "wm", "size"],
                capture_output=True,
                text=True,
                timeout=5
            )

            if result.returncode == 0:
                # "Physical size: 1080x1920" 형식
                output = result.stdout.strip()
                if 'x' in output:
                    size_str = output.split(':')[-1].strip()
                    width, height = map(int, size_str.split('x'))
                    return width, height

        except:
            pass

        # 기본값
        return 1080, 1920

    def _euclidean_distance(self, p1: Dict[str, int], p2: Dict[str, int]) -> float:
        """두 점 사이의 유클리드 거리"""
        import math
        dx = p1['x'] - p2['x']
        dy = p1['y'] - p2['y']
        return math.sqrt(dx * dx + dy * dy)
