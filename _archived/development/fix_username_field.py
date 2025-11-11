import uiautomator2 as u2
import time

# Connect to device
device_id = "988919484344525849"
d = u2.connect(device_id)

print(f"Connected to device {device_id}")

try:
    # Click on username field (showing "1234" incorrectly)
    print("Clicking username field...")
    d.click(540, 735)  # Username field position
    time.sleep(1)

    # Find the EditText field
    edit_field = d(resourceId="android:id/edit")

    if edit_field.exists:
        print("Found username EditText field")

        # Clear and set correct username
        edit_field.clear_text()
        print("Cleared username field")
        time.sleep(0.3)

        edit_field.set_text("nicegolf")
        print("Set username: nicegolf")
        time.sleep(0.5)

        # Click confirm button
        d.click(856, 1002)
        print("Clicked confirm button at (856, 1002)")
        time.sleep(1)

        # Take screenshot
        d.screenshot("screenshots/username_fixed.png")
        print("Screenshot saved: screenshots/username_fixed.png")

        print("\nUsername fixed to nicegolf!")

    else:
        print("Username EditText field not found")

except Exception as e:
    print(f"Error: {e}")
    import traceback
    traceback.print_exc()
