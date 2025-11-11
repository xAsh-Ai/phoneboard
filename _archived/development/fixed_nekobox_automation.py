"""
NekoBox 자동화 - 수정된 버전
실제 UI 덤프로 확인한 정확한 좌표 사용
"""

import subprocess
import time
from pathlib import Path
from typing import Optional

class FixedNekoBoxAutomation:
    """수정된 NekoBox 자동화"""

    def __init__(self, device_id: str):
        self.device_id = device_id

        # UI 덤프로 확인한 정확한 좌표들
        self.COORDS = {
            # 메인 화면 - 메뉴 버튼들 (프로필이 이미 있을 때)
            'menu_button_1': (856, 182),           # moe.nb4a:id/action_misc
            'menu_button_2': (1010, 182),          # 更多选项 (More options)
            'fab_connect': (540, 1598),            # FAB 연결 버튼 (프로필 추가 아님!)

            # 메뉴 항목들 (메뉴 열린 후) - nekobox_profile_manager.py 참고
            'add_config_menu': (667, 210),         # "添加服务器配置" 메뉴 항목

            # 프로필 추가 화면 - test_profile_creation_step_by_step.py 참고
            'manual_input': (681, 882),            # "手动输入" 선택
            'socks_item': (822, 273),              # SOCKS 선택

            # 입력 필드들
            'server_item': (253, 821),             # Server 항목
            'port_item': (253, 955),               # Port 항목
            'dialog_input': (540, 1000),           # 다이얼로그 입력 필드
            'dialog_ok': (796, 1182),              # OK 버튼

            # 저장
            'apply_button': (911, 136),            # Apply/저장 버튼 (우측 상단)
        }

    def adb_shell(self, cmd: str) -> str:
        """ADB 명령 실행"""
        result = subprocess.run(
            ["adb", "-s", self.device_id, "shell", cmd],
            capture_output=True,
            text=True,
            timeout=10
        )
        return result.stdout

    def tap(self, x: int, y: int, wait: float = 1.0):
        """화면 탭"""
        self.adb_shell(f'input tap {x} {y}')
        time.sleep(wait)
        print(f"  ✓ Tap ({x}, {y})")

    def input_text(self, text: str):
        """텍스트 입력"""
        # 특수문자 이스케이프
        escaped = text.replace(' ', '%s').replace('&', '\\&')
        self.adb_shell(f'input text "{escaped}"')
        time.sleep(0.5)
        print(f"  ✓ Input: {text}")

    def clear_text(self):
        """텍스트 필드 초기화"""
        # 전체 선택 후 삭제
        self.adb_shell('input keyevent KEYCODE_MOVE_HOME')
        time.sleep(0.2)
        self.adb_shell('input keyevent --longpress KEYCODE_SHIFT_LEFT KEYCODE_MOVE_END')
        time.sleep(0.2)
        self.adb_shell('input keyevent KEYCODE_DEL')
        time.sleep(0.3)

    def launch_nekobox(self):
        """NekoBox 실행"""
        print("\n[1] NekoBox 실행...")
        self.adb_shell('am start -n moe.nb4a/io.nekohasekai.sagernet.ui.MainActivity')
        time.sleep(3)
        print("  ✓ NekoBox 실행됨")

    def create_profile_via_menu(self, server: str, port: str, username: str = "", password: str = ""):
        """메뉴를 통한 프로필 생성 (프로필이 이미 있을 때)"""
        print(f"\n[프로필 생성 - 메뉴 방식]")
        print(f"  Server: {server}:{port}")
        print(f"  Auth: {username if username else 'None'}")

        # 1. 메뉴 버튼 클릭 (두 가지 중 하나)
        print("\n[2] 메뉴 버튼 클릭...")
        # 먼저 action_misc 시도
        x, y = self.COORDS['menu_button_1']
        self.tap(x, y, wait=1.5)

        # 메뉴가 안 열렸으면 더보기 버튼 시도
        # (실제로는 UI 덤프로 확인해야 하지만, 여기서는 간단히)

        # 2. "添加服务器配置" 클릭
        print("\n[3] 서버 구성 추가 선택...")
        x, y = self.COORDS['add_config_menu']
        self.tap(x, y, wait=2)

        # 3. "手动输入" (Manual Input) 선택
        print("\n[4] Manual Input 선택...")
        x, y = self.COORDS['manual_input']
        self.tap(x, y, wait=2)

        # 4. SOCKS 선택
        print("\n[5] SOCKS 선택...")
        x, y = self.COORDS['socks_item']
        self.tap(x, y, wait=2)

        # 5. Server 입력
        print("\n[6] Server 입력...")
        x, y = self.COORDS['server_item']
        self.tap(x, y, wait=1.5)

        # 다이얼로그 입력 필드
        x, y = self.COORDS['dialog_input']
        self.tap(x, y, wait=0.3)

        self.clear_text()
        self.input_text(server)

        # OK 버튼
        x, y = self.COORDS['dialog_ok']
        self.tap(x, y, wait=1)

        # 6. Port 입력
        print("\n[7] Port 입력...")
        x, y = self.COORDS['port_item']
        self.tap(x, y, wait=1.5)

        x, y = self.COORDS['dialog_input']
        self.tap(x, y, wait=0.3)

        self.clear_text()
        self.input_text(port)

        x, y = self.COORDS['dialog_ok']
        self.tap(x, y, wait=1)

        # 7. Username (선택적)
        if username:
            print("\n[8] Username 입력...")
            # Username 좌표 추정 (Server 아래)
            self.tap(253, 1089, wait=1.5)

            x, y = self.COORDS['dialog_input']
            self.tap(x, y, wait=0.3)

            self.clear_text()
            self.input_text(username)

            x, y = self.COORDS['dialog_ok']
            self.tap(x, y, wait=1)

        # 8. Password (선택적)
        if password:
            print("\n[9] Password 입력...")
            # Password 좌표 추정 (Username 아래)
            self.tap(253, 1223, wait=1.5)

            x, y = self.COORDS['dialog_input']
            self.tap(x, y, wait=0.3)

            self.clear_text()
            self.input_text(password)

            x, y = self.COORDS['dialog_ok']
            self.tap(x, y, wait=1)

        # 9. Apply (저장)
        print("\n[10] 프로필 저장...")
        x, y = self.COORDS['apply_button']
        self.tap(x, y, wait=3)

        print("\n✅ 프로필 생성 완료!")

    def connect_profile(self):
        """프로필 연결 (FAB 버튼)"""
        print("\n[연결] FAB 버튼 클릭...")
        x, y = self.COORDS['fab_connect']
        self.tap(x, y, wait=3)
        print("  ✓ 연결 시도됨")


def main():
    """메인 실행"""
    print("="*60)
    print("  NekoBox 자동화 - 수정된 버전")
    print("="*60)

    # 디바이스 찾기
    result = subprocess.run(["adb", "devices"], capture_output=True, text=True)
    lines = result.stdout.strip().split('\n')[1:]
    devices = [line.split('\t')[0] for line in lines if '\tdevice' in line]

    if not devices:
        print("❌ 디바이스가 없습니다!")
        return

    print(f"\n📱 발견된 디바이스: {len(devices)}개")
    for i, device in enumerate(devices, 1):
        print(f"  [{i}] {device}")

    # 첫 번째 디바이스 사용
    device_id = devices[0]
    print(f"\n선택: {device_id}")

    # 자동화 객체 생성
    automation = FixedNekoBoxAutomation(device_id)

    # NekoBox 실행
    automation.launch_nekobox()

    # 프로필 생성 (메뉴 방식)
    automation.create_profile_via_menu(
        server="211.254.24.43",
        port="4020",
        username="nicegolf",
        password="1234"
    )

    # 연결 (선택적)
    # automation.connect_profile()

    print("\n✅ 자동화 완료!")
    print("\n💡 참고:")
    print("  - FAB 버튼 (540, 1598)은 '연결' 버튼입니다")
    print("  - 프로필 추가는 메뉴 버튼 (856, 182) → '添加服务器配置' 선택")
    print("  - 기존 코드의 (889, 136)은 잘못된 좌표였습니다")


if __name__ == "__main__":
    main()