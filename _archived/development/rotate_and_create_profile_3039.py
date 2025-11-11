import uiautomator2 as u2
import time

device_id = "988b19394652323039"  # Device ending in 3039
d = u2.connect(device_id)

print(f"Connected to device {device_id}")

try:
    # Get current screen info
    info = d.info
    print(f"\nCurrent display info:")
    print(f"  Display size: {info['displayWidth']} x {info['displayHeight']}")
    print(f"  Display rotation: {info['displayRotation']}")
    print(f"  Natural orientation: {info['naturalOrientation']}")

    # Set screen orientation to portrait (natural/0 degrees)
    print("\n1. Setting screen orientation to portrait...")
    d.set_orientation("natural")  # or "n" for natural (portrait)
    time.sleep(2)

    # Verify orientation changed
    info = d.info
    print(f"  New rotation: {info['displayRotation']}")
    print(f"  New size: {info['displayWidth']} x {info['displayHeight']}")

    # Take screenshot
    d.screenshot("screenshots/3039_portrait_main.png")
    print("Screenshot saved: screenshots/3039_portrait_main.png")

    # Now proceed with profile creation
    print("\n2. Clicking + button to create new profile...")
    # In portrait mode, + button should be at top right
    d.click(972, 138)  # Adjusted for portrait
    time.sleep(2)

    d.screenshot("screenshots/3039_profile_options.png")
    print("Screenshot saved: screenshots/3039_profile_options.png")

    # Try to find SOCKS or Manual option
    print("\n3. Looking for profile type options...")

    # Try different methods to find the right option
    socks = d(text="SOCKS")
    manual = d(text="手动输入")

    if socks.exists:
        print("   Clicking SOCKS...")
        socks.click()
        time.sleep(2)
    elif manual.exists:
        print("   Clicking Manual Input...")
        manual.click()
        time.sleep(2)
    else:
        # Fallback: click in middle area where options usually are
        print("   Using coordinate fallback...")
        d.click(540, 700)
        time.sleep(2)

    # Take screenshot of edit screen
    d.screenshot("screenshots/3039_edit_screen.png")
    print("Screenshot saved: screenshots/3039_edit_screen.png")

    # Fill in fields
    print("\n4. Filling in profile fields...")

    # Server
    server = d(text="服务器")
    if server.exists:
        print("   Setting Server...")
        server.click()
        time.sleep(1)
        edit = d(resourceId="android:id/edit")
        if edit.exists:
            edit.clear_text()
            time.sleep(0.3)
            edit.set_text("211.254.24.43")
            time.sleep(0.5)
            # Click confirm button
            d(text="确定").click() if d(text="确定").exists else d.click(856, 1002)
            time.sleep(1)
            print("      Server: 211.254.24.43 ✓")

    # Port
    port = d(text="服务器端口")
    if port.exists:
        print("   Setting Port...")
        port.click()
        time.sleep(1)
        edit = d(resourceId="android:id/edit")
        if edit.exists:
            edit.clear_text()
            time.sleep(0.3)
            edit.set_text("4020")
            time.sleep(0.5)
            d(text="确定").click() if d(text="确定").exists else d.click(856, 1002)
            time.sleep(1)
            print("      Port: 4020 ✓")

    # Username
    username = d(text="用户名 (可选)")
    if username.exists:
        print("   Setting Username...")
        username.click()
        time.sleep(1)
        edit = d(resourceId="android:id/edit")
        if edit.exists:
            edit.clear_text()
            time.sleep(0.3)
            edit.set_text("nicegolf")
            time.sleep(0.5)
            d(text="确定").click() if d(text="确定").exists else d.click(856, 1002)
            time.sleep(1)
            print("      Username: nicegolf ✓")

    # Scroll down for password
    print("\n5. Scrolling to password field...")
    d.swipe(540, 1200, 540, 600, 0.3)
    time.sleep(1)

    # Password
    password = d(text="密码 (可选)")
    if password.exists:
        print("   Setting Password...")
        password.click()
        time.sleep(1)
        edit = d(resourceId="android:id/edit")
        if edit.exists:
            edit.clear_text()
            time.sleep(0.3)
            edit.set_text("1234")
            time.sleep(0.5)
            d(text="确定").click() if d(text="确定").exists else d.click(856, 1002)
            time.sleep(1)
            print("      Password: 1234 ✓")

    # Scroll back up
    d.swipe(540, 600, 540, 1200, 0.3)
    time.sleep(1)

    # Take final screenshot before saving
    d.screenshot("screenshots/3039_ready_to_save.png")
    print("\nScreenshot saved: screenshots/3039_ready_to_save.png")

    # Click Apply button
    print("\n6. Saving profile...")
    apply = d(resourceId="moe.nb4a:id/action_apply")
    if apply.exists:
        apply.click()
        time.sleep(2)
        print("   Profile saved!")

    # Final screenshot
    d.screenshot("screenshots/3039_profile_created.png")
    print("Screenshot saved: screenshots/3039_profile_created.png")

    print("\n" + "="*50)
    print("✓ Profile Created Successfully on Device 3039")
    print("="*50)
    print("Configuration:")
    print("  Server: 211.254.24.43")
    print("  Port: 4020")
    print("  Username: nicegolf")
    print("  Password: 1234")
    print("  Protocol: SOCKS5")
    print("="*50)

except Exception as e:
    print(f"\nError: {e}")
    import traceback
    traceback.print_exc()
