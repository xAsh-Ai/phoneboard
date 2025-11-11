import uiautomator2 as u2
import time

device_id = "988b19394652323039"  # Device ending in 3039
d = u2.connect(device_id)

print(f"Connected to device {device_id}")

try:
    # Launch NekoBox app
    print("\n1. Launching NekoBox app...")
    d.app_start("moe.nb4a")
    time.sleep(3)

    # Take screenshot of main screen
    d.screenshot("screenshots/3039_main_screen.png")
    print("Screenshot saved: screenshots/3039_main_screen.png")

    # Check if there are any profiles
    edit_btns = d(resourceId="moe.nb4a:id/edit")
    profile_count = edit_btns.count

    print(f"\n2. Found {profile_count} existing profile(s)")

    if profile_count > 0:
        # Click first edit button
        print("\n3. Opening first profile for editing...")
        edit_btns[0].click()
        time.sleep(2)

        # Take screenshot
        d.screenshot("screenshots/3039_edit_screen.png")
        print("Screenshot saved: screenshots/3039_edit_screen.png")

        # Update Server field
        print("\n4. Updating Server to 211.254.24.43...")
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
                d.click(856, 1002)  # Confirm button
                time.sleep(1)
                print("   Server updated")

        # Update Port field
        print("\n5. Updating Port to 4020...")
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
                print("   Port updated")

        # Update Username field
        print("\n6. Updating Username to nicegolf...")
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
                print("   Username updated")

        # Scroll down to password field
        print("\n7. Scrolling to password field...")
        d.swipe(540, 1200, 540, 800, 0.3)
        time.sleep(1)

        # Update Password field
        print("\n8. Setting Password to 1234...")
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

        # Take screenshot before applying
        d.screenshot("screenshots/3039_before_apply.png")
        print("\nScreenshot saved: screenshots/3039_before_apply.png")

        # Click Apply button
        print("\n9. Clicking Apply button...")
        apply_btn = d(resourceId="moe.nb4a:id/action_apply")
        if apply_btn.exists:
            apply_btn.click()
            time.sleep(2)
            print("   Applied changes")

        # Take final screenshot
        d.screenshot("screenshots/3039_final_result.png")
        print("Screenshot saved: screenshots/3039_final_result.png")

        print("\n=== E2E Test Completed for Device 3039 ===")
        print("Configuration:")
        print("  Server: 211.254.24.43")
        print("  Port: 4020")
        print("  Username: nicegolf")
        print("  Password: 1234")
        print("  Protocol: SOCKS5")

    else:
        print("\nNo profiles found. Need to create a new profile first.")

except Exception as e:
    print(f"\nError: {e}")
    import traceback
    traceback.print_exc()
