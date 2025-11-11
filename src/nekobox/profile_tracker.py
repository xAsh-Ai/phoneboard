"""
NekoBox 프로필 배포 추적 시스템
배포된 프로필 정보를 JSON 파일에 저장하고 조회
"""

import json
from pathlib import Path
from typing import Dict, Optional
from datetime import datetime


class ProfileTracker:
    """NekoBox 프로필 배포 추적기"""

    def __init__(self, storage_file: Path = None):
        """
        Args:
            storage_file: 프로필 정보 저장 파일 경로
        """
        if storage_file is None:
            storage_file = Path(__file__).parent.parent.parent / "proxy_assignments.json"

        self.storage_file = Path(storage_file)
        self.profiles: Dict[str, Dict] = {}

        # 기존 데이터 로드
        self.load()

    def load(self) -> bool:
        """저장된 프로필 정보 로드"""
        if not self.storage_file.exists():
            print(f"[INFO] 프로필 추적 파일 없음: {self.storage_file}")
            return False

        try:
            with open(self.storage_file, 'r', encoding='utf-8') as f:
                self.profiles = json.load(f)

            print(f"[OK] {len(self.profiles)}개 프로필 로드됨 from {self.storage_file}")
            return True

        except Exception as e:
            print(f"[ERROR] 프로필 로드 실패: {e}")
            return False

    def save(self) -> bool:
        """프로필 정보 저장"""
        try:
            with open(self.storage_file, 'w', encoding='utf-8') as f:
                json.dump(self.profiles, f, ensure_ascii=False, indent=2)

            return True

        except Exception as e:
            print(f"[ERROR] 프로필 저장 실패: {e}")
            return False

    def record_deployment(
        self,
        device_id: str,
        server: str,
        port: int,
        username: str = None,
        password: str = None,
        protocol: str = "socks5",
        validation_status: str = "unknown",
        health_check_passed: bool = None,
        validation_error: str = None
    ) -> bool:
        """
        프로필 배포 기록 (IP 파이프라인 검증 정보 포함)

        Args:
            device_id: 디바이스 ID
            server: 프록시 서버 IP
            port: 프록시 포트
            username: 사용자명 (선택)
            password: 비밀번호 (선택)
            protocol: 프로토콜 (기본: socks5)
            validation_status: 검증 상태 ("valid", "invalid", "unknown")
            health_check_passed: 헬스 체크 통과 여부 (True/False/None)
            validation_error: 검증 실패 시 에러 메시지

        Returns:
            저장 성공 여부
        """
        profile_data = {
            "server": server,
            "port": port,
            "username": username,
            "password": password,
            "protocol": protocol,
            "deployed_at": datetime.now().isoformat(),
            "status": "active",
            # IP 파이프라인 검증 정보 (2025-10-31)
            "validation_status": validation_status,
            "health_check_passed": health_check_passed,
            "validation_error": validation_error
        }

        self.profiles[device_id] = profile_data

        # 즉시 저장
        success = self.save()
        if success:
            print(f"[OK] {device_id} 프로필 기록: {server}:{port}")

        return success

    def get_profile(self, device_id: str) -> Optional[Dict]:
        """
        디바이스의 프로필 정보 조회 (IP 파이프라인 검증 정보 포함)

        Args:
            device_id: 디바이스 ID

        Returns:
            프로필 정보 딕셔너리 또는 None

        Note:
            Backward compatibility: 기존 JSON 파일에 validation 필드가 없어도 안전하게 처리
        """
        profile = self.profiles.get(device_id)

        if profile:
            # Backward compatibility: 기존 프로필에 validation 필드 추가 (기본값)
            profile.setdefault('validation_status', 'unknown')
            profile.setdefault('health_check_passed', None)
            profile.setdefault('validation_error', None)

        return profile

    def remove_profile(self, device_id: str) -> bool:
        """
        프로필 기록 삭제

        Args:
            device_id: 디바이스 ID

        Returns:
            삭제 성공 여부
        """
        if device_id in self.profiles:
            del self.profiles[device_id]
            success = self.save()
            if success:
                print(f"[OK] {device_id} 프로필 기록 삭제")
            return success

        print(f"[WARNING] {device_id} 프로필 없음")
        return False

    def get_all_profiles(self) -> Dict[str, Dict]:
        """모든 프로필 정보 반환"""
        return self.profiles.copy()

    def update_status(self, device_id: str, status: str) -> bool:
        """
        프로필 상태 업데이트

        Args:
            device_id: 디바이스 ID
            status: 새 상태 (active, inactive, error 등)

        Returns:
            업데이트 성공 여부
        """
        if device_id in self.profiles:
            self.profiles[device_id]["status"] = status
            self.profiles[device_id]["updated_at"] = datetime.now().isoformat()
            return self.save()

        print(f"[WARNING] {device_id} 프로필 없음")
        return False

    def clear_all(self) -> bool:
        """모든 프로필 기록 삭제"""
        self.profiles.clear()
        success = self.save()
        if success:
            print(f"[OK] 모든 프로필 기록 삭제")
        return success


def test_profile_tracker():
    """테스트 함수"""
    print("=" * 70)
    print("ProfileTracker 테스트")
    print("=" * 70)

    # 트래커 초기화
    tracker = ProfileTracker()

    # 테스트 프로필 기록
    print("\n테스트 프로필 기록:")
    tracker.record_deployment(
        device_id="98896a33495647535a",
        server="211.254.24.43",
        port=4020,
        username="nicegolf",
        password="1234"
    )

    tracker.record_deployment(
        device_id="988919484344525849",
        server="211.254.24.43",
        port=4020,
        username="nicegolf",
        password="1234"
    )

    # 조회 테스트
    print("\n프로필 조회:")
    profile = tracker.get_profile("98896a33495647535a")
    if profile:
        print(f"  Device: 98896a33495647535a")
        print(f"  Server: {profile['server']}:{profile['port']}")
        print(f"  Protocol: {profile['protocol']}")
        print(f"  Deployed: {profile['deployed_at']}")

    # 전체 목록
    print("\n전체 프로필 목록:")
    all_profiles = tracker.get_all_profiles()
    for device_id, profile in all_profiles.items():
        print(f"  {device_id[-4:]}: {profile['server']}:{profile['port']}")

    print("\n파일 저장 위치:")
    print(f"  {tracker.storage_file}")


if __name__ == "__main__":
    test_profile_tracker()
