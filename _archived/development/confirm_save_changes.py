import uiautomator2 as u2
import time

# Connect to device
device_id = "988919484344525849"
d = u2.connect(device_id)

print(f"Connected to device {device_id}")

try:
    # Click "Yes" button to save changes
    # The "是" button is on the right side
    # Approximate coordinates based on dialog layout
    print("Clicking 'Yes' button to save changes...")
    d.click(628, 751)  # Right button position
    time.sleep(2)

    # Take screenshot of main screen after save
    d.screenshot("screenshots/main_screen_after_confirmed_save.png")
    print("Screenshot saved: screenshots/main_screen_after_confirmed_save.png")

    print("\nChanges saved! Profile should now be visible on main screen.")

except Exception as e:
    print(f"Error: {e}")
    import traceback
    traceback.print_exc()
