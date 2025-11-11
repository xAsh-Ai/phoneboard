import uiautomator2 as u2
import time

# Connect to device
device_id = "988919484344525849"
d = u2.connect(device_id)

print(f"Connected to device {device_id}")

try:
    # Scroll down to see password field
    print("Scrolling down to see password field...")
    d.swipe(540, 1200, 540, 800, 0.3)
    time.sleep(1)

    # Take screenshot to see password field
    d.screenshot("screenshots/after_scroll_down.png")
    print("Screenshot saved: screenshots/after_scroll_down.png")

    # Look for password field - it should be visible now
    # From previous experience, password field might be labeled "密码" or similar
    # Let's try to find it and set it

    # Click on password field area (estimated from scrolled position)
    print("Clicking password field...")
    d.click(540, 1000)  # Approximate position after scroll
    time.sleep(1)

    # Check if dialog opened
    d.screenshot("screenshots/password_dialog_opened.png")
    print("Screenshot saved: screenshots/password_dialog_opened.png")

    # Find the EditText field
    edit_field = d(resourceId="android:id/edit")

    if edit_field.exists:
        print("Found password EditText field")

        # Clear and set password
        edit_field.clear_text()
        print("Cleared password field")
        time.sleep(0.3)

        edit_field.set_text("1234")
        print("Set password: 1234")
        time.sleep(0.5)

        # Click confirm button at exact coordinates
        d.click(856, 1002)
        print("Clicked confirm button at (856, 1002)")
        time.sleep(1)

        # Take screenshot
        d.screenshot("screenshots/after_password_update.png")
        print("Screenshot saved: screenshots/after_password_update.png")

        print("Password field update completed!")

    else:
        print("Password EditText field not found - may need to adjust click coordinates")
        print("Check password_dialog_opened.png to see what happened")

except Exception as e:
    print(f"Error: {e}")
    import traceback
    traceback.print_exc()
