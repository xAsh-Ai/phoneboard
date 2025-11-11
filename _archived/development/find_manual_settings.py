import xml.etree.ElementTree as ET

data = open('ui_dumps/step_by_step/02_after_add_profile.xml', 'r', encoding='utf-8').read()
root = ET.fromstring(data)

# Find Manual Settings TextView
manual = root.find('.//node[@text="Manual Settings"]')
if manual:
    print(f'TextView "Manual Settings":')
    print(f'  bounds: {manual.get("bounds")}')
    print(f'  resource-id: {manual.get("resource-id")}')

# Find its clickable parent LinearLayout
for ll in root.findall('.//node[@class="android.widget.LinearLayout"][@clickable="true"]'):
    # Check if this LinearLayout contains Manual Settings text
    texts = [child.get('text', '') for child in ll.iter()]
    if 'Manual Settings' in texts:
        print(f'\nClickable parent LinearLayout:')
        print(f'  bounds: {ll.get("bounds")}')

        # Calculate center
        import re
        bounds = ll.get('bounds', '')
        match = re.match(r'\[(\d+),(\d+)\]\[(\d+),(\d+)\]', bounds)
        if match:
            x1, y1, x2, y2 = map(int, match.groups())
            center_x = (x1 + x2) // 2
            center_y = (y1 + y2) // 2
            print(f'  center: ({center_x}, {center_y})')
