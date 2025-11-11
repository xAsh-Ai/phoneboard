"""
실제 NekoBox 화면에서 프로필 추가 테스트
스크린샷을 보니 우측 상단에 점 3개 메뉴가 있음
"""

import subprocess
import time

DEVICE_ID = "988919484344525849"

def tap(x, y, wait=1.0):
    """화면 탭"""
    cmd = ["adb", "-s", DEVICE_ID, "shell", f"input tap {x} {y}"]
    subprocess.run(cmd, capture_output=True)
    print(f"[OK] Tap ({x}, {y})")
    time.sleep(wait)

def screenshot(filename):
    """스크린샷"""
    subprocess.run(["adb", "-s", DEVICE_ID, "shell", "screencap -p /sdcard/screen.png"], capture_output=True)
    subprocess.run(["adb", "-s", DEVICE_ID, "pull", "/sdcard/screen.png", f"screenshots/{filename}"], capture_output=True)
    print(f"[OK] Screenshot: {filename}")

print("="*60)
print("  NekoBox 프로필 추가 테스트")
print("="*60)

# 1. 현재 상태 스크린샷
print("\n[1] 현재 화면 캡처...")
screenshot("01_main.png")

# 2. 가장 오른쪽 버튼 클릭 (점 3개 메뉴)
print("\n[2] 가장 오른쪽 메뉴 버튼 클릭...")
# 화면 너비 1080 기준, 가장 오른쪽
tap(1030, 117, wait=2)  # 가장 오른쪽 점 3개 메뉴
screenshot("02_after_menu.png")

print("\n메뉴가 열렸는지 확인하세요.")
print("screenshots/02_after_menu.png 파일을 확인하세요.")

print("\n완료! screenshots 폴더를 확인하세요.")