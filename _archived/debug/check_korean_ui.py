import uiautomator2 as u2
import time

device_id = "988919484344525849"
d = u2.connect(device_id)

print(f"Connected to device {device_id}")

try:
    # Take current screenshot
    d.screenshot("screenshots/korean_main_screen.png")
    print("Screenshot saved: screenshots/korean_main_screen.png")

    # Click edit button on the profile
    print("\nClicking edit button...")
    edit_btn = d(resourceId="moe.nb4a:id/edit")
    if edit_btn.exists:
        edit_btn[0].click()  # Click first (and only) edit button
        time.sleep(2)

        # Take screenshot of edit screen
        d.screenshot("screenshots/korean_edit_screen.png")
        print("Screenshot saved: screenshots/korean_edit_screen.png")

        # Get UI hierarchy to see Korean field labels
        xml_content = d.dump_hierarchy()

        # Save to file
        with open("blueprint/korean_ui.xml", "w", encoding="utf-8") as f:
            f.write(xml_content)
        print("UI dump saved: blueprint/korean_ui.xml")

        # Parse and find Korean labels
        import xml.etree.ElementTree as ET
        root = ET.fromstring(xml_content)

        print("\nKorean field labels found:")
        for node in root.iter():
            text = node.get("text", "")
            resource_id = node.get("resource-id", "")

            # Look for title fields (these are the labels)
            if resource_id == "android:id/title" and text:
                summary_sibling = None
                # Try to find the value (summary) next to it
                parent = None
                # This is simplified - in production would traverse properly
                print(f"  - {text}")
    else:
        print("Edit button not found")

except Exception as e:
    print(f"Error: {e}")
    import traceback
    traceback.print_exc()
