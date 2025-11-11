"""
최종 테스트: SOCKS 설정 화면부터 시작
(이미 SOCKS 화면까지 진입한 상태라고 가정)
"""

import subprocess
import time
import sys
import io
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

DEVICE_ID = "988919484344525849"

def tap(x, y, wait=3.0):
    cmd = ["adb", "-s", DEVICE_ID, "shell", f"input tap {x} {y}"]
    subprocess.run(cmd, capture_output=True)
    print(f"[TAP] ({x}, {y})")
    time.sleep(wait)

def input_text(text):
    escaped = text.replace(' ', '%s').replace('&', '\\&').replace('.', '\\.')
    cmd = ["adb", "-s", DEVICE_ID, "shell", f"input text '{escaped}'"]
    subprocess.run(cmd, capture_output=True)
    print(f"[INPUT] {text}")
    time.sleep(1.5)

def clear_field():
    """입력 필드 초기화"""
    # 전체 선택
    subprocess.run(["adb", "-s", DEVICE_ID, "shell", "input keyevent KEYCODE_MOVE_END"], capture_output=True)
    time.sleep(0.2)

    # 여러 번 삭제 (긴 텍스트 대비)
    for _ in range(15):
        subprocess.run(["adb", "-s", DEVICE_ID, "shell", "input keyevent KEYCODE_DEL"], capture_output=True)
        time.sleep(0.05)

    time.sleep(0.3)

def screenshot(filename):
    Path("screenshots").mkdir(exist_ok=True)
    subprocess.run(["adb", "-s", DEVICE_ID, "shell", "screencap -p /sdcard/screen.png"], capture_output=True)
    subprocess.run(["adb", "-s", DEVICE_ID, "pull", "/sdcard/screen.png", f"screenshots/{filename}"], capture_output=True)
    print(f"[SCREENSHOT] {filename}")

print("="*60)
print("  SOCKS 프로필 입력 테스트")
print("="*60)

# 이미 SOCKS 설정 화면에 있고, 서버 입력 다이얼로그가 열려있다고 가정
print("\n[1] 현재 화면 캡처...")
screenshot("test_01_current.png")

# 서버 주소 입력 (이미 다이얼로그가 열려있으면 바로 입력)
print("\n[2] 서버 주소 입력...")
print("  입력 필드 클릭...")
tap(540, 900, wait=2)  # 입력 필드

print("  기존 텍스트 삭제...")
clear_field()

print("  새 주소 입력...")
input_text("211.254.24.43")

print("  확정 버튼 클릭...")
tap(856, 1075, wait=3)  # 确定 버튼
screenshot("test_02_server_done.png")

print("\n완료! screenshots 폴더 확인")