import uiautomator2 as u2
import time
import xml.etree.ElementTree as ET

# Connect to device
device_id = "988919484344525849"
d = u2.connect(device_id)

print(f"Connected to device {device_id}")

try:
    # Get current UI hierarchy
    print("\nGetting UI hierarchy...")
    xml_content = d.dump_hierarchy()

    # Save to file for inspection
    with open("blueprint/current_ui_state.xml", "w", encoding="utf-8") as f:
        f.write(xml_content)
    print("UI dump saved to: blueprint/current_ui_state.xml")

    # Parse the XML to find field positions
    root = ET.fromstring(xml_content)

    print("\nLooking for field labels:")

    # Find all text nodes
    for node in root.iter():
        text = node.get("text", "")
        resource_id = node.get("resource-id", "")

        if "服务器" in text and "端口" not in text:
            print(f"  Server field label: {text}")
            bounds = node.get("bounds", "")
            print(f"    Bounds: {bounds}")
        elif "服务器端口" in text:
            print(f"  Port field label: {text}")
            bounds = node.get("bounds", "")
            print(f"    Bounds: {bounds}")
        elif "用户名" in text:
            print(f"  Username field label: {text}")
            bounds = node.get("bounds", "")
            print(f"    Bounds: {bounds}")
        elif "密码" in text:
            print(f"  Password field label: {text}")
            bounds = node.get("bounds", "")
            print(f"    Bounds: {bounds}")

    print("\nNow I need to click BACK and start fresh with correct field identification.")

except Exception as e:
    print(f"Error: {e}")
    import traceback
    traceback.print_exc()
