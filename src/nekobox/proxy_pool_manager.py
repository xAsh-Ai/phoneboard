"""
프록시 풀 관리 시스템
ip.txt에서 프록시 목록을 로드하고 디바이스에 자동 할당

[2025-10-31 업데이트]
- IP 파이프라인 검증 통합 (IPValidator, IPLoader)
- 병렬 헬스 체크 지원
- 검증 필드 추가 (validation_status, health_check_passed, validation_error)
"""

import re
import logging
from pathlib import Path
from typing import List, Dict, Optional
from dataclasses import dataclass
from concurrent.futures import ThreadPoolExecutor, as_completed

# IP 파이프라인 검증 모듈 import
from src.utils.ip_validator import IPValidator, HEALTH_CHECK_CONFIG
from src.utils.ip_loader import IPLoader, IP_LOADER_CONFIG

# 로깅 설정
logger = logging.getLogger(__name__)


@dataclass
class ProxyServer:
    """프록시 서버 정보"""
    ip: str
    port: int
    username: str
    password: str
    protocol: str = "socks5"  # socks5, http, https
    assigned_device: Optional[str] = None  # 할당된 디바이스 ID
    is_active: bool = True
    # IP 파이프라인 검증 필드 추가 (2025-10-31)
    validation_status: str = "unknown"  # "valid", "invalid", "unknown"
    health_check_passed: Optional[bool] = None  # True/False/None
    validation_error: Optional[str] = None  # 검증 실패 시 에러 메시지

    def to_url(self) -> str:
        """프록시 URL 형식으로 반환"""
        if self.username and self.password:
            return f"{self.protocol}://{self.username}:{self.password}@{self.ip}:{self.port}"
        return f"{self.protocol}://{self.ip}:{self.port}"

    def to_dict(self) -> Dict:
        """딕셔너리로 변환"""
        return {
            "ip": self.ip,
            "port": self.port,
            "username": self.username,
            "password": self.password,
            "protocol": self.protocol,
            "assigned_device": self.assigned_device,
            "is_active": self.is_active,
            "url": self.to_url(),
            # IP 파이프라인 검증 정보
            "validation_status": self.validation_status,
            "health_check_passed": self.health_check_passed,
            "validation_error": self.validation_error
        }


class ProxyPoolManager:
    """프록시 풀 관리자"""

    def __init__(self, ip_file: Path = None):
        """
        Args:
            ip_file: ip.txt 파일 경로 (기본: 프로젝트 루트의 ip.txt)
        """
        if ip_file is None:
            ip_file = Path(__file__).parent.parent.parent / "ip.txt"

        self.ip_file = Path(ip_file)
        self.proxy_pool: List[ProxyServer] = []
        self.device_assignments: Dict[str, ProxyServer] = {}  # device_id -> ProxyServer

        # ip.txt 로드
        if self.ip_file.exists():
            self.load_proxies()
        else:
            print(f"[WARNING] ip.txt not found at {self.ip_file}")

    def load_proxies(self) -> int:
        """
        ip.txt에서 프록시 목록 로드 및 검증

        [2025-10-31 업데이트]
        - IPLoader 사용: UTF-8-sig, 재시도 로직, 코멘트 처리
        - IPValidator 사용: 포맷 검증, 포트 검증
        - 병렬 헬스 체크: ThreadPoolExecutor로 < 2s 성능 목표

        Returns:
            로드된 프록시 개수 (검증 통과한 것만)
        """
        self.proxy_pool.clear()

        try:
            # Step 1: IPLoader로 ip.txt 로드
            loader = IPLoader(str(self.ip_file), IP_LOADER_CONFIG)
            raw_proxies = loader.load_proxies()

            logger.info(f"[프록시 로드] {len(raw_proxies)}개 프록시를 {self.ip_file}에서 로드함")

            # Step 2: IPValidator로 포맷 검증
            validator = IPValidator(HEALTH_CHECK_CONFIG)
            validated_proxies = []

            for proxy_dict in raw_proxies:
                # IP 포맷 검증
                ip_valid, ip_error = validator.validate_ip_format(proxy_dict['ip'])
                if not ip_valid:
                    logger.error(f"[검증 실패] IP 포맷 오류: {proxy_dict['ip']} - {ip_error}")
                    continue

                # 포트 검증
                port_valid, port_error = validator.validate_port(proxy_dict['port'])
                if not port_valid:
                    logger.error(f"[검증 실패] 포트 오류: {proxy_dict['port']} - {port_error}")
                    continue

                validated_proxies.append(proxy_dict)

            logger.info(f"[포맷 검증] {len(validated_proxies)}/{len(raw_proxies)}개 프록시가 포맷 검증 통과")

            # Step 3: 헬스 체크 (설정에서 활성화된 경우)
            if HEALTH_CHECK_CONFIG.get('enabled', True):
                healthy_proxies = self._parallel_health_check(validated_proxies, validator)
            else:
                logger.warning("[헬스 체크 비활성화] 포맷 검증만 수행")
                healthy_proxies = validated_proxies

            # Step 4: ProxyServer 객체 생성 및 풀에 추가
            for proxy_dict in healthy_proxies:
                proxy = ProxyServer(
                    ip=proxy_dict['ip'],
                    port=proxy_dict['port'],
                    username=proxy_dict.get('username'),
                    password=proxy_dict.get('password'),
                    protocol="socks5",
                    validation_status=proxy_dict.get('validation_status', 'valid'),
                    health_check_passed=proxy_dict.get('health_check_passed', True),
                    validation_error=proxy_dict.get('validation_error')
                )
                self.proxy_pool.append(proxy)

            logger.info(f"[프록시 풀] {len(self.proxy_pool)}개 프록시가 최종적으로 풀에 추가됨")
            print(f"[OK] {len(self.proxy_pool)}개 검증된 프록시 로드 완료 (총 {len(raw_proxies)}개 중)")

            return len(self.proxy_pool)

        except FileNotFoundError as e:
            logger.error(f"[로드 실패] ip.txt 파일을 찾을 수 없음: {e}")
            print(f"[ERROR] ip.txt not found: {e}")
            return 0

        except PermissionError as e:
            logger.error(f"[로드 실패] 파일 접근 권한 오류 (OneDrive 잠금?): {e}")
            print(f"[ERROR] File lock: {e}")
            return 0

        except Exception as e:
            logger.error(f"[로드 실패] 예상치 못한 오류: {e}", exc_info=True)
            print(f"[ERROR] Unexpected error: {e}")
            return 0

    def _parallel_health_check(self, proxies: List[Dict], validator: IPValidator) -> List[Dict]:
        """
        병렬로 프록시 헬스 체크 수행

        Args:
            proxies: 검증할 프록시 리스트 (dict 형식)
            validator: IPValidator 인스턴스

        Returns:
            헬스 체크를 통과한 프록시 리스트
        """
        healthy_proxies = []
        max_workers = HEALTH_CHECK_CONFIG.get('parallel_workers', 16)

        logger.info(f"[헬스 체크 시작] {len(proxies)}개 프록시를 {max_workers} worker로 병렬 검사")

        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            # 모든 헬스 체크 제출
            future_to_proxy = {
                executor.submit(
                    validator.health_check_socks5,
                    p['ip'],
                    p['port'],
                    p.get('username'),
                    p.get('password')
                ): p for p in proxies
            }

            # 결과 수집
            for future in as_completed(future_to_proxy):
                proxy_dict = future_to_proxy[future]
                try:
                    is_healthy, error_msg = future.result()

                    if is_healthy:
                        proxy_dict['validation_status'] = 'valid'
                        proxy_dict['health_check_passed'] = True
                        healthy_proxies.append(proxy_dict)
                        logger.info(f"✓ {proxy_dict['ip']}:{proxy_dict['port']} - 헬스 체크 통과")
                    else:
                        proxy_dict['validation_status'] = 'invalid'
                        proxy_dict['health_check_passed'] = False
                        proxy_dict['validation_error'] = error_msg
                        logger.warning(f"✗ {proxy_dict['ip']}:{proxy_dict['port']} - {error_msg}")

                except Exception as e:
                    logger.error(f"[헬스 체크 예외] {proxy_dict['ip']}: {e}")
                    proxy_dict['validation_status'] = 'invalid'
                    proxy_dict['validation_error'] = str(e)

        logger.info(f"[헬스 체크 완료] {len(healthy_proxies)}/{len(proxies)}개 프록시가 헬스 체크 통과")
        return healthy_proxies

    def get_available_proxy(self) -> Optional[ProxyServer]:
        """할당되지 않은 프록시 하나 가져오기"""
        for proxy in self.proxy_pool:
            if proxy.is_active and proxy.assigned_device is None:
                return proxy
        return None

    def assign_proxy(self, device_id: str, proxy_index: Optional[int] = None) -> Optional[ProxyServer]:
        """
        디바이스에 프록시 할당

        Args:
            device_id: 디바이스 ID
            proxy_index: 특정 프록시 인덱스 (None이면 자동 할당)

        Returns:
            할당된 ProxyServer 또는 None
        """
        # 이미 할당된 경우 기존 프록시 반환
        if device_id in self.device_assignments:
            return self.device_assignments[device_id]

        # 특정 인덱스 지정된 경우
        if proxy_index is not None:
            if 0 <= proxy_index < len(self.proxy_pool):
                proxy = self.proxy_pool[proxy_index]
                if proxy.assigned_device is None:
                    proxy.assigned_device = device_id
                    self.device_assignments[device_id] = proxy
                    print(f"[OK] {device_id} → Proxy {proxy.ip}:{proxy.port} 할당")
                    return proxy
                else:
                    print(f"[WARNING] Proxy {proxy_index} 이미 {proxy.assigned_device}에 할당됨")
                    return None
            else:
                print(f"[ERROR] Invalid proxy index: {proxy_index}")
                return None

        # 자동 할당: 사용 가능한 프록시 찾기
        proxy = self.get_available_proxy()
        if proxy:
            proxy.assigned_device = device_id
            self.device_assignments[device_id] = proxy
            print(f"[OK] {device_id} → Proxy {proxy.ip}:{proxy.port} 자동 할당")
            return proxy

        print(f"[ERROR] 사용 가능한 프록시 없음 (총 {len(self.proxy_pool)}개)")
        return None

    def release_proxy(self, device_id: str) -> bool:
        """디바이스에서 프록시 할당 해제"""
        if device_id in self.device_assignments:
            proxy = self.device_assignments[device_id]
            proxy.assigned_device = None
            del self.device_assignments[device_id]
            print(f"[OK] {device_id} 프록시 할당 해제: {proxy.ip}:{proxy.port}")
            return True

        print(f"[WARNING] {device_id}에 할당된 프록시 없음")
        return False

    def get_proxy_for_device(self, device_id: str) -> Optional[ProxyServer]:
        """디바이스에 할당된 프록시 조회"""
        return self.device_assignments.get(device_id)

    def get_all_assignments(self) -> Dict[str, Dict]:
        """모든 할당 정보 반환"""
        return {
            device_id: proxy.to_dict()
            for device_id, proxy in self.device_assignments.items()
        }

    def get_pool_status(self) -> Dict:
        """프록시 풀 상태 정보"""
        total = len(self.proxy_pool)
        assigned = len(self.device_assignments)
        available = total - assigned

        return {
            "total": total,
            "assigned": assigned,
            "available": available,
            "utilization": f"{(assigned/total*100):.1f}%" if total > 0 else "0%",
            "proxies": [p.to_dict() for p in self.proxy_pool]
        }

    def auto_assign_all_devices(self, device_ids: List[str]) -> Dict[str, bool]:
        """
        모든 디바이스에 프록시 자동 할당

        Args:
            device_ids: 디바이스 ID 목록

        Returns:
            {device_id: success} 딕셔너리
        """
        results = {}

        for device_id in device_ids:
            proxy = self.assign_proxy(device_id)
            results[device_id] = proxy is not None

        return results

    def rotate_proxy(self, device_id: str) -> Optional[ProxyServer]:
        """
        디바이스의 프록시 교체 (로테이션)

        Returns:
            새로 할당된 ProxyServer 또는 None
        """
        # 기존 프록시 해제
        self.release_proxy(device_id)

        # 새 프록시 할당
        return self.assign_proxy(device_id)


def test_proxy_pool():
    """테스트 함수"""
    print("=" * 70)
    print("Proxy Pool Manager 테스트")
    print("=" * 70)

    # 프록시 풀 초기화
    manager = ProxyPoolManager()

    # 상태 확인
    status = manager.get_pool_status()
    print(f"\n프록시 풀 상태:")
    print(f"  총 개수: {status['total']}")
    print(f"  할당됨: {status['assigned']}")
    print(f"  사용 가능: {status['available']}")

    # 테스트 디바이스에 할당
    test_devices = ["device-1", "device-2", "device-3"]
    print(f"\n{len(test_devices)}개 디바이스에 자동 할당:")
    results = manager.auto_assign_all_devices(test_devices)

    for device_id, success in results.items():
        if success:
            proxy = manager.get_proxy_for_device(device_id)
            print(f"  {device_id}: {proxy.to_url()}")
        else:
            print(f"  {device_id}: 할당 실패")

    # 할당 정보 확인
    print(f"\n전체 할당 정보:")
    assignments = manager.get_all_assignments()
    for device_id, proxy_info in assignments.items():
        print(f"  {device_id} → {proxy_info['ip']}:{proxy_info['port']}")

    # 프록시 로테이션 테스트
    print(f"\ndevice-1 프록시 로테이션:")
    old_proxy = manager.get_proxy_for_device("device-1")
    print(f"  기존: {old_proxy.to_url()}")

    new_proxy = manager.rotate_proxy("device-1")
    if new_proxy:
        print(f"  신규: {new_proxy.to_url()}")
    else:
        print(f"  실패: 사용 가능한 프록시 없음")


if __name__ == "__main__":
    test_proxy_pool()
