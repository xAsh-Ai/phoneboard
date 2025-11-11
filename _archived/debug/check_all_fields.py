import uiautomator2 as u2
import time

device_id = "988919484344525849"
d = u2.connect(device_id)

print(f"Connected to device {device_id}")

try:
    # Scroll down to see more fields
    print("Scrolling down to see all fields...")
    d.swipe(876, 800, 876, 400, 0.3)  # Swipe up to scroll down
    time.sleep(1)

    # Take screenshot
    d.screenshot("screenshots/all_fields_scrolled.png")
    print("Screenshot saved: screenshots/all_fields_scrolled.png")

    # Get full UI dump
    xml_content = d.dump_hierarchy()
    with open("blueprint/all_fields.xml", "w", encoding="utf-8") as f:
        f.write(xml_content)
    print("UI dump saved: blueprint/all_fields.xml")

    # Parse and list all field labels
    import xml.etree.ElementTree as ET
    root = ET.fromstring(xml_content)

    print("\nAll field labels found:")
    for node in root.iter():
        resource_id = node.get("resource-id", "")
        text = node.get("text", "")

        if resource_id == "android:id/title" and text:
            # Also try to get the summary value
            print(f"  {text}")

except Exception as e:
    print(f"Error: {e}")
    import traceback
    traceback.print_exc()
