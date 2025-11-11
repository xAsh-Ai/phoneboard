"""
Proxy Status Badge Component - PhoneBoard Project

Reusable component for displaying validation status in GUI.
Provides icons, colors, and tooltips for proxy validation states.

Author: PhoneBoard Team
Date: 2025-10-31
"""

from typing import Optional


class ProxyStatusBadge:
    """
    프록시 검증 상태 시각화 컴포넌트
    
    검증 상태에 따라 아이콘, 색상, 툴팁을 제공합니다.
    """
    
    # 색상 상수 (GUI_BADGE_CONFIG)
    SUCCESS_COLOR = "#00AA00"  # 녹색
    WARNING_COLOR = "#FF8800"  # 오렌지
    ERROR_COLOR = "#CC0000"    # 빨강
    UNKNOWN_COLOR = "#888888"  # 회색
    
    @staticmethod
    def get_status_icon(validation_status: str, health_check_passed: Optional[bool] = None) -> str:
        """
        검증 상태에 따른 아이콘 반환
        
        Args:
            validation_status: "valid", "invalid", "unknown"
            health_check_passed: True/False/None
            
        Returns:
            상태 아이콘 문자열
        """
        if validation_status == "valid" and health_check_passed:
            return "✓"
        elif validation_status == "invalid":
            return "✗"
        else:
            return "⚠"
    
    @staticmethod
    def get_status_color(validation_status: str, health_check_passed: Optional[bool] = None) -> str:
        """
        검증 상태에 따른 색상 코드 반환
        
        Args:
            validation_status: "valid", "invalid", "unknown"
            health_check_passed: True/False/None
            
        Returns:
            HEX 색상 코드
        """
        if validation_status == "valid" and health_check_passed:
            return ProxyStatusBadge.SUCCESS_COLOR
        elif validation_status == "invalid":
            return ProxyStatusBadge.ERROR_COLOR
        elif validation_status == "unknown":
            return ProxyStatusBadge.UNKNOWN_COLOR
        else:
            return ProxyStatusBadge.WARNING_COLOR
    
    @staticmethod
    def format_badge_text(
        ip: str,
        port: int,
        protocol: str,
        validation_status: str,
        health_check_passed: Optional[bool] = None,
        has_auth: bool = False
    ) -> str:
        """
        완전한 뱃지 표시 텍스트 포맷
        
        Args:
            ip: 프록시 IP 주소
            port: 프록시 포트
            protocol: 프로토콜 (socks5, http, etc.)
            validation_status: 검증 상태
            health_check_passed: 헬스 체크 통과 여부
            has_auth: 인증 정보 유무
            
        Returns:
            포맷된 표시 문자열
            예: "211.254.24.43:4020 (SOCKS5) 🔐 ✓"
        """
        icon = ProxyStatusBadge.get_status_icon(validation_status, health_check_passed)
        auth_badge = ' 🔐' if has_auth else ''
        
        return f"{ip}:{port} ({protocol.upper()}){auth_badge} {icon}"
    
    @staticmethod
    def get_tooltip_text(validation_error: Optional[str] = None) -> str:
        """
        툴팁 텍스트 생성
        
        Args:
            validation_error: 검증 에러 메시지 (있는 경우)
            
        Returns:
            툴팁 문자열
        """
        if validation_error:
            # 최대 200자로 제한
            error_text = validation_error[:200]
            if len(validation_error) > 200:
                error_text += "..."
            return f"검증 에러: {error_text}"
        
        return "검증 에러 없음"
    
    @staticmethod
    def get_status_display_name(validation_status: str) -> str:
        """
        검증 상태의 한글 표시명 반환
        
        Args:
            validation_status: "valid", "invalid", "unknown"
            
        Returns:
            한글 상태명
        """
        status_names = {
            "valid": "검증 통과",
            "invalid": "검증 실패",
            "unknown": "검증 미완료"
        }
        return status_names.get(validation_status, "알 수 없음")


# 편의 함수
def format_proxy_display(
    ip: str,
    port: int,
    protocol: str = "socks5",
    username: Optional[str] = None,
    validation_status: str = "unknown",
    health_check_passed: Optional[bool] = None
) -> str:
    """
    프록시 정보를 GUI 표시용 문자열로 포맷
    
    편의 함수: ProxyStatusBadge.format_badge_text의 래퍼
    
    Args:
        ip: 프록시 IP
        port: 프록시 포트
        protocol: 프로토콜
        username: 사용자명 (인증 여부 판단용)
        validation_status: 검증 상태
        health_check_passed: 헬스 체크 통과 여부
        
    Returns:
        포맷된 문자열
    """
    return ProxyStatusBadge.format_badge_text(
        ip=ip,
        port=port,
        protocol=protocol,
        validation_status=validation_status,
        health_check_passed=health_check_passed,
        has_auth=bool(username)
    )


if __name__ == "__main__":
    # 테스트 및 예제
    print("ProxyStatusBadge - 예제")
    print("=" * 60)
    
    # 예제 1: 검증 통과한 프록시
    print("\n[예제 1] 검증 통과:")
    text = ProxyStatusBadge.format_badge_text(
        ip="211.254.24.43",
        port=4020,
        protocol="socks5",
        validation_status="valid",
        health_check_passed=True,
        has_auth=True
    )
    color = ProxyStatusBadge.get_status_color("valid", True)
    print(f"  표시: {text}")
    print(f"  색상: {color}")
    
    # 예제 2: 검증 실패한 프록시
    print("\n[예제 2] 검증 실패:")
    text = ProxyStatusBadge.format_badge_text(
        ip="192.168.1.1",
        port=1080,
        protocol="socks5",
        validation_status="invalid",
        health_check_passed=False,
        has_auth=False
    )
    color = ProxyStatusBadge.get_status_color("invalid", False)
    tooltip = ProxyStatusBadge.get_tooltip_text("Connection timeout after 3s")
    print(f"  표시: {text}")
    print(f"  색상: {color}")
    print(f"  툴팁: {tooltip}")
    
    # 예제 3: 검증 미완료 프록시
    print("\n[예제 3] 검증 미완료:")
    text = ProxyStatusBadge.format_badge_text(
        ip="10.0.0.1",
        port=3128,
        protocol="http",
        validation_status="unknown",
        health_check_passed=None,
        has_auth=False
    )
    color = ProxyStatusBadge.get_status_color("unknown", None)
    print(f"  표시: {text}")
    print(f"  색상: {color}")
    
    # 예제 4: 편의 함수 사용
    print("\n[예제 4] 편의 함수:")
    text = format_proxy_display(
        ip="211.254.24.120",
        port=4043,
        username="nicegolf",
        validation_status="valid",
        health_check_passed=True
    )
    print(f"  표시: {text}")
    
    print("\n" + "=" * 60)
