#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
NekoBox Deep Explorer - Comprehensive app exploration and verification
"""

import subprocess
import time
import xml.etree.ElementTree as ET
from pathlib import Path
import sys
import io

# Force UTF-8 encoding for Windows console
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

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
    subprocess.run(cmd, capture_output=True)

def take_screenshot(name):
    """Take and pull screenshot"""
    remote_path = f"/sdcard/{name}.png"
    local_path = f"screenshots/{name}.png"

    adb_shell(f"screencap {remote_path}")
    time.sleep(0.5)
    adb_pull(remote_path, local_path)
    print(f"📸 Screenshot saved: {local_path}")
    return local_path

def dump_ui(name="ui_dump"):
    """Dump and pull UI hierarchy"""
    remote_path = f"/sdcard/{name}.xml"
    local_path = f"{name}.xml"

    adb_shell(f"uiautomator dump {remote_path}")
    time.sleep(0.5)
    adb_pull(remote_path, local_path)
    print(f"📋 UI dump saved: {local_path}")
    return local_path

def parse_ui_dump(xml_path):
    """Parse UI dump and extract all elements"""
    tree = ET.parse(xml_path)
    root = tree.getroot()

    elements = []
    for node in root.iter():
        if node.tag == "node":
            elem = {
                'class': node.get('class', ''),
                'text': node.get('text', ''),
                'resource-id': node.get('resource-id', ''),
                'content-desc': node.get('content-desc', ''),
                'bounds': node.get('bounds', ''),
                'clickable': node.get('clickable', 'false') == 'true',
                'enabled': node.get('enabled', 'false') == 'true',
            }
            elements.append(elem)

    return elements

def find_elements_by_text(elements, text_fragment):
    """Find elements containing text"""
    return [e for e in elements if text_fragment.lower() in e['text'].lower()]

def find_elements_by_id(elements, id_fragment):
    """Find elements by resource-id"""
    return [e for e in elements if id_fragment in e['resource-id']]

def print_element(elem, indent=0):
    """Pretty print element"""
    prefix = "  " * indent
    print(f"{prefix}Class: {elem['class']}")
    if elem['text']:
        print(f"{prefix}Text: {elem['text']}")
    if elem['resource-id']:
        print(f"{prefix}ID: {elem['resource-id']}")
    if elem['content-desc']:
        print(f"{prefix}Desc: {elem['content-desc']}")
    print(f"{prefix}Bounds: {elem['bounds']}")
    print(f"{prefix}Clickable: {elem['clickable']}, Enabled: {elem['enabled']}")
    print()

def tap_element(bounds_str):
    """Tap element center"""
    # Parse bounds "[x1,y1][x2,y2]"
    import re
    match = re.findall(r'\[(\d+),(\d+)\]', bounds_str)
    if len(match) == 2:
        x1, y1 = int(match[0][0]), int(match[0][1])
        x2, y2 = int(match[1][0]), int(match[1][1])
        center_x = (x1 + x2) // 2
        center_y = (y1 + y2) // 2

        adb_shell(f"input tap {center_x} {center_y}")
        print(f"👆 Tapped ({center_x}, {center_y})")
        return True
    return False

def explore_nekobox_files():
    """Explore NekoBox app data files"""
    print("\n" + "="*60)
    print("🔍 EXPLORING NEKOBOX APP FILES")
    print("="*60 + "\n")

    # List app data directory
    print("📁 App data directory:")
    output = adb_shell("ls -la /data/data/moe.nb4a/files/")
    print(output)
    print()

    # Try to read config files
    print("📄 Looking for config files:")
    config_files = adb_shell("find /data/data/moe.nb4a/files/ -name '*.json' -o -name '*.conf' -o -name '*.db' 2>/dev/null")
    print(config_files)
    print()

    # Try to read specific known locations
    possible_paths = [
        "/data/data/moe.nb4a/files/config.json",
        "/data/data/moe.nb4a/files/profiles.json",
        "/data/data/moe.nb4a/files/servers.json",
        "/data/data/moe.nb4a/shared_prefs/moe.nb4a_preferences.xml",
        "/data/data/moe.nb4a/databases/",
    ]

    for path in possible_paths:
        print(f"\n🔎 Checking: {path}")
        content = adb_shell(f"cat {path} 2>/dev/null || echo 'Not found'")
        if content and "Not found" not in content and len(content) < 5000:
            print(content[:500])  # First 500 chars
        else:
            print("  (Not accessible or too large)")

def explore_current_screen():
    """Explore current screen state"""
    print("\n" + "="*60)
    print("🔍 EXPLORING CURRENT SCREEN")
    print("="*60 + "\n")

    # Take screenshot and UI dump
    screenshot = take_screenshot("nekobox_exploration_current")
    ui_dump = dump_ui("nekobox_exploration_ui")

    # Parse UI elements
    elements = parse_ui_dump(ui_dump)
    print(f"\n📊 Found {len(elements)} UI elements\n")

    # Find profile-related elements
    print("🔍 Profile-related elements:")
    profile_elements = [e for e in elements if any(keyword in e['text'].lower()
                       for keyword in ['socks', 'profile', '127', '211', 'server'])]

    for elem in profile_elements[:10]:  # First 10
        print_element(elem)

    # Find clickable elements
    print("👆 Clickable elements:")
    clickable = [e for e in elements if e['clickable']]
    print(f"Total clickable elements: {len(clickable)}\n")

    for elem in clickable[:15]:  # First 15
        if elem['text'] or elem['content-desc']:
            print_element(elem, indent=1)

    return elements

def try_profile_access_methods(elements):
    """Try different methods to access profile details"""
    print("\n" + "="*60)
    print("🔍 TRYING PROFILE ACCESS METHODS")
    print("="*60 + "\n")

    # Method 1: Look for edit icon
    print("Method 1: Looking for edit icon...")
    edit_icons = [e for e in elements if 'edit' in e['resource-id'].lower() or
                  'edit' in e['content-desc'].lower()]

    if edit_icons:
        print(f"Found {len(edit_icons)} edit icons:")
        for icon in edit_icons:
            print_element(icon, indent=1)
            print("  Trying to tap...")
            tap_element(icon['bounds'])
            time.sleep(2)

            # Check if screen changed
            new_dump = dump_ui("after_edit_tap")
            new_elements = parse_ui_dump(new_dump)

            # Look for profile fields
            fields = find_elements_by_text(new_elements, 'server') + \
                    find_elements_by_text(new_elements, 'port')

            if fields:
                print("\n✅ Profile edit screen opened!")
                for field in fields:
                    print_element(field, indent=2)
                return True
            else:
                print("  ❌ No profile fields found, going back...")
                adb_shell("input keyevent KEYCODE_BACK")
                time.sleep(1)

    # Method 2: Long press on profile
    print("\nMethod 2: Long pressing on profile...")
    profile_cards = [e for e in elements if '127.0.0.1' in e['text'] or
                     'SOCKS' in e['text']]

    if profile_cards:
        for card in profile_cards[:1]:  # Try first one
            print_element(card, indent=1)
            print("  Trying long press...")

            # Parse bounds for long press
            import re
            match = re.findall(r'\[(\d+),(\d+)\]', card['bounds'])
            if len(match) == 2:
                x1, y1 = int(match[0][0]), int(match[0][1])
                x2, y2 = int(match[1][0]), int(match[1][1])
                center_x = (x1 + x2) // 2
                center_y = (y1 + y2) // 2

                adb_shell(f"input swipe {center_x} {center_y} {center_x} {center_y} 1500")
                time.sleep(2)

                new_dump = dump_ui("after_longpress")
                new_elements = parse_ui_dump(new_dump)

                # Look for menu options
                menu_items = [e for e in new_elements if e['clickable'] and
                             any(word in e['text'].lower() for word in ['edit', 'delete', 'share', 'modify'])]

                if menu_items:
                    print("\n✅ Context menu opened!")
                    for item in menu_items:
                        print_element(item, indent=2)
                    return True
                else:
                    print("  ❌ No context menu appeared")

    # Method 3: Click on profile card itself
    print("\nMethod 3: Clicking on profile card...")
    if profile_cards:
        for card in profile_cards[:1]:
            print("  Tapping profile card...")
            tap_element(card['bounds'])
            time.sleep(2)

            new_dump = dump_ui("after_profile_tap")
            new_elements = parse_ui_dump(new_dump)

            # Look for details
            server_fields = find_elements_by_text(new_elements, '211.254') + \
                           find_elements_by_text(new_elements, 'server')

            if server_fields:
                print("\n✅ Profile details opened!")
                for field in server_fields:
                    print_element(field, indent=2)
                return True
            else:
                print("  ❌ No profile details found, going back...")
                adb_shell("input keyevent KEYCODE_BACK")
                time.sleep(1)

    return False

def main():
    print("🚀 NekoBox Deep Explorer")
    print("="*60)
    print(f"Device: {DEVICE_ID}")
    print(f"ADB: {ADB_PATH}")
    print("="*60 + "\n")

    # Ensure NekoBox is in foreground
    print("📱 Bringing NekoBox to foreground...")
    adb_shell("am start -n moe.nb4a/io.nekohasekai.sagernet.ui.MainActivity")
    time.sleep(2)

    # Explore current screen
    elements = explore_current_screen()

    # Try to access profile details
    success = try_profile_access_methods(elements)

    # Explore app files
    explore_nekobox_files()

    print("\n" + "="*60)
    if success:
        print("✅ EXPLORATION SUCCESSFUL - Profile details accessed")
    else:
        print("⚠️  EXPLORATION INCOMPLETE - Could not access profile details")
    print("="*60)

    print("\n📊 All screenshots and UI dumps saved in current directory")
    print("Check:")
    print("  - screenshots/nekobox_exploration_current.png")
    print("  - nekobox_exploration_ui.xml")
    print("  - after_edit_tap.xml (if applicable)")

if __name__ == "__main__":
    main()
