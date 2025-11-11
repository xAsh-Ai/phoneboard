import uiautomator2 as u2
import time

device_id = "988b19394652323039"
d = u2.connect(device_id)

print(f"Connected to device {device_id}")

try:
    # Ensure portrait mode
    print("\n1. Setting portrait mode...")
    d.set_orientation("natural")
    time.sleep(2)

    # Launch NekoBox
    print("\n2. Launching NekoBox...")
    d.app_start("moe.nb4a")
    time.sleep(3)

    d.screenshot("screenshots/3039_step1_main.png")
    print("   Screenshot: 3039_step1_main.png")

    # Click + button
    print("\n3. Clicking + button...")
    plus_btn = d(resourceId="moe.nb4a:id/add_profile")
    if plus_btn.exists:
        plus_btn.click()
    else:
        d.click(972, 138)  # Top right + button
    time.sleep(2)

    d.screenshot("screenshots/3039_step2_add_dialog.png")
    print("   Screenshot: 3039_step2_add_dialog.png")

    # Click the arrow to go to profile type selection
    print("\n4. Clicking arrow to proceed...")
    # Arrow is typically on the right side of the dialog
    arrow = d(resourceId="android:id/button1")  # Positive button
    if arrow.exists:
        arrow.click()
    else:
        # Try clicking the right side of the Add Profile dialog
        d.click(735, 162)  # Arrow position
    time.sleep(2)

    d.screenshot("screenshots/3039_step3_profile_types.png")
    print("   Screenshot: 3039_step3_profile_types.png")

    # Select SOCKS profile type
    print("\n5. Selecting SOCKS profile type...")
    socks = d(text="SOCKS")
    manual = d(text="手动输入")

    if socks.exists:
        socks.click()
    elif manual.exists:
        manual.click()
    else:
        # Click in the middle area where SOCKS option usually is
        d.click(540, 700)
    time.sleep(2)

    d.screenshot("screenshots/3039_step4_edit_form.png")
    print("   Screenshot: 3039_step4_edit_form.png")

    # Now fill the form
    print("\n6. Filling profile fields...")

    # Server
    print("   - Server: 211.254.24.43")
    server = d(text="服务器")
    if server.exists:
        server.click()
        time.sleep(1)
        edit = d(resourceId="android:id/edit")
        if edit.exists:
            edit.clear_text()
            time.sleep(0.3)
            edit.set_text("211.254.24.43")
            time.sleep(0.5)
            # Click confirm
            confirm = d(text="确定")
            if confirm.exists:
                confirm.click()
            else:
                d.click(856, 1002)
            time.sleep(1)

    # Port
    print("   - Port: 4020")
    port = d(text="服务器端口")
    if port.exists:
        port.click()
        time.sleep(1)
        edit = d(resourceId="android:id/edit")
        if edit.exists:
            edit.clear_text()
            time.sleep(0.3)
            edit.set_text("4020")
            time.sleep(0.5)
            confirm = d(text="确定")
            if confirm.exists:
                confirm.click()
            else:
                d.click(856, 1002)
            time.sleep(1)

    # Username
    print("   - Username: nicegolf")
    username = d(text="用户名 (可选)")
    if username.exists:
        username.click()
        time.sleep(1)
        edit = d(resourceId="android:id/edit")
        if edit.exists:
            edit.clear_text()
            time.sleep(0.3)
            edit.set_text("nicegolf")
            time.sleep(0.5)
            confirm = d(text="确定")
            if confirm.exists:
                confirm.click()
            else:
                d.click(856, 1002)
            time.sleep(1)

    # Scroll down for password
    print("\n7. Scrolling to password...")
    d.swipe(540, 1200, 540, 600, 0.3)
    time.sleep(1)

    # Password
    print("   - Password: 1234")
    password = d(text="密码 (可选)")
    if password.exists:
        password.click()
        time.sleep(1)
        edit = d(resourceId="android:id/edit")
        if edit.exists:
            edit.clear_text()
            time.sleep(0.3)
            edit.set_text("1234")
            time.sleep(0.5)
            confirm = d(text="确定")
            if confirm.exists:
                confirm.click()
            else:
                d.click(856, 1002)
            time.sleep(1)

    # Scroll back up
    d.swipe(540, 600, 540, 1200, 0.3)
    time.sleep(1)

    d.screenshot("screenshots/3039_step5_filled.png")
    print("\n   Screenshot: 3039_step5_filled.png")

    # Click Apply
    print("\n8. Saving profile...")
    apply = d(resourceId="moe.nb4a:id/action_apply")
    if apply.exists:
        apply.click()
    else:
        # Checkmark at top right
        d.click(650, 138)
    time.sleep(3)

    d.screenshot("screenshots/3039_step6_final.png")
    print("   Screenshot: 3039_step6_final.png")

    print("\n" + "="*60)
    print("Profile Creation Completed for Device 3039")
    print("="*60)
    print("Server: 211.254.24.43")
    print("Port: 4020")
    print("Username: nicegolf")
    print("Password: 1234")
    print("Protocol: SOCKS5")
    print("="*60)

except Exception as e:
    print(f"\nError: {e}")
    import traceback
    traceback.print_exc()
