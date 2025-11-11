import uiautomator2 as u2
import time

device_id = "988919484344525849"
d = u2.connect(device_id)

print(f"Connected to device {device_id}")

try:
    # Click edit button on second profile
    print("Opening second profile for verification...")
    d.click(489, 530)  # Edit icon on second profile
    time.sleep(2)

    # Take screenshot of current values
    d.screenshot("screenshots/verify_current_values.png")
    print("Screenshot saved: screenshots/verify_current_values.png")

    # Scroll down to see all fields
    d.swipe(540, 1200, 540, 600, 0.3)
    time.sleep(1)

    # Take another screenshot
    d.screenshot("screenshots/verify_all_fields.png")
    print("Screenshot saved: screenshots/verify_all_fields.png")

    print("\nPlease check the screenshots to see current saved values.")

except Exception as e:
    print(f"Error: {e}")
    import traceback
    traceback.print_exc()
