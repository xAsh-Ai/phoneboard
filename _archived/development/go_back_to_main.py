import uiautomator2 as u2
import time

# Connect to device
device_id = "988919484344525849"
d = u2.connect(device_id)

print(f"Connected to device {device_id}")

try:
    # Press back button to go to main screen
    print("Pressing back button...")
    d.press("back")
    time.sleep(2)

    # Take screenshot of main screen
    d.screenshot("screenshots/main_screen_final.png")
    print("Screenshot saved: screenshots/main_screen_final.png")

    print("\nReturned to main screen!")

except Exception as e:
    print(f"Error: {e}")
    import traceback
    traceback.print_exc()
