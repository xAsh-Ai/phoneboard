"""
Reinstall unified NekoBox APK on all devices
1. Uninstall old NekoBox
2. Install unified APK (from working device)
"""

import subprocess
import time

APK_PATH = r"apks\nekobox_working.apk"
PACKAGE_NAME = "moe.nb4a"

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

def uninstall_nekobox(device_id):
    """Uninstall NekoBox from device"""
    print(f"  [UNINSTALL] Removing old NekoBox...")

    result = subprocess.run(
        [r"C:\Program Files\Laixi\tools\platform-tools\adb.exe", "-s", device_id,
         "uninstall", PACKAGE_NAME],
        capture_output=True,
        text=True,
        timeout=30
    )

    if "Success" in result.stdout:
        print(f"  [OK] Uninstalled successfully")
        return True
    elif "not installed" in result.stderr or "Unknown package" in result.stderr:
        print(f"  [INFO] NekoBox was not installed")
        return True
    else:
        print(f"  [WARN] Uninstall result: {result.stdout.strip()}")
        return False

def install_nekobox(device_id):
    """Install unified NekoBox APK"""
    print(f"  [INSTALL] Installing unified NekoBox APK...")

    result = subprocess.run(
        [r"C:\Program Files\Laixi\tools\platform-tools\adb.exe", "-s", device_id,
         "install", "-r", APK_PATH],
        capture_output=True,
        text=True,
        timeout=60
    )

    if "Success" in result.stdout:
        print(f"  [OK] Installed successfully")
        return True
    else:
        print(f"  [ERROR] Install failed: {result.stdout.strip()}")
        return False

def verify_installation(device_id):
    """Verify NekoBox is installed"""
    result = subprocess.run(
        [r"C:\Program Files\Laixi\tools\platform-tools\adb.exe", "-s", device_id,
         "shell", "pm", "path", PACKAGE_NAME],
        capture_output=True,
        text=True,
        timeout=10
    )

    if "package:" in result.stdout:
        # Get version
        version_result = subprocess.run(
            [r"C:\Program Files\Laixi\tools\platform-tools\adb.exe", "-s", device_id,
             "shell", "dumpsys", "package", PACKAGE_NAME],
            capture_output=True,
            text=True,
            timeout=10
        )

        for line in version_result.stdout.split('\n'):
            if 'versionName' in line:
                version = line.strip().split('=')[1] if '=' in line else 'Unknown'
                print(f"  [VERIFY] NekoBox {version} installed")
                return True

        print(f"  [VERIFY] NekoBox installed (version unknown)")
        return True
    else:
        print(f"  [ERROR] NekoBox not found after installation!")
        return False

def process_device(device_id):
    """Uninstall old + Install new NekoBox"""
    print(f"\n[START] Device: {device_id}")
    print("="*60)

    # Step 1: Uninstall
    if not uninstall_nekobox(device_id):
        print(f"  [WARN] Uninstall had issues, continuing anyway...")

    time.sleep(1)

    # Step 2: Install
    if not install_nekobox(device_id):
        print(f"  [FAILED] Installation failed!")
        return False

    time.sleep(1)

    # Step 3: Verify
    if not verify_installation(device_id):
        print(f"  [FAILED] Verification failed!")
        return False

    print(f"  [SUCCESS] {device_id} complete!")
    return True

def main():
    """Reinstall NekoBox on all devices"""
    devices = get_connected_devices()

    if not devices:
        print("[ERROR] No devices connected!")
        return

    print(f"[INFO] Found {len(devices)} device(s)")
    for i, device_id in enumerate(devices, 1):
        print(f"  {i}. {device_id}")

    print("\n" + "="*60)
    print("REINSTALLING UNIFIED NEKOBOX ON ALL DEVICES")
    print("="*60)
    print(f"APK: {APK_PATH}")
    print()

    success_count = 0
    failed_devices = []

    for i, device_id in enumerate(devices, 1):
        print(f"\n[{i}/{len(devices)}] Processing: {device_id}")

        if process_device(device_id):
            success_count += 1
        else:
            failed_devices.append(device_id)

        time.sleep(2)  # Delay between devices

    print("\n" + "="*60)
    print("SUMMARY")
    print("="*60)
    print(f"Total devices: {len(devices)}")
    print(f"SUCCESS: {success_count}")
    print(f"FAILED: {len(failed_devices)}")

    if failed_devices:
        print("\nFailed devices:")
        for device_id in failed_devices:
            print(f"  - {device_id}")
    else:
        print("\n[SUCCESS] All devices have unified NekoBox!")

if __name__ == "__main__":
    main()
