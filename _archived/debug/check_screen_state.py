import subprocess
import xml.etree.ElementTree as ET

DEVICE_ID = "988954364953444545"
ADB = r"C:\Program Files\Laixi\tools\platform-tools\adb.exe"

# Dump UI
subprocess.run([ADB, '-s', DEVICE_ID, 'shell', 'uiautomator dump /sdcard/check.xml'], timeout=10, capture_output=True)

# Read dump
result = subprocess.run([ADB, '-s', DEVICE_ID, 'shell', 'cat /sdcard/check.xml'], capture_output=True, text=True, timeout=5, encoding='utf-8', errors='ignore')

data = result.stdout
xml_start = data.find('<?xml')
if xml_start >= 0:
    data = data[xml_start:]

root = ET.fromstring(data)

# Find key elements
print("=== Current Screen State ===")

# Check for dialogs
dialogs = root.findall('.//node[@resource-id="android:id/alertTitle"]')
if dialogs:
    print(f"Dialog detected: {dialogs[0].get('text')}")

# Check EditText
edittexts = root.findall('.//node[@class="android.widget.EditText"]')
for et in edittexts:
    text = et.get('text', '')
    hint = et.get('content-desc', '')
    print(f"EditText: text='{text}', hint='{hint}'")

# Check buttons
buttons = root.findall('.//node[@class="android.widget.Button"]')
for btn in buttons:
    text = btn.get('text', '')
    if text:
        print(f"Button: {text}")

# Get all visible texts
textviews = root.findall('.//node[@class="android.widget.TextView"]')
unique_texts = sorted(set([tv.get('text') for tv in textviews if tv.get('text')]))
print(f"\nAll visible texts ({len(unique_texts)}):")
for t in unique_texts[:20]:
    print(f"  - {t}")
