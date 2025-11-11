import json

data = json.load(open('ui_dumps/nekobox_comparison/analysis_result.json', 'r', encoding='utf-8'))

print('Pattern 1 (4 devices, Chinese):')
p1 = data['patterns'][0]
print(f'  Devices: {p1["devices"]}')
print(f'  Icons: {len(p1["icon_layout"])}')
for icon in p1['icon_layout']:
    print(f'    - {icon["resource_id"]} : {icon["content_desc"]}')

print('\nPattern 2 (1 device, Korean - 4545):')
p2 = data['patterns'][1]
print(f'  Devices: {p2["devices"]}')
print(f'  Icons: {len(p2["icon_layout"])}')
for icon in p2['icon_layout']:
    print(f'    - {icon["resource_id"]} : {icon["content_desc"]}')

print('\n=== KEY DIFFERENCE ===')
print(f'Pattern 1 has: action_misc + "More options" button')
print(f'Pattern 2 has: action_add + action_misc buttons')
print(f'\nDevice 4545 (Pattern 2) has an EXTRA "Add Profile" button!')
