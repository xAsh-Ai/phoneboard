import uiautomator2 as u2
import time

device_id = "988919484344525849"
d = u2.connect(device_id)

print(f"Connected to device {device_id}")

try:
    # Update Server field
    print("\n1. Updating Server: 127.0.0.1 -> 211.254.24.43")
    server_field = d(text="服务器")
    server_field.click()
    time.sleep(1)

    edit_field = d(resourceId="android:id/edit")
    edit_field.clear_text()
    time.sleep(0.3)
    edit_field.set_text("211.254.24.43")
    time.sleep(0.5)
    d.click(856, 1002)  # Confirm
    time.sleep(1)
    print("   Server updated to 211.254.24.43")

    # Update Port field
    print("\n2. Updating Port: 2112 -> 4020")
    port_field = d(text="服务器端口")
    port_field.click()
    time.sleep(1)

    edit_field = d(resourceId="android:id/edit")
    edit_field.clear_text()
    time.sleep(0.3)
    edit_field.set_text("4020")
    time.sleep(0.5)
    d.click(856, 1002)  # Confirm
    time.sleep(1)
    print("   Port updated to 4020")

    # Username is already correct (nicegolf)
    print("\n3. Username: nicegolf (already correct)")

    # Scroll down to see password field
    print("\n4. Scrolling to password field...")
    d.swipe(540, 1200, 540, 800, 0.3)
    time.sleep(1)

    # Update Password field
    print("\n5. Setting Password to 1234")
    password_field = d(text="密码 (可选)")
    password_field.click()
    time.sleep(1)

    edit_field = d(resourceId="android:id/edit")
    edit_field.clear_text()
    time.sleep(0.3)
    edit_field.set_text("1234")
    time.sleep(0.5)
    d.click(856, 1002)  # Confirm
    time.sleep(1)
    print("   Password set to 1234")

    # Scroll back up
    d.swipe(540, 800, 540, 1200, 0.3)
    time.sleep(1)

    # Take screenshot before applying
    d.screenshot("screenshots/before_apply.png")
    print("\nScreenshot saved: screenshots/before_apply.png")

    # Click Apply button (checkmark at top right)
    print("\n6. Clicking Apply button...")
    apply_btn = d(resourceId="moe.nb4a:id/action_apply")
    if apply_btn.exists:
        apply_btn.click()
        time.sleep(2)
        print("   Applied changes")
    else:
        print("   Apply button not found, trying coordinates...")
        d.click(856, 182)  # Checkmark position
        time.sleep(2)

    # Take final screenshot
    d.screenshot("screenshots/final_main_screen.png")
    print("Screenshot saved: screenshots/final_main_screen.png")

    print("\n=== E2E Test Completed ===")
    print("Target configuration:")
    print("  Server: 211.254.24.43")
    print("  Port: 4020")
    print("  Username: nicegolf")
    print("  Password: 1234")
    print("  Protocol: SOCKS5")

except Exception as e:
    print(f"\nError: {e}")
    import traceback
    traceback.print_exc()
