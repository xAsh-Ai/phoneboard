"""
NekoBox 완전한 프로필 생성 플로우
실제 UI에서 확인한 정확한 좌표 사용
"""

import subprocess
import time
from pathlib import Path
import sys
import io

# UTF-8 인코딩 설정
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

DEVICE_ID = "988919484344525849"

def tap(x, y, wait=3.0):
    """화면 탭"""
    cmd = ["adb", "-s", DEVICE_ID, "shell", f"input tap {x} {y}"]
    subprocess.run(cmd, capture_output=True)
    print(f"[TAP] ({x}, {y})")
    time.sleep(wait)

def input_text(text):
    """텍스트 입력"""
    # 특수문자 이스케이프 (공백만 처리, 점은 그대로)
    escaped = text.replace(' ', '%s')
    cmd = ["adb", "-s", DEVICE_ID, "shell", f"input text '{escaped}'"]
    subprocess.run(cmd, capture_output=True)
    print(f"[INPUT] {text}")
    time.sleep(1.5)

def clear_field():
    """입력 필드 초기화 - Select All + 텍스트로 교체"""
    # Ctrl+A equivalent: long press on text field selects all
    # 먼저 전체 선택 시도
    subprocess.run(["adb", "-s", DEVICE_ID, "shell", "input keyevent 29"], capture_output=True)  # A key
    time.sleep(0.05)

    # 실제로는 빈 공백을 입력해서 기존 텍스트를 덮어쓰기
    # 하지만 이것도 추가가 될 수 있으므로,
    # 가장 확실한 방법: 여러 번 BACKSPACE를 매우 빠르게
    for _ in range(100):  # 100번 백스페이스
        subprocess.run(["adb", "-s", DEVICE_ID, "shell", "input keyevent KEYCODE_DEL"], capture_output=True)

    time.sleep(0.3)

def screenshot(filename):
    """스크린샷"""
    Path("screenshots").mkdir(exist_ok=True)
    subprocess.run(["adb", "-s", DEVICE_ID, "shell", "screencap -p /sdcard/screen.png"], capture_output=True)
    subprocess.run(["adb", "-s", DEVICE_ID, "pull", "/sdcard/screen.png", f"screenshots/{filename}"], capture_output=True)
    print(f"[SCREENSHOT] {filename}")

def create_socks_profile(server, port, username="", password=""):
    """SOCKS 프로필 생성 - 완전한 플로우"""

    print("="*60)
    print("  NekoBox SOCKS 프로필 생성")
    print("="*60)
    print(f"\nServer: {server}:{port}")
    print(f"Auth: {username if username else 'None'}")
    print()

    # 1. NekoBox 실행
    print("[1] NekoBox 실행...")
    subprocess.run(
        ["adb", "-s", DEVICE_ID, "shell", "am start -n moe.nb4a/io.nekohasekai.sagernet.ui.MainActivity"],
        capture_output=True
    )
    time.sleep(3)
    screenshot("01_main.png")

    # 2. 가장 오른쪽 메뉴 버튼 클릭
    print("\n[2] 메뉴 버튼 클릭 (가장 오른쪽)...")
    tap(1030, 117, wait=3)  # 가장 오른쪽 점 3개 메뉴
    screenshot("02_menu_opened.png")

    # 3. "添加服务器配置" 클릭
    print("\n[3] '添加服务器配置' (서버 구성 추가) 클릭...")
    tap(667, 211, wait=4)  # 메뉴 항목 중심 좌표 - 더 긴 대기
    screenshot("03_after_add_config.png")

    # 4. "手动输入" (Manual Input) 선택
    print("\n[4] Manual Input 선택...")
    tap(681, 882, wait=4)  # 정확한 Manual Input 중심 좌표 (450,841 ~ 912,924)
    screenshot("04_manual_input.png")
    print("  [대기] Manual Input 화면 로딩 중...")
    time.sleep(2)  # 추가 대기

    # 5. 프로토콜 목록 확인
    print("\n[5] 프로토콜 선택 화면...")
    screenshot("05_protocol_list.png")
    time.sleep(2)  # 화면 안정화

    # 6. SOCKS 선택 (설정 화면 진입)
    print("\n[6] SOCKS 선택하여 설정 화면 진입...")
    tap(737, 364, wait=4)  # SOCKS 항목 클릭
    print("  [대기] SOCKS 설정 화면 로딩 중...")
    time.sleep(2)  # 설정 화면 로딩 대기
    screenshot("06_socks_config_screen.png")

    # 7. Server 항목 클릭
    print("\n[7] Server 항목 클릭...")
    tap(253, 821, wait=3)  # Server 항목 클릭
    print("  [대기] 입력 다이얼로그 로딩 중...")
    time.sleep(1)  # 다이얼로그 로딩 대기
    screenshot("07_server_dialog.png")

    # 8. Server 입력
    print("\n[8] Server 주소 입력...")
    tap(540, 1000, wait=0.3)  # Dialog center 클릭
    input_text(server)  # clear_field 없이 바로 입력!
    tap(856, 1075, wait=3)  # 确定 버튼
    screenshot("08_server_entered.png")

    # 9. Port 입력
    print("\n[9] Port 번호 입력...")
    tap(253, 955, wait=4)  # Port 항목
    print("  [대기] 다이얼로그 로딩 중...")
    time.sleep(1)  # 다이얼로그 로딩 대기
    tap(540, 1000, wait=0.3)  # Dialog center 클릭
    input_text(port)  # clear_field 없이 바로 입력!
    tap(796, 1182, wait=3)  # OK 버튼
    screenshot("09_port_entered.png")

    # 10. Username (선택)
    if username:
        print("\n[10] Username 입력...")
        tap(253, 1089, wait=4)  # Username 항목
        print("  [대기] 다이얼로그 로딩 중...")
        time.sleep(1)
        tap(540, 1000, wait=0.3)  # Dialog center 클릭
        input_text(username)  # clear_field 없이 바로 입력!
        tap(796, 1182, wait=3)
        screenshot("10_username_entered.png")

    # 11. Password (선택)
    if password:
        print("\n[11] Password 입력...")
        tap(253, 1223, wait=4)  # Password 항목
        print("  [대기] 다이얼로그 로딩 중...")
        time.sleep(1)
        tap(540, 1000, wait=0.3)  # Dialog center 클릭
        input_text(password)  # clear_field 없이 바로 입력!
        tap(796, 1182, wait=3)
        screenshot("11_password_entered.png")

    # 12. Apply/저장
    print("\n[12] 프로필 저장...")
    tap(911, 136, wait=5)  # Apply 버튼 (우측 상단) - 저장은 더 오래 대기
    screenshot("12_profile_saved.png")

    print("\n[완료] 프로필 생성 성공!")
    print(f"screenshots 폴더에서 단계별 스크린샷을 확인하세요.")

    return True


def main():
    """메인 실행"""
    # 테스트 프로필 정보
    profiles = [
        {
            'server': '211.254.24.43',
            'port': '4020',
            'username': 'nicegolf',
            'password': '1234'
        }
    ]

    for profile in profiles:
        success = create_socks_profile(
            server=profile['server'],
            port=profile['port'],
            username=profile['username'],
            password=profile['password']
        )

        if success:
            print(f"\n[SUCCESS] 프로필 생성 완료!")
        else:
            print(f"\n[ERROR] 프로필 생성 실패")

        break  # 첫 번째만 테스트

if __name__ == "__main__":
    main()