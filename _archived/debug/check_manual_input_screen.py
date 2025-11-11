import subprocess
import time
import sys
import io

# UTF-8 인코딩 설정
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

DEVICE_ID = '988919484344525849'

print("Manual Input 후 화면 덤프...")

# 1. 메뉴 열기
print("[1] 메뉴 버튼 클릭...")
subprocess.run(["adb", "-s", DEVICE_ID, "shell", "input", "tap", "1030", "117"])
time.sleep(3)

# 2. 添加服务器配置 클릭
print("[2] 添加服务器配置 클릭...")
subprocess.run(["adb", "-s", DEVICE_ID, "shell", "input", "tap", "667", "211"])
time.sleep(4)

# 3. Manual Input 클릭
print("[3] Manual Input 클릭...")
subprocess.run(["adb", "-s", DEVICE_ID, "shell", "input", "tap", "737", "883"])
time.sleep(4)

# 4. UI 덤프
print("[4] UI 덤프 중...")
subprocess.run(["adb", "-s", DEVICE_ID, "shell", "uiautomator", "dump", "/sdcard/after_manual_input.xml"])
time.sleep(1)
subprocess.run(["adb", "-s", DEVICE_ID, "pull", "/sdcard/after_manual_input.xml", "after_manual_input.xml"])

# 5. 스크린샷
print("[5] 스크린샷 촬영...")
subprocess.run(["adb", "-s", DEVICE_ID, "shell", "screencap", "-p", "/sdcard/manual_input_screen.png"])
subprocess.run(["adb", "-s", DEVICE_ID, "pull", "/sdcard/manual_input_screen.png", "screenshots/manual_input_screen.png"])

print("\n✅ 완료!")
print("- UI dump: after_manual_input.xml")
print("- Screenshot: screenshots/manual_input_screen.png")
