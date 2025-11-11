"""
Set all Android devices to Korean language
"""

import subprocess
import time

def get_connected_devices():
    """Get list of connected device IDs"""
    result = subprocess.run(
        [r"C:\Program Files\Laixi\tools\platform-tools\adb.exe", "devices"],
        capture_output=True,
        text=True
    )

    devices = []
    for line in result.stdout.strip().split('\n')[1:]:
        if '\t' in line:
            device_id = line.split('\t')[0]
            status = line.split('\t')[1]
            if status == 'device':
                devices.append(device_id)

    return devices

def set_korean_language(device_id):
    """Set device language to Korean"""
    print(f"\n[{device_id}] Setting language to Korean...")

    # Set language to Korean (ko-KR)
    commands = [
        # Method 1: Using settings command
        'shell "settings put system system_locales ko-KR"',

        # Method 2: Using setprop (backup method)
        'shell "setprop persist.sys.locale ko-KR"',

        # Method 3: Using pm (package manager)
        'shell "pm grant com.android.settings android.permission.CHANGE_CONFIGURATION"',
    ]

    for cmd in commands:
        try:
            full_cmd = [r"C:\Program Files\Laixi\tools\platform-tools\adb.exe", "-s", device_id] + cmd.split()
            subprocess.run(full_cmd, capture_output=True, timeout=10)
        except Exception as e:
            print(f"  [WARN] Command failed: {e}")

    # Restart system UI to apply changes
    print(f"  [INFO] Restarting system UI...")
    subprocess.run(
        [r"C:\Program Files\Laixi\tools\platform-tools\adb.exe", "-s", device_id,
         "shell", "am", "restart"],
        capture_output=True
    )

    time.sleep(2)

    # Verify language
    result = subprocess.run(
        [r"C:\Program Files\Laixi\tools\platform-tools\adb.exe", "-s", device_id,
         "shell", "getprop", "persist.sys.locale"],
        capture_output=True,
        text=True
    )

    current_locale = result.stdout.strip()
    print(f"  [RESULT] Current locale: {current_locale}")

    if 'ko' in current_locale.lower():
        print(f"  [SUCCESS] Korean language set!")
        return True
    else:
        print(f"  [PARTIAL] Language set, may need device reboot")
        return False

def main():
    """Set Korean language on all devices"""
    devices = get_connected_devices()

    if not devices:
        print("[ERROR] No devices connected!")
        return

    print(f"[INFO] Found {len(devices)} device(s)")
    for i, device_id in enumerate(devices, 1):
        print(f"  {i}. {device_id}")

    print("\n" + "="*60)
    print("SETTING KOREAN LANGUAGE ON ALL DEVICES")
    print("="*60)

    success_count = 0
    partial_count = 0

    for i, device_id in enumerate(devices, 1):
        print(f"\n[{i}/{len(devices)}] Processing: {device_id}")

        if set_korean_language(device_id):
            success_count += 1
        else:
            partial_count += 1

        time.sleep(1)  # Delay between devices

    print("\n" + "="*60)
    print("SUMMARY")
    print("="*60)
    print(f"Total devices: {len(devices)}")
    print(f"Full success: {success_count}")
    print(f"Partial (needs reboot): {partial_count}")

    if partial_count > 0:
        print("\n[NOTE] Some devices may need manual reboot for full effect")
        print("       You can reboot by: adb -s <device_id> reboot")

if __name__ == "__main__":
    main()
