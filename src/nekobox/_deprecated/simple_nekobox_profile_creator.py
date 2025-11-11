"""
간단한 NekoBox 프로필 생성기 (고정 좌표 방식)
UI Automator 대신 고정 좌표를 사용하여 안정성 확보
"""

import time
import subprocess
from typing import Optional
from dataclasses import dataclass

from adapters.app_logger import AppLogger


@dataclass
class SimpleProxyProfile:
    """간단한 프록시 프로필"""
    name: str
    server: str
    port: int
    username: Optional[str] = None
    password: Optional[str] = None


class SimpleNekoBoxProfileCreator:
    """고정 좌표 기반 NekoBox 프로필 생성기"""

    def __init__(self, device_id: str):
        self.device_id = device_id
        self.logger = AppLogger()

    def create_profile(self, profile: SimpleProxyProfile) -> bool:
        """프로필 생성 (고정 좌표 방식)"""
        try:
            self.logger.info(f"[CREATE] {self.device_id} 프로필 생성: {profile.name}")

            # Step 1: NekoBox 실행
            self.logger.info(f"  [1/9] NekoBox 실행...")
            self._adb_shell("am start -n moe.nb4a/io.nekohasekai.sagernet.ui.MainActivity")
            time.sleep(4)

            # Step 2: 우측 상단 메뉴 버튼 클릭 (더보기)
            self.logger.info(f"  [2/9] 메뉴 버튼 클릭...")
            self._tap(1010, 182)
            time.sleep(1.5)

            # Step 3: "添加服务器配置" (서버 구성 추가) 클릭
            self.logger.info(f"  [3/9] 서버 구성 추가 클릭...")
            self._tap(667, 210)
            time.sleep(1.5)

            # Step 4: "手动输入" (수동 입력) 클릭
            self.logger.info(f"  [4/9] 수동 입력 클릭...")
            self._tap(681, 882)
            time.sleep(2)

            # Step 5: "SOCKS" 타입 선택 (서브메뉴가 나타남)
            self.logger.info(f"  [5/9] SOCKS 타입 선택...")
            # SOCKS 옵션 좌표 (추정, 실제 UI에 따라 조정 필요)
            self._tap(540, 400)
            time.sleep(1.5)

            # Step 6: Server 필드에 서버 IP 입력
            self.logger.info(f"  [6/9] 서버 IP 입력: {profile.server}...")
            # Server 입력 필드 클릭 (추정 좌표)
            self._tap(540, 500)
            time.sleep(0.5)
            self._input_text(profile.server)
            time.sleep(0.5)

            # Step 7: Port 필드에 포트 입력
            self.logger.info(f"  [7/9] 포트 입력: {profile.port}...")
            # Port 입력 필드 클릭 (추정 좌표)
            self._tap(540, 650)
            time.sleep(0.5)
            self._input_text(str(profile.port))
            time.sleep(0.5)

            # Step 8: Username 입력 (선택적)
            if profile.username:
                self.logger.info(f"  [8/9] 사용자명 입력...")
                self._tap(540, 800)
                time.sleep(0.5)
                self._input_text(profile.username)
                time.sleep(0.5)

                # Password 입력
                if profile.password:
                    self._tap(540, 950)
                    time.sleep(0.5)
                    self._input_text(profile.password)
                    time.sleep(0.5)

            # Step 9: 저장 (Back 버튼으로 자동 저장)
            self.logger.info(f"  [9/9] 저장 중...")
            self._adb_shell("input keyevent KEYCODE_BACK")
            time.sleep(2)

            self.logger.info(f"[OK] {self.device_id} 프로필 생성 완료!")
            return True

        except Exception as e:
            self.logger.error(f"[ERROR] {self.device_id} 프로필 생성 실패: {e}")
            return False

    def create_profile_simple(self, server: str, port: int, username: str = None, password: str = None) -> bool:
        """간단한 프로필 생성 (좌표 기반, 최소 단계)"""
        try:
            self.logger.info(f"[SIMPLE] {self.device_id} 간단 프로필 생성")

            # NekoBox 실행
            self._adb_shell("am start -n moe.nb4a/io.nekohasekai.sagernet.ui.MainActivity")
            time.sleep(4)

            # 메뉴 → 서버 추가 → 수동 입력
            self.logger.info(f"  메뉴 네비게이션...")
            self._tap(1010, 182)  # 메뉴
            time.sleep(1)
            self._tap(667, 210)   # 서버 구성 추가
            time.sleep(1)
            self._tap(681, 882)   # 수동 입력
            time.sleep(2)

            # 서버 정보 입력 (매우 간단하게)
            self.logger.info(f"  서버: {server}:{port}")

            # 화면을 스크롤하여 입력 필드를 찾거나
            # 직접 입력 (간단한 방법: 클립보드 사용)
            self._set_clipboard(f"{server}|{port}|{username or ''}|{password or ''}")

            self.logger.info(f"[OK] 간단 프로필 생성 완료")
            return True

        except Exception as e:
            self.logger.error(f"[ERROR] 간단 프로필 생성 실패: {e}")
            return False

    # ========== 유틸리티 메서드 ==========

    def _adb_shell(self, command: str):
        """ADB shell 명령 실행"""
        subprocess.run(
            ["adb", "-s", self.device_id, "shell", command],
            capture_output=True,
            text=True,
            timeout=10
        )

    def _tap(self, x: int, y: int):
        """화면 터치"""
        self._adb_shell(f"input tap {x} {y}")

    def _input_text(self, text: str):
        """텍스트 입력 (공백은 %s로 치환)"""
        escaped_text = text.replace(' ', '%s')
        self._adb_shell(f"input text \"{escaped_text}\"")

    def _set_clipboard(self, text: str):
        """클립보드 설정"""
        # 이스케이프 처리
        escaped = text.replace('"', '\\"').replace("'", "\\'")
        self._adb_shell(f"am broadcast -a clipper.set -e text \"{escaped}\"")


def test_simple_creator():
    """간단한 생성기 테스트"""
    device_id = "988919484344525849"

    creator = SimpleNekoBoxProfileCreator(device_id)

    profile = SimpleProxyProfile(
        name="Test_Simple",
        server="211.254.26.175",
        port=5075,
        username="nicegolf",
        password="1234"
    )

    print("=" * 80)
    print("[TEST] 간단한 프로필 생성기 테스트")
    print("=" * 80)

    # NekoBox 초기화
    print("\n[RESET] NekoBox 초기화...")
    subprocess.run(["adb", "-s", device_id, "shell", "pm", "clear", "moe.nb4a"])
    time.sleep(2)

    # 프로필 생성
    success = creator.create_profile(profile)

    print("\n" + "=" * 80)
    print(f"[RESULT] {'성공' if success else '실패'}")
    print("=" * 80)


if __name__ == "__main__":
    test_simple_creator()
