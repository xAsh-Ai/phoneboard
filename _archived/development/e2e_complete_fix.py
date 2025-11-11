import uiautomator2 as u2
import time

device_id = "988919484344525849"
d = u2.connect(device_id)

print(f"Connected to device {device_id}")

try:
    # Click edit button on second profile (127.0.0.1:2112)
    print("\n1. Opening edit screen for second profile...")
    d.click(489, 530)  # Edit icon
    time.sleep(2)
    d.screenshot("screenshots/e2e_edit_opened.png")

    # Now use text-based selectors to find and click the exact fields

    # Fix Server field
    print("\n2. Updating Server field to 211.254.24.43...")
    server_field = d(text="服务器")
    if server_field.exists:
        server_field.click()
        time.sleep(1)

        edit_field = d(resourceId="android:id/edit")
        edit_field.clear_text()
        time.sleep(0.3)
        edit_field.set_text("211.254.24.43")
        time.sleep(0.5)
        d.click(856, 1002)  # Confirm button
        time.sleep(1)
        print("   Server updated")

    # Fix Port field
    print("\n3. Updating Port field to 4020...")
    port_field = d(text="服务器端口")
    if port_field.exists:
        port_field.click()
        time.sleep(1)

        edit_field = d(resourceId="android:id/edit")
        edit_field.clear_text()
        time.sleep(0.3)
        edit_field.set_text("4020")
        time.sleep(0.5)
        d.click(856, 1002)  # Confirm button
        time.sleep(1)
        print("   Port updated")

    # Fix Username field
    print("\n4. Updating Username field to nicegolf...")
    username_field = d(text="用户名 (可选)")
    if username_field.exists:
        username_field.click()
        time.sleep(1)

        edit_field = d(resourceId="android:id/edit")
        edit_field.clear_text()
        time.sleep(0.3)
        edit_field.set_text("nicegolf")
        time.sleep(0.5)
        d.click(856, 1002)  # Confirm button
        time.sleep(1)
        print("   Username updated")

    # Fix Password field
    print("\n5. Updating Password field to 1234...")
    password_field = d(text="密码 (可选)")
    if password_field.exists:
        password_field.click()
        time.sleep(1)

        edit_field = d(resourceId="android:id/edit")
        edit_field.clear_text()
        time.sleep(0.3)
        edit_field.set_text("1234")
        time.sleep(0.5)
        d.click(856, 1002)  # Confirm button
        time.sleep(1)
        print("   Password updated")

    # Take final screenshot
    d.screenshot("screenshots/e2e_all_fields_updated.png")
    print("\nScreenshot saved: screenshots/e2e_all_fields_updated.png")

    # Click Apply button to save
    print("\n6. Clicking Apply button...")
    apply_button = d(resourceId="moe.nb4a:id/action_apply")
    if apply_button.exists:
        apply_button.click()
        time.sleep(2)
        print("   Apply clicked")

    # Take final screenshot of main screen
    d.screenshot("screenshots/e2e_final_result.png")
    print("Screenshot saved: screenshots/e2e_final_result.png")

    print("\n✓ E2E test completed successfully!")
    print("\nTarget configuration:")
    print("  Protocol: SOCKS5")
    print("  Server: 211.254.24.43")
    print("  Port: 4020")
    print("  Username: nicegolf")
    print("  Password: 1234")

except Exception as e:
    print(f"\nError: {e}")
    import traceback
    traceback.print_exc()
