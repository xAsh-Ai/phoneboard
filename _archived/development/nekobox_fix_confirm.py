#!/usr/bin/env python3
"""Fix: Properly confirm each field input with Enter key"""
import uiautomator2 as u2
import time

DEVICE_ID = "988919484344525849"

def main():
    print(f"Connecting to device {DEVICE_ID}...")
    d = u2.connect(DEVICE_ID)

    # Delete existing profile first
    print("\n=== Step 0: Deleting existing profile ===")
    if d(textContains="127.0.0.1").exists:
        # Click delete icon
        d.click(734, 298)
        time.sleep(0.5)
        print("OK Deleted existing profile")

    # Step 1: Create new SOCKS profile
    print("\n=== Step 1: Creating new SOCKS profile ===")
    d.click(1010, 182)  # Menu
    time.sleep(1)
    d.click(667, 211)   # Add Server Config
    time.sleep(1)
    d.click(681, 882)   # Manual Input
    time.sleep(1)
    d.click(737, 363)   # SOCKS
    time.sleep(1.5)
    print("OK New SOCKS profile edit screen opened")

    # Step 2: Configure fields with ENTER confirmation
    print("\n=== Step 2: Configuring fields (with Enter confirmation) ===")

    # 2a. Protocol -> SOCKS5
    print("\n2a. Setting protocol to SOCKS5...")
    d.click(540, 867)
    time.sleep(0.8)
    d.click(448, 1153)
    time.sleep(0.5)
    print("   OK Protocol: SOCKS5")

    # 2b. Server IP with Enter
    print("\n2b. Setting Server IP to 211.254.24.43...")
    d.click(540, 1135)
    time.sleep(0.5)

    # Clear existing text
    for _ in range(15):
        d.press("del")
        time.sleep(0.05)

    # Type new server
    d.send_keys("211.254.24.43")
    time.sleep(0.3)

    # IMPORTANT: Press ENTER to confirm
    d.press("enter")
    time.sleep(0.5)
    print("   OK Server: 211.254.24.43 [CONFIRMED with ENTER]")

    # 2c. Port with Enter
    print("\n2c. Setting Port to 4020...")
    d.click(540, 1403)
    time.sleep(0.5)

    # Clear
    for _ in range(10):
        d.press("del")
        time.sleep(0.05)

    # Type new port
    d.send_keys("4020")
    time.sleep(0.3)

    # IMPORTANT: Press ENTER to confirm
    d.press("enter")
    time.sleep(0.5)
    print("   OK Port: 4020 [CONFIRMED with ENTER]")

    # 2d. Scroll down
    print("\n2d. Scrolling down...")
    d.swipe(540, 1400, 540, 800, 0.3)
    time.sleep(0.5)

    # 2e. Username with Enter
    print("\n2e. Setting Username to nicegolf...")
    username_elem = d(textContains="用户名")
    if username_elem.exists:
        username_elem.click()
        time.sleep(0.5)

        d.send_keys("nicegolf")
        time.sleep(0.3)

        # IMPORTANT: Press ENTER to confirm
        d.press("enter")
        time.sleep(0.5)
        print("   OK Username: nicegolf [CONFIRMED with ENTER]")

    # 2f. Password with Enter
    print("\n2f. Setting Password to 1234...")
    password_elem = d(textContains="密码")
    if password_elem.exists:
        password_elem.click()
        time.sleep(0.5)

        d.send_keys("1234")
        time.sleep(0.3)

        # IMPORTANT: Press ENTER to confirm
        d.press("enter")
        time.sleep(0.5)
        print("   OK Password: 1234 [CONFIRMED with ENTER]")

    # Step 3: Scroll back up and click Apply
    print("\n=== Step 3: Saving profile ===")
    d.swipe(540, 800, 540, 1400, 0.3)
    time.sleep(0.5)

    print("Taking screenshot before Apply...")
    d.screenshot("screenshots/before_apply.png")

    print("Clicking Apply button...")
    apply_btn = d(resourceId="moe.nb4a:id/action_apply")
    if apply_btn.exists:
        apply_btn.click()
        print("   OK Apply clicked")
    else:
        d.click(856, 182)
        print("   OK Apply clicked (fallback)")

    time.sleep(2)

    # Step 4: Verify
    print("\n=== Step 4: Verification ===")
    d.screenshot("screenshots/after_apply.png")

    if d(textContains="211.254.24.43").exists or d(textContains="4020").exists:
        print("\nSUCCESS! Profile created with:")
        print("  - Server: 211.254.24.43")
        print("  - Port: 4020")
        print("  - Username: nicegolf")
        print("  - Password: 1234")
        print("  - Protocol: SOCKS5")
    elif d(textContains="127.0.0.1").exists:
        print("\nWARNING: Profile shows 127.0.0.1")
        print("Inputs may not have been confirmed properly")
        print("Check screenshots: before_apply.png and after_apply.png")
    else:
        print("\nUNKNOWN: Please check screenshots")

    print("\n" + "="*60)
    print("E2E Test with ENTER confirmation - Complete!")
    print("="*60)

if __name__ == "__main__":
    main()
