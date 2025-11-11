"""
Reset all Android devices to default screen resolution and DPI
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

def reset_screen_settings(device_id):
    """Reset screen resolution and DPI to default"""
    print(f"\n[{device_id}] Resetting screen settings...")

    # Reset size to default (removes override)
    result_size = subprocess.run(
        [r"C:\Program Files\Laixi\tools\platform-tools\adb.exe", "-s", device_id,
         "shell", "wm", "size", "reset"],
        capture_output=True,
        text=True
    )

    # Reset density to default (removes override)
    result_density = subprocess.run(
        [r"C:\Program Files\Laixi\tools\platform-tools\adb.exe", "-s", device_id,
         "shell", "wm", "density", "reset"],
        capture_output=True,
        text=True
    )

    time.sleep(1)

    # Verify
    result_verify = subprocess.run(
        [r"C:\Program Files\Laixi\tools\platform-tools\adb.exe", "-s", device_id,
         "shell", "wm size && wm density"],
        capture_output=True,
        text=True,
        shell=True
    )

    print(f"  [RESULT] {result_verify.stdout.strip()}")

    # Check if override is removed
    if "Override" not in result_verify.stdout:
        print(f"  [SUCCESS] Screen settings reset to default!")
        return True
    else:
        print(f"  [PARTIAL] Some overrides may still exist")
        return False

def main():
    """Reset screen settings on all devices"""
    devices = get_connected_devices()

    if not devices:
        print("[ERROR] No devices connected!")
        return

    print(f"[INFO] Found {len(devices)} device(s)")
    for i, device_id in enumerate(devices, 1):
        print(f"  {i}. {device_id}")

    print("\n" + "="*60)
    print("RESETTING SCREEN SETTINGS ON ALL DEVICES")
    print("="*60)

    success_count = 0

    for i, device_id in enumerate(devices, 1):
        print(f"\n[{i}/{len(devices)}] Processing: {device_id}")

        if reset_screen_settings(device_id):
            success_count += 1

        time.sleep(1)

    print("\n" + "="*60)
    print("SUMMARY")
    print("="*60)
    print(f"Total devices: {len(devices)}")
    print(f"Fully reset: {success_count}")
    print(f"Partial: {len(devices) - success_count}")

    print("\n[INFO] All devices should now have consistent screen settings!")

if __name__ == "__main__":
    main()
