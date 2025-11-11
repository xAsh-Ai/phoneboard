import uiautomator2 as u2
import time

device_id = "988919484344525849"
d = u2.connect(device_id)

print(f"Connected to device {device_id}")

try:
    # Find all edit buttons by content-desc or resource-id
    # In NekoBox, edit buttons typically have resource-id "moe.nb4a:id/edit"
    edit_buttons = d(resourceId="moe.nb4a:id/edit")

    count = edit_buttons.count
    print(f"Found {count} edit buttons")

    if count >= 2:
        # Click the second one (index 1)
        print("Clicking second edit button...")
        edit_buttons[1].click()
        time.sleep(2)

        # Take screenshot
        d.screenshot("screenshots/second_profile_edit.png")
        print("Screenshot saved: screenshots/second_profile_edit.png")
    else:
        print(f"Only found {count} edit button(s), cannot access second profile")

except Exception as e:
    print(f"Error: {e}")
    import traceback
    traceback.print_exc()
