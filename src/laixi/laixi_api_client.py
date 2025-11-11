"""
Laixi REST API Client
Laixi 서버와 통신하여 디바이스 정보, 그룹, 스크린샷 등을 관리
"""

import requests
from typing import List, Dict, Optional, Any
import logging
from pathlib import Path


class LaixiAPIClient:
    """Laixi REST API 클라이언트"""

    def __init__(self, base_url: str = "http://localhost:8080", timeout: int = 2):
        """
        Args:
            base_url: Laixi API 서버 주소 (기본: http://localhost:8080)
            timeout: API 요청 타임아웃 (초, 기본: 2)
        """
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.session = requests.Session()
        self.logger = logging.getLogger(__name__)
        self._is_available = None  # 연결 상태 캐시

    def is_available(self) -> bool:
        """
        Laixi 서버 연결 가능 여부 확인

        Returns:
            True if Laixi server is reachable, False otherwise
        """
        if self._is_available is not None:
            return self._is_available

        try:
            response = self.session.get(
                f"{self.base_url}/api/health",
                timeout=self.timeout
            )
            self._is_available = response.status_code == 200
            return self._is_available
        except (requests.RequestException, requests.ConnectionError):
            self._is_available = False
            return False

    def reset_availability_cache(self):
        """연결 상태 캐시 초기화 (재연결 시도용)"""
        self._is_available = None

    # ==================== Device Management ====================

    def get_device_info(self, device_id: str) -> Optional[Dict[str, Any]]:
        """
        디바이스 상세 정보 조회

        Args:
            device_id: ADB 디바이스 ID

        Returns:
            디바이스 정보 딕셔너리 또는 None (실패 시)
            예상 응답: {
                "device_id": "988919484344525849",
                "device_number": 5,
                "name": "Worker-05",
                "group_id": "group-1",
                "group_name": "Comment Workers",
                "status": "online",
                "model": "SM-G9550",
                ...
            }
        """
        try:
            response = self.session.get(
                f"{self.base_url}/api/devices/{device_id}/info",
                timeout=self.timeout
            )

            if response.status_code == 200:
                return response.json()
            elif response.status_code == 404:
                self.logger.warning(f"Device {device_id} not found in Laixi")
                return None
            else:
                self.logger.error(f"Failed to get device info: {response.status_code}")
                return None

        except requests.RequestException as e:
            self.logger.debug(f"Laixi API request failed: {e}")
            return None

    def list_devices(self) -> List[Dict[str, Any]]:
        """
        모든 디바이스 목록 조회

        Returns:
            디바이스 정보 리스트
        """
        try:
            response = self.session.get(
                f"{self.base_url}/api/devices",
                timeout=self.timeout
            )

            if response.status_code == 200:
                return response.json().get("devices", [])
            else:
                self.logger.error(f"Failed to list devices: {response.status_code}")
                return []

        except requests.RequestException as e:
            self.logger.debug(f"Laixi API request failed: {e}")
            return []

    def edit_device_name(self, device_id: str, name: str) -> bool:
        """
        디바이스 이름 변경

        Args:
            device_id: ADB 디바이스 ID
            name: 새 디바이스 이름

        Returns:
            성공 여부
        """
        try:
            response = self.session.put(
                f"{self.base_url}/api/devices/{device_id}",
                json={"name": name},
                timeout=self.timeout
            )

            success = response.status_code in (200, 204)
            if success:
                self.logger.info(f"Device {device_id} renamed to '{name}'")
            else:
                self.logger.error(f"Failed to rename device: {response.status_code}")
            return success

        except requests.RequestException as e:
            self.logger.debug(f"Laixi API request failed: {e}")
            return False

    def modify_device_number(self, device_id: str, device_number: int) -> bool:
        """
        디바이스 번호 변경

        Args:
            device_id: ADB 디바이스 ID
            device_number: 새 디바이스 번호

        Returns:
            성공 여부
        """
        try:
            response = self.session.put(
                f"{self.base_url}/api/devices/{device_id}/number",
                json={"number": device_number},
                timeout=self.timeout
            )

            success = response.status_code in (200, 204)
            if success:
                self.logger.info(f"Device {device_id} number set to {device_number}")
            else:
                self.logger.error(f"Failed to set device number: {response.status_code}")
            return success

        except requests.RequestException as e:
            self.logger.debug(f"Laixi API request failed: {e}")
            return False

    # ==================== Screenshot ====================

    def get_screenshot(self, device_id: str, save_path: Optional[Path] = None) -> Optional[bytes]:
        """
        디바이스 스크린샷 캡처 (ADB보다 3-5배 빠름)

        Args:
            device_id: ADB 디바이스 ID
            save_path: 저장 경로 (선택, None이면 바이너리만 반환)

        Returns:
            PNG 바이너리 데이터 또는 None (실패 시)
        """
        try:
            response = self.session.get(
                f"{self.base_url}/api/devices/{device_id}/screenshot",
                timeout=5  # 스크린샷은 조금 더 긴 타임아웃
            )

            if response.status_code == 200:
                screenshot_data = response.content

                # 파일로 저장 (옵션)
                if save_path:
                    save_path.parent.mkdir(parents=True, exist_ok=True)
                    with open(save_path, "wb") as f:
                        f.write(screenshot_data)
                    self.logger.info(f"Screenshot saved to {save_path}")

                return screenshot_data
            else:
                self.logger.error(f"Failed to get screenshot: {response.status_code}")
                return None

        except requests.RequestException as e:
            self.logger.debug(f"Laixi API request failed: {e}")
            return None

    # ==================== Clipboard ====================

    def send_clipboard(self, device_id: str, text: str) -> bool:
        """
        디바이스 클립보드에 텍스트 설정

        Args:
            device_id: ADB 디바이스 ID
            text: 클립보드에 설정할 텍스트

        Returns:
            성공 여부
        """
        try:
            response = self.session.post(
                f"{self.base_url}/api/devices/{device_id}/clipboard",
                json={"text": text},
                timeout=self.timeout
            )

            success = response.status_code in (200, 204)
            if not success:
                self.logger.error(f"Failed to set clipboard: {response.status_code}")
            return success

        except requests.RequestException as e:
            self.logger.debug(f"Laixi API request failed: {e}")
            return False

    def get_clipboard(self, device_id: str) -> Optional[str]:
        """
        디바이스 클립보드 텍스트 읽기

        Args:
            device_id: ADB 디바이스 ID

        Returns:
            클립보드 텍스트 또는 None (실패 시)
        """
        try:
            response = self.session.get(
                f"{self.base_url}/api/devices/{device_id}/clipboard",
                timeout=self.timeout
            )

            if response.status_code == 200:
                return response.json().get("text", "")
            else:
                self.logger.error(f"Failed to get clipboard: {response.status_code}")
                return None

        except requests.RequestException as e:
            self.logger.debug(f"Laixi API request failed: {e}")
            return None

    # ==================== Text Input ====================

    def input_text(self, device_id: str, text: str) -> bool:
        """
        디바이스에 텍스트 입력 (ADB보다 안정적, 이모지/한글 완벽 지원)

        Args:
            device_id: ADB 디바이스 ID
            text: 입력할 텍스트

        Returns:
            성공 여부
        """
        try:
            response = self.session.post(
                f"{self.base_url}/api/devices/{device_id}/input",
                json={"text": text},
                timeout=self.timeout
            )

            success = response.status_code in (200, 204)
            if not success:
                self.logger.error(f"Failed to input text: {response.status_code}")
            return success

        except requests.RequestException as e:
            self.logger.debug(f"Laixi API request failed: {e}")
            return False

    # ==================== Group Management ====================

    def create_group(self, name: str, device_ids: List[str]) -> Optional[str]:
        """
        디바이스 그룹 생성

        Args:
            name: 그룹 이름
            device_ids: 그룹에 포함할 디바이스 ID 리스트

        Returns:
            생성된 그룹 ID 또는 None (실패 시)
        """
        try:
            response = self.session.post(
                f"{self.base_url}/api/groups",
                json={"name": name, "devices": device_ids},
                timeout=self.timeout
            )

            if response.status_code in (200, 201):
                group_id = response.json().get("group_id")
                self.logger.info(f"Group '{name}' created with ID: {group_id}")
                return group_id
            else:
                self.logger.error(f"Failed to create group: {response.status_code}")
                return None

        except requests.RequestException as e:
            self.logger.debug(f"Laixi API request failed: {e}")
            return None

    def delete_group(self, group_id: str) -> bool:
        """
        디바이스 그룹 삭제

        Args:
            group_id: 그룹 ID

        Returns:
            성공 여부
        """
        try:
            response = self.session.delete(
                f"{self.base_url}/api/groups/{group_id}",
                timeout=self.timeout
            )

            success = response.status_code in (200, 204)
            if success:
                self.logger.info(f"Group {group_id} deleted")
            else:
                self.logger.error(f"Failed to delete group: {response.status_code}")
            return success

        except requests.RequestException as e:
            self.logger.debug(f"Laixi API request failed: {e}")
            return False

    def move_device_to_group(self, device_id: str, group_id: str) -> bool:
        """
        디바이스를 그룹으로 이동

        Args:
            device_id: ADB 디바이스 ID
            group_id: 대상 그룹 ID

        Returns:
            성공 여부
        """
        try:
            response = self.session.post(
                f"{self.base_url}/api/groups/{group_id}/devices",
                json={"device_id": device_id},
                timeout=self.timeout
            )

            success = response.status_code in (200, 204)
            if success:
                self.logger.info(f"Device {device_id} moved to group {group_id}")
            else:
                self.logger.error(f"Failed to move device: {response.status_code}")
            return success

        except requests.RequestException as e:
            self.logger.debug(f"Laixi API request failed: {e}")
            return False


# ==================== Factory Function ====================

def create_laixi_client(
    base_url: str = "http://localhost:8080",
    timeout: int = 2,
    check_availability: bool = True
) -> Optional[LaixiAPIClient]:
    """
    Laixi API 클라이언트 생성 (헬퍼 함수)

    Args:
        base_url: Laixi API 서버 주소
        timeout: API 요청 타임아웃 (초)
        check_availability: 생성 시 연결 가능 여부 확인 (False면 무조건 생성)

    Returns:
        LaixiAPIClient 인스턴스 또는 None (연결 불가 시)
    """
    client = LaixiAPIClient(base_url=base_url, timeout=timeout)

    if check_availability and not client.is_available():
        logging.getLogger(__name__).warning(
            f"Laixi server not available at {base_url}. "
            "GUI will use fallback device numbering."
        )
        return None

    return client
