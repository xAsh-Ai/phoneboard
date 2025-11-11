"""
Laixi Device Mapper
Laixi 디바이스 번호 매핑 관리 (파일 기반)

REST API가 없는 경우 수동 매핑 파일을 사용하여
GUI와 Laixi 간 디바이스 번호를 동기화합니다.
"""

import json
from pathlib import Path
from typing import Dict, Optional
import logging


class LaixiDeviceMapper:
    """Laixi 디바이스 매핑 관리자 (파일 기반)"""

    def __init__(self, mapping_file: Optional[Path] = None):
        """
        Args:
            mapping_file: 매핑 JSON 파일 경로 (기본: config/laixi_device_mapping.json)
        """
        if mapping_file is None:
            mapping_file = Path("config/laixi_device_mapping.json")

        self.mapping_file = Path(mapping_file)
        self.logger = logging.getLogger(__name__)
        self._device_map = {}
        self._load_mapping()

    def _load_mapping(self) -> None:
        """매핑 파일 로드"""
        if not self.mapping_file.exists():
            self.logger.warning(f"Laixi mapping file not found: {self.mapping_file}")
            self.logger.info("Using fallback device numbering")
            return

        try:
            with open(self.mapping_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
                self._device_map = data.get("devices", {})
                self.logger.info(f"Loaded Laixi mapping for {len(self._device_map)} devices")
        except Exception as e:
            self.logger.error(f"Failed to load Laixi mapping: {e}")
            self._device_map = {}

    def reload(self) -> None:
        """매핑 파일 재로드"""
        self._load_mapping()

    def get_device_info(self, device_id: str) -> Optional[Dict]:
        """
        디바이스 정보 조회

        Args:
            device_id: ADB 디바이스 ID

        Returns:
            디바이스 정보 딕셔너리 또는 None
            {
                "laixi_number": 5,
                "name": "Worker-05",
                "group": "Comment Workers"
            }
        """
        return self._device_map.get(device_id)

    def get_device_number(self, device_id: str) -> Optional[int]:
        """
        디바이스 번호만 조회

        Args:
            device_id: ADB 디바이스 ID

        Returns:
            Laixi 디바이스 번호 또는 None
        """
        device_info = self.get_device_info(device_id)
        if device_info:
            return device_info.get("laixi_number")
        return None

    def get_device_name(self, device_id: str) -> Optional[str]:
        """
        디바이스 이름만 조회

        Args:
            device_id: ADB 디바이스 ID

        Returns:
            디바이스 이름 또는 None
        """
        device_info = self.get_device_info(device_id)
        if device_info:
            return device_info.get("name")
        return None

    def update_device(self, device_id: str, laixi_number: int,
                     name: Optional[str] = None, group: Optional[str] = None) -> bool:
        """
        디바이스 정보 업데이트 (매핑 파일 수정)

        Args:
            device_id: ADB 디바이스 ID
            laixi_number: Laixi 디바이스 번호
            name: 디바이스 이름 (선택)
            group: 그룹 이름 (선택)

        Returns:
            성공 여부
        """
        try:
            # 현재 데이터 로드
            if self.mapping_file.exists():
                with open(self.mapping_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
            else:
                data = {
                    "description": "Laixi 디바이스 번호 매핑 파일",
                    "last_updated": "",
                    "devices": {}
                }

            # 디바이스 정보 업데이트
            if device_id not in data["devices"]:
                data["devices"][device_id] = {}

            data["devices"][device_id]["laixi_number"] = laixi_number
            if name:
                data["devices"][device_id]["name"] = name
            if group:
                data["devices"][device_id]["group"] = group

            # 파일 저장
            from datetime import datetime
            data["last_updated"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

            self.mapping_file.parent.mkdir(parents=True, exist_ok=True)
            with open(self.mapping_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)

            # 메모리 업데이트
            self._device_map = data["devices"]
            self.logger.info(f"Updated device {device_id}: number={laixi_number}")
            return True

        except Exception as e:
            self.logger.error(f"Failed to update device mapping: {e}")
            return False

    def is_available(self) -> bool:
        """
        매핑 파일 사용 가능 여부

        Returns:
            매핑 파일이 존재하고 유효한지 여부
        """
        return len(self._device_map) > 0

    def get_all_devices(self) -> Dict[str, Dict]:
        """
        모든 디바이스 매핑 반환

        Returns:
            {device_id: {laixi_number, name, group}, ...}
        """
        return self._device_map.copy()


# ==================== Factory Function ====================

def create_device_mapper(mapping_file: Optional[Path] = None) -> LaixiDeviceMapper:
    """
    Laixi 디바이스 매퍼 생성 (헬퍼 함수)

    Args:
        mapping_file: 매핑 파일 경로 (None이면 기본 경로 사용)

    Returns:
        LaixiDeviceMapper 인스턴스
    """
    return LaixiDeviceMapper(mapping_file=mapping_file)
