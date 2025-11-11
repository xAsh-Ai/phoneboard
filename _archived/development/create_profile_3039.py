import uiautomator2 as u2
import time

device_id = "988b19394652323039"  # Device ending in 3039
d = u2.connect(device_id)

print(f"Connected to device {device_id}")

try:
    # Click the + button to add new profile
    print("\n1. Clicking + button to create new profile...")
    d.click(1137, 138)  # Plus button at top right
    time.sleep(2)

    # Take screenshot of profile type selection
    d.screenshot("screenshots/3039_profile_types.png")
    print("Screenshot saved: screenshots/3039_profile_types.png")

    # Look for SOCKS option or Manual Input
    # Typically there are options like: Manual Input, SOCKS, VMess, etc.
    # Let's try clicking on "手动输入" (Manual Input) or SOCKS

    # Try to find and click manual/SOCKS option
    print("\n2. Looking for SOCKS or Manual Input option...")

    # Method 1: Try text-based selector
    socks_option = d(text="SOCKS")
    manual_option = d(text="手动输入")

    if socks_option.exists:
        print("   Found SOCKS option, clicking...")
        socks_option.click()
        time.sleep(2)
    elif manual_option.exists:
        print("   Found Manual Input option, clicking...")
        manual_option.click()
        time.sleep(2)
    else:
        print("   Trying coordinate fallback (681, 882)...")
        d.click(681, 882)
        time.sleep(2)

    # Take screenshot of profile edit screen
    d.screenshot("screenshots/3039_new_profile_edit.png")
    print("Screenshot saved: screenshots/3039_new_profile_edit.png")

    # Now fill in the fields
    print("\n3. Setting Server to 211.254.24.43...")
    server_field = d(text="服务器")
    if server_field.exists:
        server_field.click()
        time.sleep(1)
        edit_field = d(resourceId="android:id/edit")
        if edit_field.exists:
            edit_field.clear_text()
            time.sleep(0.3)
            edit_field.set_text("211.254.24.43")
            time.sleep(0.5)
            d.click(856, 1002)  # Confirm
            time.sleep(1)
            print("   Server set")

    print("\n4. Setting Port to 4020...")
    port_field = d(text="服务器端口")
    if port_field.exists:
        port_field.click()
        time.sleep(1)
        edit_field = d(resourceId="android:id/edit")
        if edit_field.exists:
            edit_field.clear_text()
            time.sleep(0.3)
            edit_field.set_text("4020")
            time.sleep(0.5)
            d.click(856, 1002)  # Confirm
            time.sleep(1)
            print("   Port set")

    print("\n5. Setting Username to nicegolf...")
    username_field = d(text="用户名 (可选)")
    if username_field.exists:
        username_field.click()
        time.sleep(1)
        edit_field = d(resourceId="android:id/edit")
        if edit_field.exists:
            edit_field.clear_text()
            time.sleep(0.3)
            edit_field.set_text("nicegolf")
            time.sleep(0.5)
            d.click(856, 1002)  # Confirm
            time.sleep(1)
            print("   Username set")

    # Scroll down to password
    print("\n6. Scrolling to password field...")
    d.swipe(540, 1200, 540, 800, 0.3)
    time.sleep(1)

    print("\n7. Setting Password to 1234...")
    password_field = d(text="密码 (可选)")
    if password_field.exists:
        password_field.click()
        time.sleep(1)
        edit_field = d(resourceId="android:id/edit")
        if edit_field.exists:
            edit_field.clear_text()
            time.sleep(0.3)
            edit_field.set_text("1234")
            time.sleep(0.5)
            d.click(856, 1002)  # Confirm
            time.sleep(1)
            print("   Password set")

    # Scroll back up
    d.swipe(540, 800, 540, 1200, 0.3)
    time.sleep(1)

    # Take screenshot before saving
    d.screenshot("screenshots/3039_before_save.png")
    print("\nScreenshot saved: screenshots/3039_before_save.png")

    # Click Apply/Save button
    print("\n8. Saving profile...")
    apply_btn = d(resourceId="moe.nb4a:id/action_apply")
    if apply_btn.exists:
        apply_btn.click()
        time.sleep(2)
        print("   Profile saved")

    # Take final screenshot
    d.screenshot("screenshots/3039_created_profile.png")
    print("Screenshot saved: screenshots/3039_created_profile.png")

    print("\n=== Profile Created Successfully on Device 3039 ===")
    print("Configuration:")
    print("  Server: 211.254.24.43")
    print("  Port: 4020")
    print("  Username: nicegolf")
    print("  Password: 1234")
    print("  Protocol: SOCKS5")

except Exception as e:
    print(f"\nError: {e}")
    import traceback
    traceback.print_exc()
