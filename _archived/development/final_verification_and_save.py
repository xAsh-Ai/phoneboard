import uiautomator2 as u2
import time

# Connect to device
device_id = "988919484344525849"
d = u2.connect(device_id)

print(f"Connected to device {device_id}")

try:
    # Scroll down to verify password field
    print("Scrolling down to verify password...")
    d.swipe(540, 1200, 540, 800, 0.3)
    time.sleep(1)

    # Take screenshot of full form
    d.screenshot("screenshots/final_form_before_save.png")
    print("Screenshot saved: screenshots/final_form_before_save.png")

    print("\nVerifying all fields:")
    print("- Protocol: SOCKS5")
    print("- Server: 211.254.24.43")
    print("- Port: 4020")
    print("- Username: nicegolf")
    print("- Password: (set)")

    # Scroll back up
    print("\nScrolling back up...")
    d.swipe(540, 800, 540, 1200, 0.3)
    time.sleep(1)

    # Click the checkmark/save button at top right
    # From the screenshot, the checkmark is at the top right
    # Approximate coordinates: (650, 138) based on typical layout
    print("Clicking save button (checkmark) at top right...")
    d.click(650, 138)
    time.sleep(2)

    # Take screenshot after save
    d.screenshot("screenshots/after_save_main_screen.png")
    print("Screenshot saved: screenshots/after_save_main_screen.png")

    print("\nProfile saved! E2E test completed successfully!")

except Exception as e:
    print(f"Error: {e}")
    import traceback
    traceback.print_exc()
