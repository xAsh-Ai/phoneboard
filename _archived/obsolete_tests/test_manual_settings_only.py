"""
Manual Settings 클릭만 테스트
"""
import subprocess
import time
import xml.etree.ElementTree as ET

DEVICE_ID = "988954364953444545"
ADB = r"C:\Program Files\Laixi\tools\platform-tools\adb.exe"

def adb_shell(cmd):
    result = subprocess.run(
        [ADB, '-s', DEVICE_ID, 'shell', cmd],
        capture_output=True,
        text=True,
        timeout=10
    )
    return result.stdout

def tap(x, y):
    adb_shell(f'input tap {x} {y}')
    time.sleep(1)

print("Step 1: Launch NekoBox")
adb_shell('am start -n moe.nb4a/io.nekohasekai.sagernet.ui.MainActivity')
time.sleep(3)

print("Step 2: Click Add Profile button")
tap(889, 136)
time.sleep(2)

print("Step 3: Dump UI")
try:
    adb_shell('uiautomator dump /sdcard/window_dump.xml')
    time.sleep(1)

    result = subprocess.run(
        [ADB, '-s', DEVICE_ID, 'shell', 'cat /sdcard/window_dump.xml'],
        capture_output=True,
        text=True,
        timeout=10
    )
    ui_xml_str = result.stdout

    # Parse XML
    xml_start = ui_xml_str.find('<?xml')
    if xml_start >= 0:
        ui_xml_str = ui_xml_str[xml_start:]

    root = ET.fromstring(ui_xml_str)

    # Find Manual Settings
    manual = root.find('.//node[@text="Manual Settings"]')
    if manual:
        print(f"  Found Manual Settings TextView: {manual.get('bounds')}")

        # Find clickable parent
        for ll in root.findall('.//node[@class="android.widget.LinearLayout"][@clickable="true"]'):
            texts = [child.get('text', '') for child in ll.iter()]
            if 'Manual Settings' in texts:
                bounds = ll.get('bounds')
                print(f"  Found clickable parent: {bounds}")

                # Calculate center
                import re
                match = re.match(r'\[(\d+),(\d+)\]\[(\d+),(\d+)\]', bounds)
                if match:
                    x1, y1, x2, y2 = map(int, match.groups())
                    center_x = (x1 + x2) // 2
                    center_y = (y1 + y2) // 2
                    print(f"  Center: ({center_x}, {center_y})")

                    print(f"\nStep 4: Click Manual Settings at ({center_x}, {center_y})")
                    tap(center_x, center_y)
                    time.sleep(2)

                    print("\nStep 5: Check what screen we're on")
                    adb_shell('uiautomator dump /sdcard/window_dump.xml')
                    time.sleep(1)

                    result2 = subprocess.run(
                        [ADB, '-s', DEVICE_ID, 'shell', 'cat /sdcard/window_dump.xml'],
                        capture_output=True,
                        text=True,
                        timeout=10
                    )
                    ui_xml_str2 = result2.stdout
                    xml_start2 = ui_xml_str2.find('<?xml')
                    if xml_start2 >= 0:
                        ui_xml_str2 = ui_xml_str2[xml_start2:]

                    root2 = ET.fromstring(ui_xml_str2)
                    textviews = root2.findall('.//node[@class="android.widget.TextView"]')
                    unique_texts = set([tv.get('text') for tv in textviews if tv.get('text')])
                    print(f"  Screen texts: {sorted(unique_texts)[:10]}")

                    print("\nSUCCESS!")

except Exception as e:
    print(f"ERROR: {e}")
    import traceback
    traceback.print_exc()
