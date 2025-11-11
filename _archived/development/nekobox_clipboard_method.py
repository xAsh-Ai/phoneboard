#!/usr/bin/env python3
"""NekoBox E2E using Clipboard method for reliable text input"""
import uiautomator2 as u2
import subprocess
import time

DEVICE_ID = "988919484344525849"
ADB = r"C:\Program Files\Laixi\tools\platform-tools\adb.exe"

def set_clipboard(text):
    """Set Android clipboard"""
    cmd = [ADB, "-s", DEVICE_ID, "shell", f"am broadcast -a clipper.set -e text '{text}'"]
    subprocess.run(cmd, capture_output=True)

def adb_shell(cmd):
    """Execute ADB shell command"""
    subprocess.run([ADB, "-s", DEVICE_ID, "shell", cmd], capture_output=True)

def main():
    print("="*70)
    print("NekoBox E2E - Using Clipboard Method")
    print("="*70)

    d = u2.connect(DEVICE_ID)

    # Clean up
    print("\n[0] Cleaning up existing profiles...")
    while d(textContains="127.0.0.1").exists or d(textContains=":").exists:
        try:
            d.click(734, 298)  # Delete first profile
            time.sleep(0.3)
        except:
            break
    print("OK Clean")

    # Create new profile
    print("\n[1] Creating new SOCKS profile...")
    d.click(1010, 182)  # Menu
    time.sleep(1)
    d.click(667, 211)   # Add Server Config
    time.sleep(1)
    d.click(681, 882)   # Manual Input
    time.sleep(1)
    d.click(737, 363)   # SOCKS
    time.sleep(1.5)
    print("OK Edit screen")

    # Protocol
    print("\n[2] Protocol -> SOCKS5...")
    d.click(540, 867)
    time.sleep(0.8)
    d.click(448, 1153)
    time.sleep(0.5)
    print("OK SOCKS5")

    # Server using CLIPBOARD
    print("\n[3] Server -> 211.254.24.43 (via clipboard)...")
    d.click(540, 1135)
    time.sleep(1)

    # Set clipboard
    set_clipboard("211.254.24.43")
    time.sleep(0.3)

    # Select all and delete
    adb_shell("input keyevent KEYCODE_A")
    time.sleep(0.1)
    adb_shell("input keyevent KEYCODE_DEL")
    time.sleep(0.2)

    # Paste from clipboard
    adb_shell("input keyevent KEYCODE_PASTE")
    time.sleep(0.5)

    d.screenshot("screenshots/clipboard_server_typed.png")

    # Find and click confirm button using UI selector
    print("   Finding confirm button...")
    confirm = d(text="确定")
    if confirm.exists:
        info = confirm.info
        print(f"   Confirm button found at bounds: {info['bounds']}")
        confirm.click()
        print("   OK Clicked confirm button")
    else:
        print("   WARNING: Confirm button not found, trying ENTER")
        adb_shell("input keyevent KEYCODE_ENTER")

    time.sleep(0.5)
    d.screenshot("screenshots/clipboard_after_server.png")

    # Port using CLIPBOARD
    print("\n[4] Port -> 4020 (via clipboard)...")
    d.click(540, 1403)
    time.sleep(1)

    set_clipboard("4020")
    time.sleep(0.3)

    adb_shell("input keyevent KEYCODE_A")
    time.sleep(0.1)
    adb_shell("input keyevent KEYCODE_DEL")
    time.sleep(0.2)
    adb_shell("input keyevent KEYCODE_PASTE")
    time.sleep(0.5)

    confirm = d(text="确定")
    if confirm.exists:
        confirm.click()
        print("   OK Clicked confirm")
    else:
        adb_shell("input keyevent KEYCODE_ENTER")

    time.sleep(0.5)

    # Scroll down
    print("\n[5] Scrolling down...")
    d.swipe(540, 1400, 540, 800, 0.3)
    time.sleep(0.5)

    # Username
    print("\n[6] Username -> nicegolf (via clipboard)...")
    d(textContains="用户名").click()
    time.sleep(1)

    set_clipboard("nicegolf")
    time.sleep(0.3)
    adb_shell("input keyevent KEYCODE_PASTE")
    time.sleep(0.5)

    confirm = d(text="确定")
    if confirm.exists:
        confirm.click()
    else:
        adb_shell("input keyevent KEYCODE_ENTER")

    time.sleep(0.5)

    # Password
    print("\n[7] Password -> 1234 (via clipboard)...")
    d(textContains="密码").click()
    time.sleep(1)

    set_clipboard("1234")
    time.sleep(0.3)
    adb_shell("input keyevent KEYCODE_PASTE")
    time.sleep(0.5)

    confirm = d(text="确定")
    if confirm.exists:
        confirm.click()
    else:
        adb_shell("input keyevent KEYCODE_ENTER")

    time.sleep(0.5)

    # Scroll up
    print("\n[8] Scrolling up...")
    d.swipe(540, 800, 540, 1400, 0.3)
    time.sleep(0.5)

    # Screenshot before apply
    print("\n[9] Screenshot before Apply...")
    d.screenshot("screenshots/clipboard_before_apply.png")

    # Apply
    print("\n[10] Clicking Apply...")
    apply_btn = d(resourceId="moe.nb4a:id/action_apply")
    if apply_btn.exists:
        apply_btn.click()
    else:
        d.click(856, 182)

    time.sleep(2)

    # Final verification
    print("\n[11] Final verification...")
    d.screenshot("screenshots/clipboard_final.png")

    if d(textContains="211.254.24.43").exists:
        print("\n" + "="*70)
        print("SUCCESS! Profile created with correct server!")
        print("="*70)
    elif d(textContains="4020").exists:
        print("\nPARTIAL SUCCESS: Port visible")
    else:
        print("\nCheck screenshots for results")

if __name__ == "__main__":
    main()
