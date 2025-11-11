import xml.etree.ElementTree as ET

# UI dump 읽기
data = open('ui_dumps/nekobox_main_screen_check.xml', 'r', encoding='utf-8').read()
xml_start = data.find('<?xml')
if xml_start >= 0:
    data = data[xml_start:]

root = ET.fromstring(data)

print('=== ALL CLICKABLE ELEMENTS ===')
clickables = root.findall('.//node[@clickable="true"]')
for elem in clickables:
    rid = elem.get('resource-id', '')
    desc = elem.get('content-desc', '')
    text = elem.get('text', '')
    bounds = elem.get('bounds', '')
    cls = elem.get('class', '')

    if rid or desc or text:
        print(f'  {cls}')
        print(f'    resource-id: {rid}')
        print(f'    content-desc: {desc}')
        print(f'    text: {text}')
        print(f'    bounds: {bounds}')
        print()

print('\n=== ViewPager (group_pager) ===')
pager = root.find('.//node[@resource-id="moe.nb4a:id/group_pager"]')
if pager:
    print(f'  Found: {pager.get("bounds")}')
    print(f'  Children: {len(list(pager))}')
else:
    print('  Not found')

print('\n=== FAB (Connect) button ===')
fab = root.find('.//node[@resource-id="moe.nb4a:id/fab"]')
if fab:
    print(f'  content-desc: {fab.get("content-desc")}')
    print(f'  bounds: {fab.get("bounds")}')
    print(f'  enabled: {fab.get("enabled")}')
