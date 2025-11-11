import uiautomator2 as u2
import time

device_id = "988919484344525849"
d = u2.connect(device_id)

print(f"Connected to device {device_id}")

try:
    # Launch NekoBox app
    print("Launching NekoBox app...")
    d.app_start("moe.nb4a")
    time.sleep(3)

    # Take screenshot
    d.screenshot("screenshots/nekobox_korean_main.png")
    print("Screenshot saved: screenshots/nekobox_korean_main.png")

    # Click edit button on the first profile
    print("\nLooking for edit button...")
    edit_btns = d(resourceId="moe.nb4a:id/edit")

    if edit_btns.count > 0:
        print(f"Found {edit_btns.count} edit button(s)")

        # Click first edit button
        edit_btns[0].click()
        time.sleep(2)

        # Take screenshot of edit screen
        d.screenshot("screenshots/korean_edit_fields.png")
        print("Screenshot saved: screenshots/korean_edit_fields.png")

        # Get UI dump
        xml_content = d.dump_hierarchy()
        with open("blueprint/korean_fields.xml", "w", encoding="utf-8") as f:
            f.write(xml_content)
        print("UI dump saved: blueprint/korean_fields.xml")

        # Parse and extract Korean field names
        import xml.etree.ElementTree as ET
        root = ET.fromstring(xml_content)

        print("\n=== Korean Field Labels ===")
        field_labels = []
        for node in root.iter():
            resource_id = node.get("resource-id", "")
            text = node.get("text", "")

            if resource_id == "android:id/title" and text:
                field_labels.append(text)
                # Also get the value (summary)
                summary = ""
                # Look for summary sibling
                parent_node = None
                for potential_parent in root.iter():
                    for child in potential_parent:
                        if child == node:
                            parent_node = potential_parent
                            break

                if parent_node is not None:
                    for sibling in parent_node:
                        if sibling.get("resource-id") == "android:id/summary":
                            summary = sibling.get("text", "")
                            break

                print(f"{text}: {summary}")

        print(f"\nTotal fields found: {len(field_labels)}")

    else:
        print("No edit buttons found")

except Exception as e:
    print(f"Error: {e}")
    import traceback
    traceback.print_exc()
