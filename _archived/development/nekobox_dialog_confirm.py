#!/usr/bin/env python3
"""Fix: Click dialog Confirm buttons (确定) after each input"""
import uiautomator2 as u2
import time

DEVICE_ID = "988919484344525849"

def main():
    print(f"Connecting to device {DEVICE_ID}...")
    d = u2.connect(DEVICE_ID)

    # Delete existing profile
    print("\n=== Step 0: Deleting existing profile ===")
    if d(textContains="127.0.0.1").exists:
        d.click(734, 298)
        time.sleep(0.5)
        print("OK Deleted")

    # Create new SOCKS profile
    print("\n=== Step 1: Creating new SOCKS profile ===")
    d.click(1010, 182)
    time.sleep(1)
    d.click(667, 211)
    time.sleep(1)
    d.click(681, 882)
    time.sleep(1)
    d.click(737, 363)
    time.sleep(1.5)
    print("OK Edit screen opened")

    # Configure fields
    print("\n=== Step 2: Configuring fields ===")

    # Protocol
    print("\n2a. Protocol -> SOCKS5...")
    d.click(540, 867)
    time.sleep(0.8)
    d.click(448, 1153)
    time.sleep(0.5)
    print("   OK SOCKS5")

    # Server - CLICK CONFIRM BUTTON IN DIALOG
    print("\n2b. Server -> 211.254.24.43...")
    d.click(540, 1135)
    time.sleep(0.8)

    # Clear and type
    for _ in range(15):
        d.press("del")
        time.sleep(0.03)

    d.send_keys("211.254.24.43")
    time.sleep(0.3)

    # CLICK CONFIRM BUTTON (确定)
    confirm_btn = d(text="确定")
    if confirm_btn.exists:
        confirm_btn.click()
        print("   OK Server confirmed via dialog button")
    else:
        print("   WARNING: Confirm button not found, trying coordinates")
        d.click(648, 789)  # Approximate confirm button position

    time.sleep(0.5)

    # Port - CLICK CONFIRM BUTTON IN DIALOG
    print("\n2c. Port -> 4020...")
    d.click(540, 1403)
    time.sleep(0.8)

    # Clear and type
    for _ in range(10):
        d.press("del")
        time.sleep(0.03)

    d.send_keys("4020")
    time.sleep(0.3)

    # CLICK CONFIRM BUTTON (确定)
    confirm_btn = d(text="确定")
    if confirm_btn.exists:
        confirm_btn.click()
        print("   OK Port confirmed via dialog button")
    else:
        d.click(648, 789)

    time.sleep(0.5)

    # Scroll down
    print("\n2d. Scrolling down...")
    d.swipe(540, 1400, 540, 800, 0.3)
    time.sleep(0.5)

    # Username - CLICK CONFIRM BUTTON IN DIALOG
    print("\n2e. Username -> nicegolf...")
    username_elem = d(textContains="用户名")
    if username_elem.exists:
        username_elem.click()
        time.sleep(0.8)

        d.send_keys("nicegolf")
        time.sleep(0.3)

        # CLICK CONFIRM BUTTON (确定)
        confirm_btn = d(text="确定")
        if confirm_btn.exists:
            confirm_btn.click()
            print("   OK Username confirmed via dialog button")
        else:
            d.click(648, 789)

        time.sleep(0.5)

    # Password - CLICK CONFIRM BUTTON IN DIALOG
    print("\n2f. Password -> 1234...")
    password_elem = d(textContains="密码")
    if password_elem.exists:
        password_elem.click()
        time.sleep(0.8)

        d.send_keys("1234")
        time.sleep(0.3)

        # CLICK CONFIRM BUTTON (确定)
        confirm_btn = d(text="确定")
        if confirm_btn.exists:
            confirm_btn.click()
            print("   OK Password confirmed via dialog button")
        else:
            d.click(648, 789)

        time.sleep(0.5)

    # Scroll back up
    print("\n=== Step 3: Saving profile ===")
    d.swipe(540, 800, 540, 1400, 0.3)
    time.sleep(0.5)

    # Take screenshot before Apply
    print("Screenshot before Apply...")
    d.screenshot("screenshots/final_before_apply.png")

    # Click Apply
    print("Clicking Apply...")
    apply_btn = d(resourceId="moe.nb4a:id/action_apply")
    if apply_btn.exists:
        apply_btn.click()
    else:
        d.click(856, 182)

    time.sleep(2)

    # Verify
    print("\n=== Step 4: Verification ===")
    d.screenshot("screenshots/final_after_apply.png")

    if d(textContains="211.254.24.43").exists:
        print("\n" + "="*60)
        print("SUCCESS! Profile created:")
        print("  Server: 211.254.24.43")
        print("  Port: 4020")
        print("  Username: nicegolf")
        print("  Password: 1234")
        print("  Protocol: SOCKS5")
        print("="*60)
    elif d(textContains="4020").exists:
        print("\nPARTIAL SUCCESS: Port 4020 visible")
    elif d(textContains="127.0.0.1").exists:
        print("\nFAILURE: Still showing 127.0.0.1")
        print("Check screenshots")
    else:
        print("\nUNCLEAR: Check screenshots")

if __name__ == "__main__":
    main()
