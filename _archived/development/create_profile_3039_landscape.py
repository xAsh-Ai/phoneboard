import uiautomator2 as u2
import time

device_id = "988b19394652323039"
d = u2.connect(device_id)

print(f"Connected to device {device_id}")

try:
    # Get current display info
    info = d.info
    print(f"\nDisplay info:")
    print(f"  Size: {info['displayWidth']} x {info['displayHeight']}")
    print(f"  Rotation: {info['displayRotation']}")

    # Launch NekoBox
    print("\n1. Launching NekoBox...")
    d.app_start("moe.nb4a")
    time.sleep(3)

    d.screenshot("screenshots/3039_landscape_main.png")
    print("   Screenshot: 3039_landscape_main.png")

    # In landscape mode, + button is at different position
    print("\n2. Clicking + button (landscape mode)...")
    # Landscape: width=1920, height=1080
    # Plus button should be at top right
    d.click(1030, 117)  # Adjusted for landscape
    time.sleep(2)

    d.screenshot("screenshots/3039_landscape_add_dialog.png")
    print("   Screenshot: 3039_landscape_add_dialog.png")

    # Click arrow/OK to proceed
    print("\n3. Clicking to proceed...")
    # Try to find and click the arrow/button
    arrow = d(resourceId="android:id/button1")
    if arrow.exists:
        arrow.click()
    else:
        # In landscape, dialog is centered
        # Click on the right side of the dialog
        d.click(1200, 540)  # Right side of dialog
    time.sleep(2)

    d.screenshot("screenshots/3039_landscape_profile_types.png")
    print("   Screenshot: 3039_landscape_profile_types.png")

    # Select SOCKS
    print("\n4. Selecting SOCKS...")
    socks = d(text="SOCKS")
    if socks.exists:
        socks.click()
    else:
        # Fallback coordinate for landscape
        d.click(667, 211)  # Middle-left area for SOCKS option
    time.sleep(2)

    d.screenshot("screenshots/3039_landscape_edit.png")
    print("   Screenshot: 3039_landscape_edit.png")

    # Fill fields
    print("\n5. Filling fields...")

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
            # Confirm button in landscape
            confirm = d(text="确定")
            if confirm.exists:
                confirm.click()
            else:
                # Landscape confirm button position
                d.click(1400, 540)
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
                d.click(1400, 540)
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
                d.click(1400, 540)
            time.sleep(1)

    # Scroll for password (horizontal swipe in landscape)
    print("\n6. Scrolling to password...")
    d.swipe(960, 700, 960, 400, 0.3)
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
                d.click(1400, 540)
            time.sleep(1)

    # Scroll back
    d.swipe(960, 400, 960, 700, 0.3)
    time.sleep(1)

    d.screenshot("screenshots/3039_landscape_filled.png")
    print("\n   Screenshot: 3039_landscape_filled.png")

    # Save profile
    print("\n7. Saving profile...")
    apply = d(resourceId="moe.nb4a:id/action_apply")
    if apply.exists:
        apply.click()
    else:
        # Checkmark in landscape mode - top right
        d.click(1650, 117)
    time.sleep(3)

    d.screenshot("screenshots/3039_landscape_final.png")
    print("   Screenshot: 3039_landscape_final.png")

    print("\n" + "="*60)
    print("Profile Created on Device 3039 (Landscape Mode)")
    print("="*60)
    print("Server: 211.254.24.43")
    print("Port: 4020")
    print("Username: nicegolf")
    print("Password: 1234")
    print("="*60)

except Exception as e:
    print(f"\nError: {e}")
    import traceback
    traceback.print_exc()
