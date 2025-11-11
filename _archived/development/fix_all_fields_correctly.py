import uiautomator2 as u2
import time

# Connect to device
device_id = "988919484344525849"
d = u2.connect(device_id)

print(f"Connected to device {device_id}")

try:
    # Fix Port field (currently shows "niceg", should be "4020")
    print("\n1. Fixing Port field...")
    d.click(540, 987)  # Port field
    time.sleep(1)

    edit_field = d(resourceId="android:id/edit")
    if edit_field.exists:
        edit_field.clear_text()
        time.sleep(0.3)
        edit_field.set_text("4020")
        time.sleep(0.5)
        d.click(856, 1002)  # Confirm
        print("   Port set to: 4020")
        time.sleep(1)

    # Fix Username field (currently shows "1234", should be "nicegolf")
    print("\n2. Fixing Username field...")
    d.click(540, 1185)  # Username field
    time.sleep(1)

    edit_field = d(resourceId="android:id/edit")
    if edit_field.exists:
        edit_field.clear_text()
        time.sleep(0.3)
        edit_field.set_text("nicegolf")
        time.sleep(0.5)
        d.click(856, 1002)  # Confirm
        print("   Username set to: nicegolf")
        time.sleep(1)

    # Scroll down to check password
    print("\n3. Scrolling down to check password...")
    d.swipe(540, 1200, 540, 800, 0.3)
    time.sleep(1)

    # Take screenshot
    d.screenshot("screenshots/fields_corrected.png")
    print("\nScreenshot saved: screenshots/fields_corrected.png")

    print("\nAll fields corrected!")

except Exception as e:
    print(f"Error: {e}")
    import traceback
    traceback.print_exc()
