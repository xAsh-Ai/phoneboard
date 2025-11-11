#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
NekoBox Interactive Explorer - Click through UI and verify settings
"""

import subprocess
import time
import xml.etree.ElementTree as ET
import re

DEVICE_ID = "988919484344525849"
ADB_PATH = r"C:\Program Files\Laixi\tools\platform-tools\adb.exe"

def adb_shell(cmd):
    """Execute ADB shell command"""
    full_cmd = [ADB_PATH, "-s", DEVICE_ID, "shell", cmd]
    result = subprocess.run(full_cmd, capture_output=True, text=True)
    return result.stdout.strip()

def adb_pull(remote_path, local_path):
    """Pull file from device"""
    cmd = [ADB_PATH, "-s", DEVICE_ID, "pull", remote_path, local_path]
    result = subprocess.run(cmd, capture_output=True, text=True)
    return result.returncode == 0

def dump_ui(filename="ui_dump"):
    """Dump UI and pull to local"""
    remote = f"/sdcard/{filename}.xml"
    local = f"{filename}.xml"

    adb_shell(f"uiautomator dump {remote}")
    time.sleep(0.3)

    if adb_pull(remote, local):
        print(f"[OK] UI dumped: {local}")
        return local
    else:
        print(f"[ERROR] Failed to pull {remote}")
        return None

def parse_bounds(bounds_str):
    """Parse bounds string and return center point"""
    match = re.findall(r'\[(\d+),(\d+)\]', bounds_str)
    if len(match) == 2:
        x1, y1 = int(match[0][0]), int(match[0][1])
        x2, y2 = int(match[1][0]), int(match[1][1])
        center_x = (x1 + x2) // 2
        center_y = (y1 + y2) // 2
        return center_x, center_y
    return None

def tap(x, y):
    """Tap at coordinates"""
    adb_shell(f"input tap {x} {y}")
    print(f"[TAP] ({x}, {y})")
    time.sleep(0.5)

def find_element_by_text(xml_file, text_keyword):
    """Find element containing text"""
    tree = ET.parse(xml_file)
    root = tree.getroot()

    for node in root.iter('node'):
        text = node.get('text', '')
        if text_keyword in text:
            return {
                'text': text,
                'bounds': node.get('bounds'),
                'resource-id': node.get('resource-id'),
                'clickable': node.get('clickable') == 'true'
            }
    return None

def get_all_clickable_with_text(xml_file, parent_text_keyword):
    """Get all clickable elements near a parent with specific text"""
    tree = ET.parse(xml_file)
    root = tree.getroot()

    results = []
    for node in root.iter('node'):
        # Find parent containers
        if parent_text_keyword in node.get('text', ''):
            # Get this node and all children
            parent_bounds = node.get('bounds')

            # Look for clickable parents
            parent = node
            while parent is not None:
                if parent.get('clickable') == 'true':
                    results.append({
                        'text': parent_text_keyword,
                        'bounds': parent.get('bounds'),
                        'clickable': True,
                        'type': 'parent_container'
                    })
                    break
                # Move up to parent (in ET, we need to track this differently)
                break  # Simplified for now

    return results

def click_server_field():
    """Click on Server field"""
    print("\n[1] Clicking Server field...")

    # Find "服务器" (Server) field
    ui = dump_ui("check_server")
    if not ui:
        return False

    elem = find_element_by_text(ui, "服务器")
    if elem:
        coords = parse_bounds(elem['bounds'])
        if coords:
            tap(*coords)
            time.sleep(1)

            # Dump dialog
            dialog_ui = dump_ui("server_dialog")

            # Parse dialog to see current value
            tree = ET.parse(dialog_ui)
            for node in tree.getroot().iter('node'):
                if node.get('class') == 'android.widget.EditText':
                    current_value = node.get('text', '')
                    print(f"   Current Server Value: {current_value}")

                    # Go back
                    adb_shell("input keyevent KEYCODE_BACK")
                    time.sleep(0.5)
                    return current_value

    return None

def click_port_field():
    """Click on Port field"""
    print("\n[2] Clicking Port field...")

    ui = dump_ui("check_port")
    if not ui:
        return False

    elem = find_element_by_text(ui, "服务器端口")
    if elem:
        coords = parse_bounds(elem['bounds'])
        if coords:
            tap(*coords)
            time.sleep(1)

            dialog_ui = dump_ui("port_dialog")
            tree = ET.parse(dialog_ui)
            for node in tree.getroot().iter('node'):
                if node.get('class') == 'android.widget.EditText':
                    current_value = node.get('text', '')
                    print(f"   Current Port Value: {current_value}")

                    adb_shell("input keyevent KEYCODE_BACK")
                    time.sleep(0.5)
                    return current_value

    return None

def click_username_field():
    """Click on Username field"""
    print("\n[3] Clicking Username field...")

    ui = dump_ui("check_username")
    if not ui:
        return False

    elem = find_element_by_text(ui, "用户名")
    if elem:
        coords = parse_bounds(elem['bounds'])
        if coords:
            tap(*coords)
            time.sleep(1)

            dialog_ui = dump_ui("username_dialog")
            tree = ET.parse(dialog_ui)
            for node in tree.getroot().iter('node'):
                if node.get('class') == 'android.widget.EditText':
                    current_value = node.get('text', '')
                    print(f"   Current Username Value: {current_value}")

                    adb_shell("input keyevent KEYCODE_BACK")
                    time.sleep(0.5)
                    return current_value

    return None

def scroll_down_and_find_password():
    """Scroll down to find password field"""
    print("\n[4] Scrolling to find password field...")

    # Scroll down
    adb_shell("input swipe 540 1400 540 800 300")
    time.sleep(0.5)

    ui = dump_ui("after_scroll")
    if not ui:
        return False

    elem = find_element_by_text(ui, "密码")
    if elem:
        coords = parse_bounds(elem['bounds'])
        if coords:
            tap(*coords)
            time.sleep(1)

            dialog_ui = dump_ui("password_dialog")
            tree = ET.parse(dialog_ui)
            for node in tree.getroot().iter('node'):
                if node.get('class') == 'android.widget.EditText':
                    current_value = node.get('text', '')
                    # Password might be masked
                    print(f"   Current Password Value: {'*' * len(current_value) if current_value else '(empty)'}")

                    adb_shell("input keyevent KEYCODE_BACK")
                    time.sleep(0.5)
                    return current_value

    return None

def main():
    print("="*60)
    print("NekoBox Interactive Explorer")
    print("="*60)

    # Get initial state
    initial_ui = dump_ui("initial_state")

    # Click through each field to see actual values
    server = click_server_field()
    port = click_port_field()
    username = click_username_field()
    password = scroll_down_and_find_password()

    print("\n" + "="*60)
    print("VERIFICATION RESULTS")
    print("="*60)
    print(f"Server:   {server}   (Expected: 211.254.24.43)")
    print(f"Port:     {port}     (Expected: 4020)")
    print(f"Username: {username} (Expected: nicegolf)")
    print(f"Password: {'*' * len(password) if password else '(empty)'} (Expected: 1234)")
    print("="*60)

    # Final verdict
    if server == "211.254.24.43" and port == "4020":
        print("\n[SUCCESS] Profile configured correctly!")
        return True
    else:
        print("\n[FAILED] Profile values are incorrect!")
        print("\nPossible reasons:")
        print("1. Text input was added to existing value instead of replacing")
        print("2. Dialog OK button was not clicked")
        print("3. Apply button was not clicked to save")
        return False

if __name__ == "__main__":
    success = main()
    exit(0 if success else 1)
