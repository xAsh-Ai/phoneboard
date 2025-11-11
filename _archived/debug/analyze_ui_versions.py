"""
NekoBox UI 버전 분석 스크립트
수집된 UI 덤프를 분석하여 버전별 차이점을 식별
"""

import xml.etree.ElementTree as ET
from pathlib import Path
from collections import defaultdict
from typing import Dict, List, Set
import json


class UIElementInfo:
    """UI 엘리먼트 정보"""

    def __init__(self, resource_id: str, content_desc: str, text: str, class_name: str, bounds: str):
        self.resource_id = resource_id
        self.content_desc = content_desc
        self.text = text
        self.class_name = class_name
        self.bounds = bounds

    def __repr__(self):
        parts = []
        if self.resource_id:
            parts.append(f"id={self.resource_id}")
        if self.content_desc:
            parts.append(f"desc={self.content_desc}")
        if self.text:
            parts.append(f"text={self.text}")
        return f"<{self.class_name} {' '.join(parts)}>"


class NekoBoxUIAnalyzer:
    """NekoBox UI 버전 분석기"""

    def __init__(self, dump_dir: str = "ui_dumps/device_dumps"):
        self.dump_dir = Path(dump_dir)
        self.device_ui_data = {}  # device_id -> UI elements
        self.version_signatures = defaultdict(list)  # signature -> device_ids

    def load_xml_file(self, xml_file: Path) -> ET.Element:
        """XML 파일 로드"""
        try:
            content = xml_file.read_text(encoding='utf-8')

            # XML 선언 찾기
            xml_start = content.find('<?xml')
            if xml_start >= 0:
                content = content[xml_start:]

            return ET.fromstring(content)

        except Exception as e:
            print(f"[ERROR] {xml_file.name} 파싱 실패: {e}")
            return None

    def extract_elements(self, root: ET.Element) -> List[UIElementInfo]:
        """UI 엘리먼트 추출"""
        elements = []

        for node in root.findall('.//node'):
            resource_id = node.get('resource-id', '')
            content_desc = node.get('content-desc', '')
            text = node.get('text', '')
            class_name = node.get('class', '')
            bounds = node.get('bounds', '')

            # 의미 있는 정보가 있는 엘리먼트만 추출
            if resource_id or content_desc or text:
                elements.append(UIElementInfo(
                    resource_id=resource_id,
                    content_desc=content_desc,
                    text=text,
                    class_name=class_name,
                    bounds=bounds
                ))

        return elements

    def extract_key_features(self, elements: List[UIElementInfo]) -> Dict:
        """주요 특징 추출 (버전 식별용)"""
        features = {
            'resource_ids': set(),
            'content_descs': set(),
            'texts': set(),
            'button_texts': [],
            'menu_items': [],
        }

        for elem in elements:
            if elem.resource_id:
                features['resource_ids'].add(elem.resource_id)

            if elem.content_desc:
                features['content_descs'].add(elem.content_desc)

            if elem.text:
                features['texts'].add(elem.text)

                # 버튼이나 메뉴 항목으로 보이는 텍스트
                if 'Button' in elem.class_name or 'TextView' in elem.class_name:
                    if len(elem.text) < 30:  # 짧은 텍스트만
                        features['button_texts'].append(elem.text)

        return features

    def generate_signature(self, features: Dict) -> str:
        """UI 버전 시그니처 생성"""
        # 주요 식별 가능한 resource-id들로 시그니처 생성
        key_ids = sorted([
            rid for rid in features['resource_ids']
            if 'nb4a' in rid  # NekoBox 패키지 관련 ID만
        ])

        # 주요 텍스트들
        key_texts = sorted([
            text for text in features['texts']
            if any(keyword in text.lower() for keyword in ['profile', 'config', 'socks', 'http', 'server'])
        ])

        signature_parts = []
        if key_ids:
            signature_parts.append(f"IDs:{','.join(key_ids[:5])}")
        if key_texts:
            signature_parts.append(f"Texts:{','.join(key_texts[:3])}")

        return "|".join(signature_parts) if signature_parts else "UNKNOWN"

    def analyze_all_dumps(self):
        """모든 덤프 파일 분석"""
        xml_files = list(self.dump_dir.glob("nekobox_main_*.xml"))

        if not xml_files:
            print(f"[ERROR] {self.dump_dir}에 덤프 파일이 없습니다!")
            return

        print(f"총 {len(xml_files)}개 덤프 파일 발견\n")

        for xml_file in xml_files:
            print(f"분석 중: {xml_file.name}")

            root = self.load_xml_file(xml_file)
            if root is None:
                continue

            elements = self.extract_elements(root)
            features = self.extract_key_features(elements)
            signature = self.generate_signature(features)

            # 디바이스 ID 추출 (파일명에서)
            device_id = xml_file.stem.replace('nekobox_main_', '')

            self.device_ui_data[device_id] = {
                'file': xml_file.name,
                'elements': elements,
                'features': features,
                'signature': signature
            }

            self.version_signatures[signature].append(device_id)

            print(f"  엘리먼트 수: {len(elements)}")
            print(f"  리소스 ID 수: {len(features['resource_ids'])}")
            print(f"  버튼/텍스트 수: {len(features['button_texts'])}")
            print()

    def print_version_analysis(self):
        """버전 분석 결과 출력"""
        print("\n" + "="*80)
        print("UI 버전 분석 결과")
        print("="*80 + "\n")

        print(f"발견된 UI 패턴 수: {len(self.version_signatures)}\n")

        for i, (signature, device_ids) in enumerate(self.version_signatures.items(), 1):
            print(f"[패턴 {i}] - {len(device_ids)}개 디바이스")
            print(f"시그니처: {signature[:100]}...")
            print(f"디바이스:")
            for device_id in device_ids:
                print(f"  - {device_id}")
            print()

            # 첫 번째 디바이스의 주요 특징 출력
            if device_ids:
                sample_device = device_ids[0]
                features = self.device_ui_data[sample_device]['features']

                print(f"  주요 Resource IDs:")
                for rid in sorted(features['resource_ids'])[:10]:
                    if 'nb4a' in rid:
                        print(f"    - {rid}")

                print(f"\n  주요 텍스트:")
                for text in sorted(features['texts'])[:10]:
                    if text and len(text) < 30:
                        print(f"    - {text}")

            print("\n" + "-"*80 + "\n")

    def compare_versions(self):
        """버전 간 차이점 비교"""
        if len(self.version_signatures) < 2:
            print("[INFO] 버전이 하나만 발견되었습니다.")
            return

        print("\n" + "="*80)
        print("버전 간 차이점 분석")
        print("="*80 + "\n")

        signatures = list(self.version_signatures.keys())
        version1_devices = self.version_signatures[signatures[0]]
        version2_devices = self.version_signatures[signatures[1]]

        v1_features = self.device_ui_data[version1_devices[0]]['features']
        v2_features = self.device_ui_data[version2_devices[0]]['features']

        # Resource ID 차이
        v1_only_ids = v1_features['resource_ids'] - v2_features['resource_ids']
        v2_only_ids = v2_features['resource_ids'] - v1_features['resource_ids']
        common_ids = v1_features['resource_ids'] & v2_features['resource_ids']

        print(f"공통 Resource IDs: {len(common_ids)}")
        print(f"버전1 전용 IDs: {len(v1_only_ids)}")
        print(f"버전2 전용 IDs: {len(v2_only_ids)}\n")

        if v1_only_ids:
            print("버전1 전용 IDs:")
            for rid in sorted(v1_only_ids)[:10]:
                if 'nb4a' in rid:
                    print(f"  - {rid}")

        if v2_only_ids:
            print("\n버전2 전용 IDs:")
            for rid in sorted(v2_only_ids)[:10]:
                if 'nb4a' in rid:
                    print(f"  - {rid}")

        # 텍스트 차이
        v1_only_texts = v1_features['texts'] - v2_features['texts']
        v2_only_texts = v2_features['texts'] - v1_features['texts']

        if v1_only_texts:
            print("\n버전1 전용 텍스트:")
            for text in sorted(v1_only_texts)[:10]:
                if text and len(text) < 30:
                    print(f"  - {text}")

        if v2_only_texts:
            print("\n버전2 전용 텍스트:")
            for text in sorted(v2_only_texts)[:10]:
                if text and len(text) < 30:
                    print(f"  - {text}")

    def export_analysis(self, output_file: str = "ui_version_analysis.json"):
        """분석 결과를 JSON으로 저장"""
        output_data = {
            'version_count': len(self.version_signatures),
            'versions': {}
        }

        for i, (signature, device_ids) in enumerate(self.version_signatures.items(), 1):
            sample_device = device_ids[0]
            features = self.device_ui_data[sample_device]['features']

            output_data['versions'][f'version_{i}'] = {
                'signature': signature,
                'device_count': len(device_ids),
                'device_ids': device_ids,
                'resource_ids': sorted(list(features['resource_ids'])),
                'content_descs': sorted(list(features['content_descs'])),
                'sample_texts': sorted(list(features['texts']))[:20]
            }

        output_path = Path(output_file)
        output_path.write_text(json.dumps(output_data, indent=2, ensure_ascii=False), encoding='utf-8')
        print(f"\n[OK] 분석 결과 저장: {output_file}")


def main():
    """메인 실행 함수"""
    print("=" * 80)
    print("NekoBox UI 버전 분석")
    print("=" * 80 + "\n")

    analyzer = NekoBoxUIAnalyzer()
    analyzer.analyze_all_dumps()
    analyzer.print_version_analysis()
    analyzer.compare_versions()
    analyzer.export_analysis()

    print("\n" + "=" * 80)
    print("분석 완료!")
    print("=" * 80)


if __name__ == "__main__":
    main()