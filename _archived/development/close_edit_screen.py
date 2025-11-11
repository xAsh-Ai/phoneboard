import uiautomator2 as u2
import time

# Connect to device
device_id = "988919484344525849"
d = u2.connect(device_id)

print(f"Connected to device {device_id}")

try:
    # Click X button at top left to close edit screen
    # From the screenshot, X is at top left corner
    print("Clicking X button to close edit screen...")
    d.click(74, 138)
    time.sleep(2)

    # Take screenshot of main screen
    d.screenshot("screenshots/main_profile_list.png")
    print("Screenshot saved: screenshots/main_profile_list.png")

    print("\nClosed edit screen, should be on main profile list now.")

except Exception as e:
    print(f"Error: {e}")
    import traceback
    traceback.print_exc()
