import uiautomator2 as u2
import time

# Connect to device
device_id = "988919484344525849"
d = u2.connect(device_id)

print(f"Connected to device {device_id}")

try:
    # Click on port field to open dialog
    # From edit_fields.xml: Port field bounds [0,1269][1080,1537] -> center (540, 1403)
    print("Clicking port field...")
    d.click(540, 1403)
    time.sleep(1)

    # Find the EditText field
    edit_field = d(resourceId="android:id/edit")

    if edit_field.exists:
        print("Found port EditText field")

        # Clear and set new port
        edit_field.clear_text()
        print("Cleared port field")
        time.sleep(0.3)

        edit_field.set_text("4020")
        print("Set port: 4020")
        time.sleep(0.5)

        # Click confirm button at exact coordinates
        d.click(856, 1002)
        print("Clicked confirm button at (856, 1002)")
        time.sleep(1)

        # Take screenshot
        d.screenshot("screenshots/after_port_update.png")
        print("Screenshot saved: screenshots/after_port_update.png")

        print("Port field update completed!")

    else:
        print("Port EditText field not found")

except Exception as e:
    print(f"Error: {e}")
    import traceback
    traceback.print_exc()
