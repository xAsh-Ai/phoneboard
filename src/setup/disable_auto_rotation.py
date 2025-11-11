"""
Disable Auto-Rotation on All Connected Android Devices

This script disables auto-rotation (accelerometer rotation) on all connected
Android devices using ADB commands. It locks the screen orientation to portrait mode.

Usage:
    python disable_auto_rotation.py
"""

import subprocess
import sys
import os


def get_adb_path():
    """Get the ADB executable path."""
    # Check for Laixi installation (Windows)
    laixi_adb = r"C:\Program Files\Laixi\tools\platform-tools\adb.exe"
    if os.path.exists(laixi_adb):
        return laixi_adb

    # Fallback to system PATH
    return "adb"


def run_command(cmd, capture_output=True):
    """Run a shell command and return the output."""
    try:
        if capture_output:
            result = subprocess.run(
                cmd,
                shell=True,
                capture_output=True,
                text=True,
                timeout=10
            )
            return result.returncode == 0, result.stdout.strip(), result.stderr.strip()
        else:
            result = subprocess.run(cmd, shell=True, timeout=10)
            return result.returncode == 0, "", ""
    except subprocess.TimeoutExpired:
        return False, "", "Command timed out"
    except Exception as e:
        return False, "", str(e)


def get_connected_devices(adb_path):
    """Get list of connected device serial numbers."""
    success, stdout, stderr = run_command(f'"{adb_path}" devices')

    if not success:
        print(f"[ERROR] Failed to get devices: {stderr}")
        return []

    devices = []
    for line in stdout.split('\n')[1:]:  # Skip header line
        line = line.strip()
        if line and '\t' in line:
            device_id, status = line.split('\t')
            if status == 'device':
                devices.append(device_id)

    return devices


def disable_auto_rotation(adb_path, device_id):
    """
    Disable auto-rotation on a specific device.

    This sets two system settings:
    1. accelerometer_rotation = 0 (disable auto-rotation)
    2. user_rotation = 0 (lock to portrait mode)
    """
    print(f"\nDevice: {device_id}")

    # Command 1: Disable accelerometer rotation
    cmd1 = f'"{adb_path}" -s {device_id} shell "content insert --uri content://settings/system --bind name:s:accelerometer_rotation --bind value:i:0"'
    success1, stdout1, stderr1 = run_command(cmd1)

    if success1:
        print("  [OK] Auto-rotation disabled")
    else:
        print(f"  [WARN] Failed to disable auto-rotation: {stderr1}")

    # Command 2: Lock to portrait mode (user_rotation = 0)
    cmd2 = f'"{adb_path}" -s {device_id} shell "settings put system user_rotation 0"'
    success2, stdout2, stderr2 = run_command(cmd2)

    if success2:
        print("  [OK] Screen locked to portrait mode")
    else:
        print(f"  [WARN] Failed to lock orientation: {stderr2}")

    return success1 and success2


def main():
    """Main execution function."""
    print("=" * 60)
    print("Disable Auto-Rotation on All Devices")
    print("=" * 60)

    # Get ADB path
    adb_path = get_adb_path()
    print(f"\nUsing ADB: {adb_path}")

    # Check ADB availability
    success, _, _ = run_command(f'"{adb_path}" version')
    if not success:
        print("[ERROR] ADB not found or not working!")
        print("Please ensure ADB is installed and in your PATH.")
        sys.exit(1)

    # Get connected devices
    devices = get_connected_devices(adb_path)

    if not devices:
        print("\n[ERROR] No devices connected!")
        print("Please connect devices via USB and ensure USB debugging is enabled.")
        sys.exit(1)

    print(f"\n[OK] Found {len(devices)} connected device(s)")

    # Disable auto-rotation on all devices
    print("\n" + "=" * 60)
    print("Applying Settings...")
    print("=" * 60)

    success_count = 0
    fail_count = 0

    for device_id in devices:
        if disable_auto_rotation(adb_path, device_id):
            success_count += 1
        else:
            fail_count += 1

    # Summary
    print("\n" + "=" * 60)
    print("Summary")
    print("=" * 60)
    print(f"[OK] Success: {success_count}/{len(devices)} devices")
    if fail_count > 0:
        print(f"[ERROR] Failed: {fail_count}/{len(devices)} devices")
    print("\nAuto-rotation is now disabled on all successful devices.")
    print("Screens are locked to portrait mode (0 degree rotation).")


if __name__ == "__main__":
    main()