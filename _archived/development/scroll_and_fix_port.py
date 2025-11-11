import uiautomator2 as u2
import time

# Connect to device
device_id = "988919484344525849"
d = u2.connect(device_id)

print(f"Connected to device {device_id}")

try:
    # Scroll up to see port field
    print("Scrolling up to see port field...")
    d.swipe(540, 800, 540, 1200, 0.3)
    time.sleep(1)

    # Take screenshot
    d.screenshot("screenshots/after_scroll_up.png")
    print("Screenshot saved: screenshots/after_scroll_up.png")

    # Click on port field
    # From edit_fields.xml: Port field bounds [0,1269][1080,1537] -> center (540, 1403)
    print("Clicking port field...")
    d.click(540, 1403)
    time.sleep(1)

    # Find the EditText field
    edit_field = d(resourceId="android:id/edit")

    if edit_field.exists:
        print("Found port EditText field")

        # Clear and set correct port
        edit_field.clear_text()
        print("Cleared port field")
        time.sleep(0.3)

        edit_field.set_text("4020")
        print("Set port: 4020")
        time.sleep(0.5)

        # Click confirm button
        d.click(856, 1002)
        print("Clicked confirm button at (856, 1002)")
        time.sleep(1)

        # Take screenshot
        d.screenshot("screenshots/port_fixed_again.png")
        print("Screenshot saved: screenshots/port_fixed_again.png")

        print("Port field fixed!")

    else:
        print("Port EditText field not found")

except Exception as e:
    print(f"Error: {e}")
    import traceback
    traceback.print_exc()
