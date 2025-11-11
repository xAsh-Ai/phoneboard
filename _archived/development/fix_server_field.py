import uiautomator2 as u2
import time

# Connect to device
device_id = "988919484344525849"
d = u2.connect(device_id)

print(f"Connected to device {device_id}")

# The dialog should already be open with the EditText field
# Find the EditText field and clear it properly
try:
    # Find EditText by resource-id
    edit_field = d(resourceId="android:id/edit")

    if edit_field.exists:
        print("Found EditText field")

        # Clear the field properly using uiautomator2
        edit_field.clear_text()
        print("Cleared text")

        time.sleep(0.5)

        # Set new text
        edit_field.set_text("211.254.24.43")
        print("Set new text: 211.254.24.43")

        time.sleep(0.5)

        # Click confirm button using exact coordinates we found
        # Confirm button bounds: [744,918][968,1086] -> center (856, 1002)
        d.click(856, 1002)
        print("Clicked confirm button at (856, 1002)")

        time.sleep(1)

        # Take screenshot to verify
        d.screenshot("screenshots/after_confirm_click.png")
        print("Screenshot saved: screenshots/after_confirm_click.png")

        print("\n✓ Server field update completed!")

    else:
        print("✗ EditText field not found")

except Exception as e:
    print(f"✗ Error: {e}")
    import traceback
    traceback.print_exc()
