"""
NekoBox UI 버전 감지 시스템
UI 덤프를 분석하여 자동으로 버전을 식별
"""

import xml.etree.ElementTree as ET
from typing import Optional, Dict, List
from enum import Enum
from dataclasses import dataclass


class UIVersion(Enum):
    """NekoBox UI 버전"""
    VERSION_1 = "v1"  # 구버전 UI
    VERSION_2 = "v2"  # 신버전 UI
    UNKNOWN = "unknown"


@dataclass
class UIFeatures:
    """UI 특징 데이터"""
    resource_ids: set
    content_descs: set
    texts: set
    has_group_pager: bool
    has_profiles_tab: bool
    has_add_button: bool


class UIVersionDetector:
    """UI 버전 자동 감지기"""

    def __init__(self):
        # 버전별 특징적인 엘리먼트 패턴
        self.version_patterns = {
            UIVersion.VERSION_1: {
                'required_ids': [
                    'moe.nb4a:id/group_pager',
                    'moe.nb4a:id/fab',
                ],
                'required_texts': [],
                'layout_indicators': [
                    'ViewPager',  # 구버전은 ViewPager 기반
                ]
            },
            UIVersion.VERSION_2: {
                'required_ids': [
                    'moe.nb4a:id/profiles_list',
                    'moe.nb4a:id/toolbar',
                ],
                'required_texts': [],
                'layout_indicators': [
                    'RecyclerView',  # 신버전은 RecyclerView 기반
                ]
            }
        }

    def extract_features(self, root: ET.Element) -> UIFeatures:
        """XML 루트에서 UI 특징 추출"""
        resource_ids = set()
        content_descs = set()
        texts = set()

        for node in root.findall('.//node'):
            rid = node.get('resource-id', '')
            desc = node.get('content-desc', '')
            text = node.get('text', '')

            if rid:
                resource_ids.add(rid)
            if desc:
                content_descs.add(desc)
            if text:
                texts.add(text)

        # 주요 엘리먼트 존재 여부 확인
        has_group_pager = 'moe.nb4a:id/group_pager' in resource_ids
        has_profiles_tab = any('profile' in rid.lower() for rid in resource_ids)
        has_add_button = 'moe.nb4a:id/fab' in resource_ids or any(
            'add' in desc.lower() for desc in content_descs
        )

        return UIFeatures(
            resource_ids=resource_ids,
            content_descs=content_descs,
            texts=texts,
            has_group_pager=has_group_pager,
            has_profiles_tab=has_profiles_tab,
            has_add_button=has_add_button
        )

    def match_version(self, features: UIFeatures) -> UIVersion:
        """특징을 기반으로 UI 버전 식별"""
        # 버전1 특징: ViewPager + FAB 버튼
        v1_score = 0
        v1_patterns = self.version_patterns[UIVersion.VERSION_1]

        for rid in v1_patterns['required_ids']:
            if rid in features.resource_ids:
                v1_score += 2

        if features.has_group_pager:
            v1_score += 3

        # 버전2 특징: RecyclerView 기반
        v2_score = 0
        v2_patterns = self.version_patterns[UIVersion.VERSION_2]

        for rid in v2_patterns['required_ids']:
            if rid in features.resource_ids:
                v2_score += 2

        # 특정 텍스트나 content-desc로 추가 점수
        if any('更多选项' in desc or 'More options' in desc for desc in features.content_descs):
            v1_score += 1

        # 점수 비교로 버전 결정
        if v1_score > v2_score and v1_score >= 3:
            return UIVersion.VERSION_1
        elif v2_score > v1_score and v2_score >= 3:
            return UIVersion.VERSION_2
        else:
            # 추가 휴리스틱: group_pager가 있으면 v1
            if features.has_group_pager:
                return UIVersion.VERSION_1

            return UIVersion.UNKNOWN

    def detect_from_xml_root(self, root: ET.Element) -> UIVersion:
        """XML 루트에서 직접 버전 감지"""
        features = self.extract_features(root)
        version = self.match_version(features)
        return version

    def detect_from_xml_string(self, xml_content: str) -> UIVersion:
        """XML 문자열에서 버전 감지"""
        try:
            # XML 선언 찾기
            xml_start = xml_content.find('<?xml')
            if xml_start >= 0:
                xml_content = xml_content[xml_start:]

            root = ET.fromstring(xml_content)
            return self.detect_from_xml_root(root)

        except Exception as e:
            print(f"[ERROR] XML 파싱 실패: {e}")
            return UIVersion.UNKNOWN

    def get_version_info(self, version: UIVersion) -> Dict:
        """버전 정보 반환"""
        version_info = {
            UIVersion.VERSION_1: {
                'name': 'NekoBox UI Version 1',
                'description': 'ViewPager 기반 구버전 UI',
                'characteristics': [
                    'ViewPager (moe.nb4a:id/group_pager) 사용',
                    'FAB 버튼 (moe.nb4a:id/fab) 존재',
                    '우측 상단 메뉴 (更多选项)',
                ]
            },
            UIVersion.VERSION_2: {
                'name': 'NekoBox UI Version 2',
                'description': 'RecyclerView 기반 신버전 UI',
                'characteristics': [
                    'RecyclerView 기반 프로필 목록',
                    '다른 레이아웃 구조',
                    '변경된 메뉴 위치',
                ]
            },
            UIVersion.UNKNOWN: {
                'name': 'Unknown UI Version',
                'description': '식별할 수 없는 UI 버전',
                'characteristics': []
            }
        }

        return version_info.get(version, version_info[UIVersion.UNKNOWN])


class UIVersionCache:
    """디바이스별 UI 버전 캐시"""

    def __init__(self):
        self._cache: Dict[str, UIVersion] = {}

    def get(self, device_id: str) -> Optional[UIVersion]:
        """캐시에서 버전 조회"""
        return self._cache.get(device_id)

    def set(self, device_id: str, version: UIVersion):
        """캐시에 버전 저장"""
        self._cache[device_id] = version

    def clear(self, device_id: Optional[str] = None):
        """캐시 초기화"""
        if device_id:
            self._cache.pop(device_id, None)
        else:
            self._cache.clear()

    def has(self, device_id: str) -> bool:
        """캐시에 버전 정보 존재 여부"""
        return device_id in self._cache


# 전역 캐시 인스턴스
_global_version_cache = UIVersionCache()


def get_ui_version_cache() -> UIVersionCache:
    """전역 버전 캐시 반환"""
    return _global_version_cache