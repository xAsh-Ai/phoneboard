import uiautomator2 as u2
import time

# Connect to device
device_id = "988919484344525849"
d = u2.connect(device_id)

print(f"Connected to device {device_id}")

try:
    # Click X button to discard changes
    print("Clicking X button to discard changes...")
    d.click(74, 182)  # X button at top left (bounds [0,84][196,280])
    time.sleep(2)

    # There will be a "discard changes?" dialog
    d.screenshot("screenshots/discard_dialog.png")
    print("Screenshot saved: screenshots/discard_dialog.png")

    # Click "No" to discard changes (否)
    print("Clicking 'No' to discard changes...")
    d.click(435, 751)  # Middle button
    time.sleep(2)

    # Now we should be back at main screen
    d.screenshot("screenshots/back_to_main.png")
    print("Screenshot saved: screenshots/back_to_main.png")

    print("\nDiscarded corrupted changes, back to main screen.")

except Exception as e:
    print(f"Error: {e}")
    import traceback
    traceback.print_exc()
