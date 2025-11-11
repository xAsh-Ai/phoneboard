#!/usr/bin/env python3
"""Pure ADB approach - text input via adb shell input text"""
import subprocess
import time

DEVICE_ID = "988919484344525849"
ADB = r"C:\Program Files\Laixi\tools\platform-tools\adb.exe"

def adb(cmd):
    """Execute ADB command"""
    full_cmd = [ADB, "-s", DEVICE_ID, "shell", cmd]
    result = subprocess.run(full_cmd, capture_output=True, text=True)
    return result.stdout.strip()

def click(x, y, delay=0.5):
    """Click at coordinates"""
    adb(f"input tap {x} {y}")
    time.sleep(delay)

def type_text(text, delay=0.3):
    """Type text using adb shell input"""
    # Escape special characters for shell
    escaped = text.replace(" ", "%s")
    adb(f"input text {escaped}")
    time.sleep(delay)

def press_key(key, delay=0.3):
    """Press a key"""
    adb(f"input keyevent {key}")
    time.sleep(delay)

def screenshot(name):
    """Take screenshot"""
    adb(f"screencap /sdcard/{name}.png")
    subprocess.run([ADB, "-s", DEVICE_ID, "pull", f"/sdcard/{name}.png", f"screenshots/{name}.png"],
                   capture_output=True)
    print(f"   Screenshot: {name}.png")

def main():
    print("="*60)
    print("PURE ADB E2E TEST - Manual Step by Step")
    print("="*60)

    # Step 1: Create new SOCKS profile
    print("\n[Step 1] Opening profile creation menu...")
    click(1010, 182, 1)  # Menu
    screenshot("step1_menu")

    click(667, 211, 1)   # Add Server Config
    screenshot("step2_add_server")

    click(681, 882, 1)   # Manual Input
    screenshot("step3_manual")

    click(737, 363, 1.5) # SOCKS
    screenshot("step4_socks_edit")

    print("OK Profile creation screen opened")

    # Step 2: Set Protocol to SOCKS5
    print("\n[Step 2] Setting protocol to SOCKS5...")
    click(540, 867, 0.8)    # Click protocol field
    screenshot("step5_protocol_dialog")

    click(448, 1153, 0.5)   # Select SOCKS5
    screenshot("step6_protocol_set")
    print("OK Protocol: SOCKS5")

    # Step 3: Set Server - USING ADB INPUT TEXT
    print("\n[Step 3] Setting Server to 211.254.24.43...")
    click(540, 1135, 0.8)   # Click server field
    screenshot("step7_server_dialog_open")

    # Clear existing text
    print("   Clearing existing text...")
    for _ in range(15):
        press_key("KEYCODE_DEL", 0.03)

    # Type new server using ADB
    print("   Typing: 211.254.24.43")
    type_text("211.254.24.43", 0.5)
    screenshot("step8_server_typed")

    # Click confirm button
    print("   Clicking confirm button...")
    click(648, 789, 0.5)    # Confirm button coordinates
    screenshot("step9_server_confirmed")
    print("OK Server should be set")

    # Step 4: Set Port - USING ADB INPUT TEXT
    print("\n[Step 4] Setting Port to 4020...")
    click(540, 1403, 0.8)   # Click port field
    screenshot("step10_port_dialog_open")

    print("   Clearing existing text...")
    for _ in range(10):
        press_key("KEYCODE_DEL", 0.03)

    print("   Typing: 4020")
    type_text("4020", 0.5)
    screenshot("step11_port_typed")

    print("   Clicking confirm button...")
    click(648, 789, 0.5)
    screenshot("step12_port_confirmed")
    print("OK Port should be set")

    # Step 5: Scroll down
    print("\n[Step 5] Scrolling down...")
    adb("input swipe 540 1400 540 800 300")
    time.sleep(0.5)
    screenshot("step13_scrolled_down")

    # Step 6: Set Username
    print("\n[Step 6] Setting Username to nicegolf...")
    click(540, 970, 0.8)    # Click username field (approximate)
    screenshot("step14_username_dialog_open")

    print("   Typing: nicegolf")
    type_text("nicegolf", 0.5)
    screenshot("step15_username_typed")

    print("   Clicking confirm button...")
    click(648, 789, 0.5)
    screenshot("step16_username_confirmed")
    print("OK Username should be set")

    # Step 7: Set Password
    print("\n[Step 7] Setting Password to 1234...")
    click(540, 1238, 0.8)   # Click password field (approximate)
    screenshot("step17_password_dialog_open")

    print("   Typing: 1234")
    type_text("1234", 0.5)
    screenshot("step18_password_typed")

    print("   Clicking confirm button...")
    click(648, 789, 0.5)
    screenshot("step19_password_confirmed")
    print("OK Password should be set")

    # Step 8: Scroll back up and Apply
    print("\n[Step 8] Scrolling back up...")
    adb("input swipe 540 800 540 1400 300")
    time.sleep(0.5)
    screenshot("step20_scrolled_up")

    print("\n[Step 9] Clicking Apply button...")
    click(856, 182, 2)
    screenshot("step21_final_result")

    print("\n" + "="*60)
    print("E2E Test Complete!")
    print("Please check screenshots/ folder for step-by-step results")
    print("="*60)

if __name__ == "__main__":
    main()
