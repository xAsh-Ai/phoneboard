import xml.etree.ElementTree as ET
import sys
import io

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

tree = ET.parse('debug_02_add_config.xml')
root = tree.getroot()

print('=== 添加服务器配置 메뉴에서 찾은 항목들 ===\n')

for node in root.iter('node'):
    text = node.get('text', '')
    if text:  # 모든 텍스트 표시
        bounds = node.get('bounds', '')
        clickable = node.get('clickable', 'false')

        print(f'텍스트: {text}')
        print(f'Clickable: {clickable}')
        print(f'Bounds: {bounds}')

        if bounds:
            parts = bounds.replace('][', ',').replace('[', '').replace(']', '').split(',')
            x1, y1, x2, y2 = map(int, parts)
            center_x = (x1 + x2) // 2
            center_y = (y1 + y2) // 2
            print(f'중심 좌표: ({center_x}, {center_y})')
        print()
