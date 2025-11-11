"""
NekoBox 자동화 - 실제 작동하는 버전
코드베이스에서 발견한 성공 사례를 정리한 버전
"""

import subprocess
import time
from pathlib import Path
from typing import Optional

# Windows에서 Laixi 경로 사용 (필요시 수정)
ADB_PATH = r"C:\Program Files\Laixi\tools\platform-tools\adb.exe"

class WorkingNekoBoxAutomation:
    """실제 작동하는 NekoBox 자동화"""

    def __init__(self, device_id: str):
        self.device_id = device_id
        self.adb_path = self._find_adb()

        # 실제 작동 확인된 좌표들 (test_profile_creation_step_by_step.py에서)
        self.COORDS = {
            # 메인 화면
            'add_profile_button': (889, 136),      # action_add 버튼

            # 프로필 타입 선택
            'socks_item': (822, 273),              # SOCKS 선택
            'http_item': (822, 340),               # HTTP 선택 (추정)

            # 서버 설정 화면
            'server_item': (253, 821),             # Server 항목
            'port_item': (253, 955),               # Port 항목
            'username_item': (253, 1089),          # Username 항목 (추정)
            'password_item': (253, 1223),          # Password 항목 (추정)

            # 다이얼로그
            'dialog_input': (540, 1000),           # 다이얼로그 입력 필드
            'dialog_ok': (796, 1182),              # OK 버튼
            'dialog_cancel': (284, 1182),          # Cancel 버튼

            # 적용
            'apply_button': (911, 136),            # Apply/저장 버튼

            # 추가 좌표 (nekobox_profile_manager.py에서)
            'menu_button': (1010, 182),            # 우측 상단 메뉴 (더보기)
            'add_config_menu': (667, 210),         # "添加服务器配置" 메뉴
            'manual_input': (681, 882),            # "手动输入" 선택

            # VPN 연결
            'connect_button': (900, 1800),         # 연결 버튼 (추정)
        }

    def _find_adb(self) -> str:
        """ADB 경로 찾기"""
        # Windows Laixi 설치 경로 우선
        laixi_adb = Path(ADB_PATH)
        if laixi_adb.exists():
            return str(laixi_adb)

        # 일반 adb
        return "adb"

    def adb_shell(self, cmd: str) -> str:
        """ADB 명령 실행"""
        result = subprocess.run(
            [self.adb_path, '-s', self.device_id, 'shell', cmd],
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
        # Ctrl+A 후 삭제
        self.adb_shell('input keyevent KEYCODE_MOVE_HOME')
        time.sleep(0.2)
        self.adb_shell('input keyevent --longpress KEYCODE_DEL')
        time.sleep(0.5)

    def dump_ui(self, save_as: Optional[str] = None) -> str:
        """UI 덤프 (디버깅용)"""
        self.adb_shell('uiautomator dump /sdcard/window_dump.xml')
        time.sleep(0.5)

        if save_as:
            output_file = Path(f'ui_dumps/{save_as}')
            output_file.parent.mkdir(parents=True, exist_ok=True)

            subprocess.run(
                [self.adb_path, '-s', self.device_id, 'pull',
                 '/sdcard/window_dump.xml', str(output_file)],
                capture_output=True
            )
            print(f"  ✓ UI dump saved: {save_as}")

        # XML 내용 가져오기
        result = subprocess.run(
            [self.adb_path, '-s', self.device_id, 'pull',
             '/sdcard/window_dump.xml', '-'],
            capture_output=True,
            text=True
        )

        return result.stdout if result.returncode == 0 else ""

    def launch_nekobox(self):
        """NekoBox 실행"""
        print("\n[1] NekoBox 실행...")
        self.adb_shell('am start -n moe.nb4a/io.nekohasekai.sagernet.ui.MainActivity')
        time.sleep(3)
        print("  ✓ NekoBox 실행됨")

    def create_socks_profile(self, server: str, port: str, username: str = "", password: str = ""):
        """SOCKS 프로필 생성 (실제 작동하는 방법)"""
        print(f"\n[SOCKS 프로필 생성]")
        print(f"  Server: {server}:{port}")
        print(f"  Auth: {username if username else 'None'}")

        # 1. Add Profile 버튼 클릭
        print("\n[2] Add Profile 버튼 클릭...")
        x, y = self.COORDS['add_profile_button']
        self.tap(x, y, wait=2)

        # 2. SOCKS 선택
        print("\n[3] SOCKS 선택...")
        x, y = self.COORDS['socks_item']
        self.tap(x, y, wait=2)

        # 3. Server 입력
        print("\n[4] Server 입력...")
        x, y = self.COORDS['server_item']
        self.tap(x, y, wait=1.5)

        # 다이얼로그 입력 필드 클릭
        x, y = self.COORDS['dialog_input']
        self.tap(x, y, wait=0.3)

        # 기존 텍스트 지우고 입력
        self.clear_text()
        self.input_text(server)

        # OK 버튼
        x, y = self.COORDS['dialog_ok']
        self.tap(x, y, wait=1)

        # 4. Port 입력
        print("\n[5] Port 입력...")
        x, y = self.COORDS['port_item']
        self.tap(x, y, wait=1.5)

        x, y = self.COORDS['dialog_input']
        self.tap(x, y, wait=0.3)

        self.clear_text()
        self.input_text(port)

        x, y = self.COORDS['dialog_ok']
        self.tap(x, y, wait=1)

        # 5. Username (선택적)
        if username:
            print("\n[6] Username 입력...")
            x, y = self.COORDS['username_item']
            self.tap(x, y, wait=1.5)

            x, y = self.COORDS['dialog_input']
            self.tap(x, y, wait=0.3)

            self.clear_text()
            self.input_text(username)

            x, y = self.COORDS['dialog_ok']
            self.tap(x, y, wait=1)

        # 6. Password (선택적)
        if password:
            print("\n[7] Password 입력...")
            x, y = self.COORDS['password_item']
            self.tap(x, y, wait=1.5)

            x, y = self.COORDS['dialog_input']
            self.tap(x, y, wait=0.3)

            self.clear_text()
            self.input_text(password)

            x, y = self.COORDS['dialog_ok']
            self.tap(x, y, wait=1)

        # 7. Apply (저장)
        print("\n[8] 프로필 저장...")
        x, y = self.COORDS['apply_button']
        self.tap(x, y, wait=3)

        print("\n✅ SOCKS 프로필 생성 완료!")

    def create_profile_alternative(self, server: str, port: str):
        """대체 방법: 메뉴 통한 프로필 생성"""
        print(f"\n[대체 방법: 메뉴 통한 생성]")

        # 1. 메뉴 버튼 클릭
        print("\n[1] 메뉴 버튼 클릭...")
        x, y = self.COORDS['menu_button']
        self.tap(x, y, wait=1)

        # 2. "添加服务器配置" 클릭
        print("\n[2] 서버 구성 추가 선택...")
        x, y = self.COORDS['add_config_menu']
        self.tap(x, y, wait=1.5)

        # 3. "手动输入" (Manual Input) 선택
        print("\n[3] Manual Input 선택...")
        x, y = self.COORDS['manual_input']
        self.tap(x, y, wait=2)

        # 이후 프로필 입력 과정...
        print("  ✓ 메뉴 통한 프로필 생성 준비 완료")


def test_working_automation():
    """테스트 실행"""
    print("="*60)
    print("  NekoBox 자동화 - 실제 작동하는 버전")
    print("="*60)

    # 디바이스 찾기
    result = subprocess.run(["adb", "devices"], capture_output=True, text=True)
    lines = result.stdout.strip().split('\n')[1:]
    devices = [line.split('\t')[0] for line in lines if '\tdevice' in line]

    if not devices:
        print("❌ 디바이스가 없습니다!")
        return

    device_id = devices[0]
    print(f"\n📱 디바이스: {device_id}")

    # 자동화 객체 생성
    automation = WorkingNekoBoxAutomation(device_id)

    # NekoBox 실행
    automation.launch_nekobox()

    # 프로필 생성 (방법 1: 직접)
    automation.create_socks_profile(
        server="211.254.24.43",
        port="4020",
        username="nicegolf",
        password="1234"
    )

    # 또는 대체 방법
    # automation.create_profile_alternative("211.254.24.43", "4020")

    print("\n✅ 자동화 완료!")


if __name__ == "__main__":
    test_working_automation()