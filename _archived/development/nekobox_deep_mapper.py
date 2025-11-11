#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
NekoBox Deep Mapper - Complete UI Blueprint Generator
Creates comprehensive documentation for LLM automation
"""

import subprocess
import time
import xml.etree.ElementTree as ET
import json
from pathlib import Path
import re
import sys

# Fix Windows console encoding
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stderr.reconfigure(encoding='utf-8')

DEVICE_ID = "988919484344525849"
ADB_PATH = r"C:\Program Files\Laixi\tools\platform-tools\adb.exe"

def safe_print(msg):
    """Safe print that handles encoding issues"""
    try:
        print(msg)
    except UnicodeEncodeError:
        # Fallback to ASCII
        print(msg.encode('ascii', 'replace').decode('ascii'))

class NekoBoxMapper:
    def __init__(self):
        self.blueprint = {
            "device_id": DEVICE_ID,
            "resolution": None,
            "screens": {},
            "interactions": {},
            "text_input_mechanisms": {},
            "navigation_patterns": {}
        }

    def adb(self, *args):
        """Execute ADB command"""
        cmd = [ADB_PATH, "-s", DEVICE_ID] + list(args)
        result = subprocess.run(cmd, capture_output=True, text=True)
        return result.stdout.strip()

    def shell(self, cmd):
        """Execute ADB shell command"""
        return self.adb("shell", cmd)

    def tap(self, x, y, description=""):
        """Tap at coordinates"""
        self.shell(f"input tap {x} {y}")
        print(f"[TAP] ({x}, {y}) - {description}")
        time.sleep(0.5)

    def dump_ui(self, name="ui"):
        """Dump UI and pull to local"""
        remote = f"/sdcard/{name}.xml"
        local = f"blueprint/{name}.xml"

        Path("blueprint").mkdir(exist_ok=True)

        self.shell(f"uiautomator dump {remote}")
        time.sleep(0.3)
        self.adb("pull", remote, local)

        print(f"[DUMP] {local}")
        return local

    def screenshot(self, name="screen"):
        """Take screenshot"""
        remote = f"/sdcard/{name}.png"
        local = f"blueprint/{name}.png"

        Path("blueprint").mkdir(exist_ok=True)

        self.shell(f"screencap {remote}")
        time.sleep(0.3)
        self.adb("pull", remote, local)

        print(f"[SCREENSHOT] {local}")
        return local

    def parse_bounds(self, bounds_str):
        """Parse bounds and return center + dimensions"""
        match = re.findall(r'\[(\d+),(\d+)\]', bounds_str)
        if len(match) == 2:
            x1, y1 = int(match[0][0]), int(match[0][1])
            x2, y2 = int(match[1][0]), int(match[1][1])
            return {
                "bounds": bounds_str,
                "center": {
                    "x": (x1 + x2) // 2,
                    "y": (y1 + y2) // 2
                },
                "top_left": {"x": x1, "y": y1},
                "bottom_right": {"x": x2, "y": y2},
                "width": x2 - x1,
                "height": y2 - y1
            }
        return None

    def parse_ui_dump(self, xml_path):
        """Parse UI dump into structured data"""
        tree = ET.parse(xml_path)
        root = tree.getroot()

        elements = []
        for node in root.iter('node'):
            elem = {
                'class': node.get('class', ''),
                'text': node.get('text', ''),
                'resource-id': node.get('resource-id', ''),
                'content-desc': node.get('content-desc', ''),
                'bounds': node.get('bounds', ''),
                'clickable': node.get('clickable') == 'true',
                'enabled': node.get('enabled') == 'true',
                'focused': node.get('focused') == 'true',
                'scrollable': node.get('scrollable') == 'true',
                'long-clickable': node.get('long-clickable') == 'true',
                'password': node.get('password') == 'true',
            }

            # Add parsed bounds
            bounds_data = self.parse_bounds(elem['bounds'])
            if bounds_data:
                elem.update(bounds_data)

            elements.append(elem)

        return elements

    def map_main_screen(self):
        """Map main screen completely"""
        print("\n" + "="*60)
        print("MAPPING MAIN SCREEN")
        print("="*60)

        # Launch app
        self.shell("am start -n moe.nb4a/io.nekohasekai.sagernet.ui.MainActivity")
        time.sleep(2)

        # Capture
        ui_dump = self.dump_ui("main_screen")
        screenshot = self.screenshot("main_screen")

        elements = self.parse_ui_dump(ui_dump)

        # Categorize elements
        clickable_elements = [e for e in elements if e['clickable']]
        buttons = [e for e in clickable_elements if 'Button' in e['class'] or 'ImageButton' in e['class']]
        cards = [e for e in clickable_elements if 'Card' in e['class']]

        self.blueprint['screens']['main'] = {
            "screenshot": screenshot,
            "ui_dump": ui_dump,
            "total_elements": len(elements),
            "clickable_elements": len(clickable_elements),
            "elements": {
                "toolbar": self._extract_toolbar(elements),
                "profile_cards": self._extract_profile_cards(elements),
                "fab": self._extract_fab(elements),
                "navigation": self._extract_navigation(elements)
            }
        }

        print(f"\nFound:")
        print(f"  - Total elements: {len(elements)}")
        print(f"  - Clickable: {len(clickable_elements)}")
        print(f"  - Buttons: {len(buttons)}")
        print(f"  - Cards: {len(cards)}")

        return self.blueprint['screens']['main']

    def _extract_toolbar(self, elements):
        """Extract toolbar elements"""
        toolbar_elements = []

        for elem in elements:
            if 'moe.nb4a:id/toolbar' in elem['resource-id'] or \
               'moe.nb4a:id/action_' in elem['resource-id']:
                toolbar_elements.append({
                    "resource_id": elem['resource-id'],
                    "content_desc": elem['content-desc'],
                    "text": elem['text'],
                    "center": elem.get('center'),
                    "clickable": elem['clickable'],
                    "class": elem['class']
                })

        return toolbar_elements

    def _extract_profile_cards(self, elements):
        """Extract profile card elements"""
        cards = []

        for elem in elements:
            if elem['resource-id'] == 'moe.nb4a:id/profile_name':
                # Find parent card and related elements
                card_data = {
                    "profile_name": elem['text'],
                    "name_coords": elem.get('center'),
                    "edit_icon": None,
                    "share_icon": None,
                    "delete_icon": None
                }
                cards.append(card_data)

        # Find action icons
        for elem in elements:
            if elem['resource-id'] == 'moe.nb4a:id/edit':
                if cards:
                    cards[-1]['edit_icon'] = {
                        "coords": elem.get('center'),
                        "bounds": elem['bounds']
                    }
            elif elem['resource-id'] == 'moe.nb4a:id/share':
                if cards:
                    cards[-1]['share_icon'] = {
                        "coords": elem.get('center'),
                        "bounds": elem['bounds']
                    }
            elif elem['resource-id'] == 'moe.nb4a:id/remove':
                if cards:
                    cards[-1]['delete_icon'] = {
                        "coords": elem.get('center'),
                        "bounds": elem['bounds']
                    }

        return cards

    def _extract_fab(self, elements):
        """Extract FAB (Floating Action Button)"""
        for elem in elements:
            if elem['resource-id'] == 'moe.nb4a:id/fab':
                return {
                    "content_desc": elem['content-desc'],
                    "coords": elem.get('center'),
                    "bounds": elem['bounds'],
                    "clickable": elem['clickable']
                }
        return None

    def _extract_navigation(self, elements):
        """Extract navigation elements"""
        nav_elements = []

        for elem in elements:
            if 'drawer' in elem['resource-id'].lower() or \
               '导航' in elem['content-desc'] or \
               'navigation' in elem['content-desc'].lower():
                nav_elements.append({
                    "resource_id": elem['resource-id'],
                    "content_desc": elem['content-desc'],
                    "coords": elem.get('center'),
                    "clickable": elem['clickable']
                })

        return nav_elements

    def test_edit_interaction(self):
        """Test clicking edit icon and analyze dialog"""
        print("\n" + "="*60)
        print("TESTING EDIT INTERACTION")
        print("="*60)

        # Get current state
        elements = self.parse_ui_dump("blueprint/main_screen.xml")

        # Find edit icon
        edit_icon = None
        for elem in elements:
            if elem['resource-id'] == 'moe.nb4a:id/edit':
                edit_icon = elem
                break

        if not edit_icon:
            print("[ERROR] Edit icon not found")
            return None

        # Click edit
        coords = edit_icon.get('center')
        self.tap(coords['x'], coords['y'], "Edit Icon")
        time.sleep(2)

        # Capture edit screen
        ui_dump = self.dump_ui("edit_screen")
        screenshot = self.screenshot("edit_screen")

        elements = self.parse_ui_dump(ui_dump)

        # Analyze settings screen
        settings_fields = self._extract_settings_fields(elements)

        self.blueprint['screens']['edit'] = {
            "screenshot": screenshot,
            "ui_dump": ui_dump,
            "fields": settings_fields,
            "toolbar": self._extract_toolbar(elements)
        }

        print(f"\nFound {len(settings_fields)} settings fields")
        for field in settings_fields:
            try:
                print(f"  - {field['title']}: {field['summary']}")
            except:
                print(f"  - Field found (encoding issue)")

        return self.blueprint['screens']['edit']

    def _extract_settings_fields(self, elements):
        """Extract settings fields from preferences screen"""
        fields = []

        for elem in elements:
            if elem['resource-id'] == 'android:id/title':
                # Found a field title, look for summary
                field = {
                    "title": elem['text'],
                    "title_coords": elem.get('center'),
                    "summary": None,
                    "summary_coords": None,
                    "clickable_bounds": None,
                    "resource_id": None
                }

                # Find corresponding summary (usually next element)
                title_y = elem.get('center', {}).get('y', 0)
                for summary_elem in elements:
                    if summary_elem['resource-id'] == 'android:id/summary':
                        summary_y = summary_elem.get('center', {}).get('y', 0)
                        # Check if summary is close to title (within 200px)
                        if abs(summary_y - title_y) < 200 and summary_y > title_y:
                            field['summary'] = summary_elem['text']
                            field['summary_coords'] = summary_elem.get('center')
                            break

                # Find clickable parent
                for clickable_elem in elements:
                    if clickable_elem['clickable']:
                        elem_y = clickable_elem.get('center', {}).get('y', 0)
                        if abs(elem_y - title_y) < 150:
                            field['clickable_bounds'] = clickable_elem['bounds']
                            field['tap_coords'] = clickable_elem.get('center')
                            break

                fields.append(field)

        return fields

    def test_field_dialog(self, field_title):
        """Test clicking a field and analyze the dialog"""
        print(f"\n[TEST] Opening dialog for: {field_title}")

        elements = self.parse_ui_dump("blueprint/edit_screen.xml")

        # Find field
        target_field = None
        for elem in elements:
            if elem['resource-id'] == 'android:id/title' and field_title in elem['text']:
                target_field = elem
                break

        if not target_field:
            print(f"[ERROR] Field '{field_title}' not found")
            return None

        # Find clickable parent and tap
        title_y = target_field.get('center', {}).get('y', 0)
        for elem in elements:
            if elem['clickable']:
                elem_y = elem.get('center', {}).get('y', 0)
                if abs(elem_y - title_y) < 150:
                    coords = elem.get('center')
                    self.tap(coords['x'], coords['y'], field_title)
                    break

        time.sleep(1)

        # Capture dialog
        dialog_name = field_title.replace(' ', '_').replace('(', '').replace(')', '').lower()
        ui_dump = self.dump_ui(f"dialog_{dialog_name}")
        screenshot = self.screenshot(f"dialog_{dialog_name}")

        elements = self.parse_ui_dump(ui_dump)

        # Analyze dialog
        dialog_data = self._analyze_dialog(elements)
        dialog_data['field_name'] = field_title
        dialog_data['screenshot'] = screenshot
        dialog_data['ui_dump'] = ui_dump

        print(f"[DIALOG] Type: {dialog_data['type']}")
        print(f"[DIALOG] Title: {dialog_data['title']}")
        if dialog_data.get('edittext_value'):
            print(f"[DIALOG] Current value: {dialog_data['edittext_value']}")

        # Store in blueprint
        if 'dialogs' not in self.blueprint:
            self.blueprint['dialogs'] = {}
        self.blueprint['dialogs'][field_title] = dialog_data

        # Close dialog
        self.shell("input keyevent KEYCODE_BACK")
        time.sleep(0.5)

        return dialog_data

    def _analyze_dialog(self, elements):
        """Analyze dialog structure"""
        dialog = {
            "type": "unknown",
            "title": None,
            "edittext": None,
            "edittext_value": None,
            "edittext_coords": None,
            "buttons": []
        }

        # Find dialog title
        for elem in elements:
            if elem['resource-id'] == 'moe.nb4a:id/alertTitle':
                dialog['title'] = elem['text']

        # Find EditText
        for elem in elements:
            if 'EditText' in elem['class']:
                dialog['type'] = 'text_input'
                dialog['edittext'] = {
                    "bounds": elem['bounds'],
                    "coords": elem.get('center'),
                    "resource_id": elem['resource-id']
                }
                dialog['edittext_value'] = elem['text']
                dialog['edittext_coords'] = elem.get('center')

        # Find buttons
        for elem in elements:
            if elem['resource-id'] in ['android:id/button1', 'android:id/button2', 'android:id/button3']:
                button_data = {
                    "text": elem['text'],
                    "resource_id": elem['resource-id'],
                    "coords": elem.get('center'),
                    "bounds": elem['bounds']
                }
                dialog['buttons'].append(button_data)

        return dialog

    def test_text_input_mechanism(self, field_title, test_value="TEST123"):
        """Test different text input methods"""
        print(f"\n[TEST] Text input for: {field_title}")

        # Open dialog
        dialog_data = self.test_field_dialog(field_title)

        if not dialog_data or dialog_data['type'] != 'text_input':
            print("[ERROR] Not a text input field")
            return None

        mechanisms = []

        # Method 1: Direct input text
        print("\n[METHOD 1] Direct input text")
        initial_value = dialog_data['edittext_value']
        self.shell(f"input text {test_value}")
        time.sleep(0.5)

        ui_dump = self.dump_ui("test_method1")
        elements = self.parse_ui_dump(ui_dump)

        # Check result
        for elem in elements:
            if 'EditText' in elem['class']:
                result_value = elem['text']
                mechanisms.append({
                    "method": "direct_input_text",
                    "command": f"adb shell input text {test_value}",
                    "initial_value": initial_value,
                    "result_value": result_value,
                    "success": result_value == test_value,
                    "note": "Appends to existing text if not cleared first"
                })
                print(f"  Initial: '{initial_value}'")
                print(f"  Result: '{result_value}'")
                print(f"  Expected: '{test_value}'")
                print(f"  Success: {result_value == test_value}")

        # Clear field
        self.shell("input keyevent KEYCODE_BACK")
        time.sleep(0.5)

        self.blueprint['text_input_mechanisms'][field_title] = mechanisms

        return mechanisms

    def generate_blueprint_document(self):
        """Generate final blueprint document"""
        print("\n" + "="*60)
        print("GENERATING BLUEPRINT DOCUMENT")
        print("="*60)

        doc = """# NekoBox Complete UI Blueprint
## Auto-generated LLM Automation Guide

### Device Information
- Device ID: {device_id}
- Resolution: {resolution}
- Package: moe.nb4a
- Main Activity: io.nekohasekai.sagernet.ui.MainActivity

---

## Screen Map

### Main Screen
""".format(**self.blueprint)

        # Add main screen details
        if 'main' in self.blueprint.get('screens', {}):
            main = self.blueprint['screens']['main']
            doc += f"""
**Elements:**
- Total UI elements: {main['total_elements']}
- Clickable elements: {main['clickable_elements']}

**Profile Cards:**
```json
{json.dumps(main['elements']['profile_cards'], indent=2)}
```

**Toolbar:**
```json
{json.dumps(main['elements']['toolbar'], indent=2)}
```

**FAB (Floating Action Button):**
```json
{json.dumps(main['elements']['fab'], indent=2)}
```
"""

        # Add edit screen details
        if 'edit' in self.blueprint.get('screens', {}):
            edit = self.blueprint['screens']['edit']
            doc += f"""
---

### Profile Edit Screen

**Access:** Click edit icon on profile card (resource-id: moe.nb4a:id/edit)

**Fields:** ({len(edit['fields'])} total)
"""
            for field in edit['fields']:
                doc += f"""
#### {field['title']}
- Current value: `{field['summary']}`
- Tap coordinates: `{field.get('tap_coords')}`
- Clickable bounds: `{field.get('clickable_bounds')}`
"""

        # Add dialog details
        if 'dialogs' in self.blueprint:
            doc += "\n---\n\n### Dialogs\n"
            for field_name, dialog in self.blueprint['dialogs'].items():
                doc += f"""
#### {field_name} Dialog
- Type: {dialog['type']}
- Title: {dialog['title']}
- Current value: `{dialog.get('edittext_value')}`
- EditText coords: `{dialog.get('edittext_coords')}`

**Buttons:**
```json
{json.dumps(dialog['buttons'], indent=2)}
```
"""

        # Add text input mechanisms
        if 'text_input_mechanisms' in self.blueprint:
            doc += "\n---\n\n### Text Input Mechanisms\n"
            for field_name, mechanisms in self.blueprint['text_input_mechanisms'].items():
                doc += f"\n#### {field_name}\n"
                for mech in mechanisms:
                    doc += f"""
**Method:** {mech['method']}
- Command: `{mech['command']}`
- Success: {mech['success']}
- Note: {mech['note']}
- Test: '{mech['initial_value']}' → '{mech['result_value']}' (expected: '{test_value}')
"""

        # Add navigation patterns
        doc += """
---

## Navigation Patterns

### Opening Edit Screen
```python
# Method 1: Click edit icon
tap(edit_icon_coords_x, edit_icon_coords_y)

# Method 2: Long press profile card
long_press(profile_card_coords_x, profile_card_coords_y, duration=1500)
```

### Opening Field Dialog
```python
# Click on field container
tap(field_tap_coords_x, field_tap_coords_y)
wait(1000)  # Wait for dialog animation
```

### Text Input Workflow
```python
# CORRECT METHOD:
1. Click field → Opens dialog
2. Click EditText center → Focus
3. Select all text: KEYCODE_A + CTRL
4. Type new value: input text "value"
5. Click OK button
6. Verify in UI dump

# INCORRECT: Direct input text appends instead of replacing
```

### Saving Changes
```python
# Click Apply button (right side of toolbar)
tap(apply_button_coords_x, apply_button_coords_y)
wait(1000)  # Wait for save operation
```

---

## Common Pitfalls

### ❌ Text Input Fails
**Problem:** `adb shell input text` appends to existing text

**Solution:**
```python
# Method 1: Select all first
shell("input keyevent KEYCODE_MOVE_HOME")
shell("input keyevent --longpress KEYCODE_SHIFT_LEFT")
shell("input keyevent KEYCODE_MOVE_END")
shell("input text 'new_value'")

# Method 2: Use uiautomator2
import uiautomator2 as u2
d = u2.connect(DEVICE_ID)
d(resourceId="android:id/edit").set_text("new_value")
```

### ❌ Changes Not Saved
**Problem:** Forgot to click Apply button

**Solution:** Always click toolbar Apply button (resource-id: moe.nb4a:id/action_apply)

### ❌ Dialog Not Opening
**Problem:** Clicking wrong coordinates

**Solution:** Use the `tap_coords` from field data, not `title_coords`

---

## Full Automation Example

```python
def configure_socks5_profile(server, port, username, password):
    # 1. Launch app
    shell("am start -n moe.nb4a/io.nekohasekai.sagernet.ui.MainActivity")
    wait(2000)

    # 2. Click edit icon
    tap(edit_icon_x, edit_icon_y)
    wait(2000)

    # 3. Configure server
    tap(server_field_tap_x, server_field_tap_y)
    wait(1000)
    d(resourceId="android:id/edit").set_text(server)
    tap(ok_button_x, ok_button_y)
    wait(500)

    # 4. Configure port
    tap(port_field_tap_x, port_field_tap_y)
    wait(1000)
    d(resourceId="android:id/edit").set_text(str(port))
    tap(ok_button_x, ok_button_y)
    wait(500)

    # 5. Configure username
    scroll_down()  # Username may be below fold
    tap(username_field_tap_x, username_field_tap_y)
    wait(1000)
    d(resourceId="android:id/edit").set_text(username)
    tap(ok_button_x, ok_button_y)
    wait(500)

    # 6. Configure password
    tap(password_field_tap_x, password_field_tap_y)
    wait(1000)
    d(resourceId="android:id/edit").set_text(password)
    tap(ok_button_x, ok_button_y)
    wait(500)

    # 7. Save
    tap(apply_button_x, apply_button_y)
    wait(2000)

    # 8. Verify
    ui_dump = dump_ui()
    # Check profile name shows correct server:port
```

---

## UI Dump Files Reference

All UI dumps and screenshots are saved in `blueprint/` directory:

"""

        # List all generated files
        if Path("blueprint").exists():
            for file in sorted(Path("blueprint").iterdir()):
                doc += f"- {file.name}\n"

        doc += """
---

## JSON Blueprint Data

Complete machine-readable blueprint:

```json
{blueprint_json}
```

---

*Generated by NekoBox Deep Mapper*
*For LLM automation purposes*
""".format(blueprint_json=json.dumps(self.blueprint, indent=2, ensure_ascii=False))

        # Save document
        with open("blueprint/NEKOBOX_BLUEPRINT.md", "w", encoding="utf-8") as f:
            f.write(doc)

        # Save JSON
        with open("blueprint/blueprint.json", "w", encoding="utf-8") as f:
            json.dump(self.blueprint, f, indent=2, ensure_ascii=False)

        print(f"\n[SAVED] blueprint/NEKOBOX_BLUEPRINT.md")
        print(f"[SAVED] blueprint/blueprint.json")

        return doc

def main():
    mapper = NekoBoxMapper()

    print("="*60)
    print("NekoBox Deep Mapper")
    print("Creating complete UI blueprint for LLM automation")
    print("="*60)

    # Step 1: Map main screen
    mapper.map_main_screen()

    # Step 2: Test edit interaction
    mapper.test_edit_interaction()

    # Step 3: Test each field dialog
    fields_to_test = ["服务器", "服务器端口", "用户名", "密码"]

    for field in fields_to_test:
        try:
            # Re-open edit screen if needed
            elements = mapper.parse_ui_dump("blueprint/edit_screen.xml")
            if not any(e['resource-id'] == 'android:id/title' for e in elements):
                print(f"\n[REOPEN] Edit screen for {field}")
                mapper.test_edit_interaction()

            # Test field
            mapper.test_field_dialog(field)

            # Test text input if applicable
            if field in ["服务器", "服务器端口", "用户名", "密码"]:
                mapper.test_text_input_mechanism(field)
        except Exception as e:
            print(f"[ERROR] Testing {field}: {e}")
            continue

    # Step 4: Generate final document
    mapper.generate_blueprint_document()

    print("\n" + "="*60)
    print("BLUEPRINT GENERATION COMPLETE!")
    print("="*60)
    print("\nGenerated files:")
    print("  - blueprint/NEKOBOX_BLUEPRINT.md (Human-readable guide)")
    print("  - blueprint/blueprint.json (Machine-readable data)")
    print("  - blueprint/*.xml (UI dumps)")
    print("  - blueprint/*.png (Screenshots)")

if __name__ == "__main__":
    main()
