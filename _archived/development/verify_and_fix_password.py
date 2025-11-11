import uiautomator2 as u2
import time

# Connect to device
device_id = "988919484344525849"
d = u2.connect(device_id)

print(f"Connected to device {device_id}")

try:
    # Click on password field
    print("Clicking password field...")
    d.click(540, 935)  # Password field position
    time.sleep(1)

    # Take screenshot of dialog
    d.screenshot("screenshots/password_dialog_check.png")
    print("Screenshot saved: screenshots/password_dialog_check.png")

    # Find the EditText field
    edit_field = d(resourceId="android:id/edit")

    if edit_field.exists:
        print("Found password EditText field")

        # Clear and set correct password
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

        # Take screenshot after update
        d.screenshot("screenshots/password_set_to_1234.png")
        print("Screenshot saved: screenshots/password_set_to_1234.png")

        print("\nPassword updated to 1234!")

    else:
        print("Password EditText field not found")

except Exception as e:
    print(f"Error: {e}")
    import traceback
    traceback.print_exc()
