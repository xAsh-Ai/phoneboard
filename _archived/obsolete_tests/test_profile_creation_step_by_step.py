"""
프로필 생성 단계별 테스트
각 단계마다 UI 덤프하여 상태 확인
"""
import subprocess
import time
from pathlib import Path

DEVICE_ID = "988954364953444545"
ADB = r"C:\Program Files\Laixi\tools\platform-tools\adb.exe"

def adb_shell(cmd):
    """ADB 명령 실행"""
    result = subprocess.run(
        [ADB, '-s', DEVICE_ID, 'shell', cmd],
        capture_output=True,
        text=True
    )
    return result.stdout

def dump_ui(filename):
    """UI 덤프"""
    adb_shell('uiautomator dump /sdcard/window_dump.xml')
    time.sleep(0.5)

    output_file = Path(f'ui_dumps/step_by_step/{filename}')
    output_file.parent.mkdir(parents=True, exist_ok=True)

    subprocess.run(
        [ADB, '-s', DEVICE_ID, 'pull', '/sdcard/window_dump.xml', str(output_file)],
        capture_output=True
    )
    print(f"  OK UI dump: {filename}")

def tap(x, y):
    """화면 탭"""
    adb_shell(f'input tap {x} {y}')
    time.sleep(1)

def input_text(text):
    """텍스트 입력"""
    # 특수문자 escape
    escaped = text.replace(' ', '%s')
    adb_shell(f'input text "{escaped}"')
    time.sleep(0.5)

print("=" * 80)
print("프로필 생성 단계별 테스트")
print("=" * 80)

# Step 1: NekoBox 메인 화면
print("\nStep 1: NekoBox 실행")
adb_shell('am start -n moe.nb4a/io.nekohasekai.sagernet.ui.MainActivity')
time.sleep(3)
dump_ui('01_main_screen.xml')

# Step 2: Add Profile 버튼 클릭
print("\nStep 2: Add Profile 버튼 클릭")
tap(889, 136)  # action_add button
time.sleep(2)
dump_ui('02_after_add_profile.xml')

# Step 3: SOCKS 선택
print("\nStep 3: SOCKS 선택")
tap(822, 273)  # SOCKS item
time.sleep(2)
dump_ui('03_after_socks_select.xml')

# Step 4: Server 입력
print("\nStep 4: Server 입력")
tap(253, 821)  # Server item
time.sleep(1.5)
dump_ui('04_server_dialog.xml')

# EditText에 입력
tap(540, 1000)  # Dialog center
time.sleep(0.3)
input_text('211.254.24.43')
time.sleep(0.5)
dump_ui('04_server_input.xml')

# OK 버튼
tap(796, 1182)  # OK button
time.sleep(1)
dump_ui('04_after_server.xml')

# Step 5: Port 입력
print("\nStep 5: Port 입력")
tap(253, 955)  # Port item
time.sleep(1.5)

tap(540, 1000)
time.sleep(0.3)
input_text('4043')
time.sleep(0.5)

tap(796, 1182)  # OK button
time.sleep(1)
dump_ui('05_after_port.xml')

# Step 6: Apply 버튼 클릭
print("\nStep 6: Apply 버튼 클릭")
dump_ui('06_before_apply.xml')
tap(911, 136)  # Apply button
time.sleep(3)
dump_ui('06_after_apply.xml')

print("\n" + "=" * 80)
print("테스트 완료! ui_dumps/step_by_step/ 폴더 확인")
print("=" * 80)
