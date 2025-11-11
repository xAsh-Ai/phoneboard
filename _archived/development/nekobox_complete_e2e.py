#!/usr/bin/env python3
"""Complete E2E NekoBox SOCKS5 profile creation - properly filling all fields"""
import uiautomator2 as u2
import time

DEVICE_ID = "988919484344525849"

def main():
    print(f"Connecting to device {DEVICE_ID}...")
    d = u2.connect(DEVICE_ID)

    print("Device orientation:", "Landscape" if d.info['displayWidth'] > d.info['displayHeight'] else "Portrait")

    # Step 1: Open menu and create new SOCKS profile
    print("\n=== Step 1: Creating new SOCKS profile ===")

    # Click menu button (top right, 3 dots)
    print("Clicking menu button...")
    d.click(1010, 182)
    time.sleep(1)

    # Click "添加服务器配置"
    print("Clicking Add Server Configuration...")
    d.click(667, 211)
    time.sleep(1)

    # Click "手动输入"
    print("Clicking Manual Input...")
    d.click(681, 882)
    time.sleep(1)

    # Click "SOCKS"
    print("Clicking SOCKS...")
    d.click(737, 363)
    time.sleep(1.5)

    print("OK New SOCKS profile creation screen opened")

    # Step 2: Configure all fields
    print("\n=== Step 2: Configuring profile fields ===")

    # 2a. Set protocol to SOCKS5 (if not already)
    print("\n2a. Setting protocol to SOCKS5...")
    d.click(540, 867)  # Click protocol field
    time.sleep(0.8)
    d.click(448, 1153)  # Select SOCKS5 from dropdown
    time.sleep(0.5)
    print("   OK Protocol set to SOCKS5")

    # 2b. Set Server IP
    print("\n2b. Setting Server IP to 211.254.24.43...")
    d.click(540, 1135)  # Click server field
    time.sleep(0.5)

    # Clear and enter new server
    d.send_keys("", clear=True)
    d.set_fastinput_ime(True)
    d.clear_text()
    d.send_keys("211.254.24.43")
    time.sleep(0.3)
    d.press("back")  # Close keyboard
    time.sleep(0.3)
    print("   OK Server IP set to 211.254.24.43")

    # 2c. Set Port
    print("\n2c. Setting Port to 4020...")
    d.click(540, 1403)  # Click port field
    time.sleep(0.5)

    d.send_keys("", clear=True)
    d.clear_text()
    d.send_keys("4020")
    time.sleep(0.3)
    d.press("back")
    time.sleep(0.3)
    print("   OK Port set to 4020")

    # 2d. Scroll down to see username and password fields
    print("\n2d. Scrolling down to access username/password fields...")
    d.swipe(540, 1400, 540, 800, 0.3)
    time.sleep(0.5)

    # 2e. Set Username
    print("\n2e. Setting Username to nicegolf...")
    username_coords = d(textContains="用户名").info['bounds']
    username_center_y = (username_coords['top'] + username_coords['bottom']) // 2
    d.click(540, username_center_y)
    time.sleep(0.5)

    d.send_keys("nicegolf")
    time.sleep(0.3)
    d.press("back")
    time.sleep(0.3)
    print("   OK Username set to nicegolf")

    # 2f. Set Password
    print("\n2f. Setting Password to 1234...")
    password_coords = d(textContains="密码").info['bounds']
    password_center_y = (password_coords['top'] + password_coords['bottom']) // 2
    d.click(540, password_center_y)
    time.sleep(0.5)

    d.send_keys("1234")
    time.sleep(0.3)
    d.press("back")
    time.sleep(0.3)
    print("   OK Password set to 1234")

    # Step 3: Save the profile
    print("\n=== Step 3: Saving profile ===")

    # Scroll back up to see Apply button
    print("Scrolling back up...")
    d.swipe(540, 800, 540, 1400, 0.3)
    time.sleep(0.5)

    # Click Apply button
    print("Clicking Apply button...")
    apply_btn = d(resourceId="moe.nb4a:id/action_apply")
    if apply_btn.exists:
        apply_btn.click()
        print("   OK Apply button clicked")
    else:
        print("   Fallback: Using coordinates")
        d.click(856, 182)

    time.sleep(2)

    # Step 4: Verify profile was created
    print("\n=== Step 4: Verifying profile creation ===")

    d.screenshot("screenshots/e2e_complete_final.png")
    print("Screenshot saved: screenshots/e2e_complete_final.png")

    # Check if we're back on main screen
    if d(text="NekoBox").exists:
        print("OK Back on main screen")

        # Look for the created profile
        time.sleep(1)
        d.screenshot("screenshots/e2e_profile_list.png")
        print("Profile list screenshot saved")

        # Check if profile exists
        if d(textContains="211.254.24.43").exists or d(textContains="4020").exists:
            print("\nSUCCESS: Profile created with correct server/port!")
        else:
            print("\nWARNING: Profile may have been created with default values")
            print("Please check screenshots to verify")
    else:
        print("Still on edit screen - profile may not have been saved")

    print("\n" + "="*50)
    print("E2E Test Complete!")
    print("="*50)

if __name__ == "__main__":
    main()
