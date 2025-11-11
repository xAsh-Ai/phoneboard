import xml.etree.ElementTree as ET

data = open('ui_dumps/step_by_step/02_after_add_profile.xml', 'r', encoding='utf-8').read()
xml_start = data.find('<?xml')
if xml_start >= 0:
    data = data[xml_start:]

root = ET.fromstring(data)

print('=== ALL TextViews ===')
textviews = root.findall('.//node[@class="android.widget.TextView"]')
for tv in textviews:
    text = tv.get('text', '')
    if text:
        print(f'  - {text}')

print('\n=== ALL CLICKABLE ===')
clickables = root.findall('.//node[@clickable="true"]')
for elem in clickables:
    rid = elem.get('resource-id', '')
    desc = elem.get('content-desc', '')
    text = elem.get('text', '')
    if text or desc or 'action' in rid or 'button' in rid.lower():
        print(f'  {elem.get("class")}')
        print(f'    text: {text}')
        print(f'    desc: {desc}')
        print(f'    rid: {rid}')
        print(f'    bounds: {elem.get("bounds")}')
        print()
