import uiautomator2 as u2
import time

# Connect to device
device_id = "988919484344525849"
d = u2.connect(device_id)

print(f"Connected to device {device_id}")

try:
    # Scroll up to see all fields
    print("Scrolling up to top...")
    d.swipe(540, 600, 540, 1200, 0.3)
    time.sleep(1)

    # Take screenshot
    d.screenshot("screenshots/all_fields_view.png")
    print("Screenshot saved: screenshots/all_fields_view.png")

    print("\nNow I can see all fields. Let me fix them one by one:")
    print("Target values:")
    print("- Protocol: SOCKS5")
    print("- Server: 211.254.24.43")
    print("- Port: 4020")
    print("- Username: nicegolf")
    print("- Password: 1234")

except Exception as e:
    print(f"Error: {e}")
    import traceback
    traceback.print_exc()
