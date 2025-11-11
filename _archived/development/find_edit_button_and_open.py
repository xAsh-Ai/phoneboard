import uiautomator2 as u2
import time
import xml.etree.ElementTree as ET

device_id = "988919484344525849"
d = u2.connect(device_id)

print(f"Connected to device {device_id}")

try:
    # Get UI hierarchy
    xml_content = d.dump_hierarchy()
    root = ET.fromstring(xml_content)

    print("\nLooking for edit buttons on profile items...")

    # Find all nodes with content-desc="编辑" (Edit) or similar
    edit_buttons = []
    for node in root.iter():
        content_desc = node.get("content-desc", "")
        resource_id = node.get("resource-id", "")
        clickable = node.get("clickable", "")

        if "编辑" in content_desc or "edit" in resource_id.lower():
            bounds = node.get("bounds", "")
            print(f"Found: {content_desc or resource_id}")
            print(f"  Bounds: {bounds}")
            print(f"  Clickable: {clickable}")

            if bounds:
                # Parse bounds [x1,y1][x2,y2]
                import re
                match = re.findall(r'\[(\d+),(\d+)\]', bounds)
                if len(match) == 2:
                    x1, y1 = map(int, match[0])
                    x2, y2 = map(int, match[1])
                    center_x = (x1 + x2) // 2
                    center_y = (y1 + y2) // 2
                    edit_buttons.append((center_x, center_y, bounds))

    if len(edit_buttons) >= 2:
        print(f"\nFound {len(edit_buttons)} edit buttons")
        print(f"Second edit button (for 127.0.0.1:2112): ({edit_buttons[1][0]}, {edit_buttons[1][1]})")

        # Click the second edit button
        print("\nClicking second profile edit button...")
        d.click(edit_buttons[1][0], edit_buttons[1][1])
        time.sleep(2)

        # Take screenshot
        d.screenshot("screenshots/edit_screen_opened.png")
        print("Screenshot saved: screenshots/edit_screen_opened.png")
    else:
        print(f"\nOnly found {len(edit_buttons)} edit buttons, need at least 2")
        print("Trying alternative method...")

        # Alternative: look for all clickable ImageViews in profile cards
        profile_items = []
        for node in root.iter():
            text = node.get("text", "")
            if "127.0.0.1:2112" in text:
                print(f"Found second profile text: {text}")
                # Look for sibling ImageView elements
                parent = node
                # This is a simplified search - in real code would traverse tree properly

except Exception as e:
    print(f"Error: {e}")
    import traceback
    traceback.print_exc()
