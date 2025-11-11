#!/usr/bin/env python3
"""
Parallel deployment of NekoBox SOCKS5 profiles to all devices
"""

import subprocess
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

# ADB path
adb = r"C:\Program Files\Laixi\tools\platform-tools\adb.exe"

# Profile configuration
PROFILE_CONFIG = {
    'server': '211.254.24.43',
    'port': '4020',
    'username': 'nicegolf',
    'password': '1234'
}

def get_connected_devices():
    """Get list of connected Android devices"""
    result = subprocess.run(
        [adb, "devices"],
        capture_output=True,
        text=True,
        timeout=10
    )

    devices = []
    for line in result.stdout.strip().split('\n')[1:]:
        if '\tdevice' in line:
            device_id = line.split('\t')[0]
            devices.append(device_id)

    return devices

def deploy_to_device(device_id):
    """Deploy profile to a single device"""
    try:
        print(f"[{device_id}] Starting deployment...")

        # Run create_profile_with_autoconfirm.py with device_id argument
        result = subprocess.run(
            ['python', 'create_profile_with_autoconfirm.py', device_id],
            capture_output=True,
            text=True,
            timeout=120
        )

        # Check for success indicators in output
        output = result.stdout + result.stderr

        if "SUCCESS" in output or "Profile created" in output:
            print(f"[{device_id}] SUCCESS")
            return (device_id, True, "Profile created successfully")
        else:
            print(f"[{device_id}] FAILED")
            return (device_id, False, output[-200:])  # Last 200 chars

    except subprocess.TimeoutExpired:
        print(f"[{device_id}] TIMEOUT")
        return (device_id, False, "Timeout after 120 seconds")
    except Exception as e:
        print(f"[{device_id}] ERROR: {e}")
        return (device_id, False, str(e))

def main():
    print("=" * 60)
    print("PARALLEL NEKOBOX PROFILE DEPLOYMENT")
    print("=" * 60)

    # Get connected devices
    devices = get_connected_devices()
    print(f"\n[INFO] Found {len(devices)} device(s)")
    for i, device_id in enumerate(devices, 1):
        print(f"  {i}. {device_id}")

    if not devices:
        print("\n[ERROR] No devices found!")
        return

    print(f"\n[INFO] Deploying to {len(devices)} devices in parallel...")
    print(f"[CONFIG] Server: {PROFILE_CONFIG['server']}:{PROFILE_CONFIG['port']}")
    print(f"[CONFIG] Username: {PROFILE_CONFIG['username']}")
    print("-" * 60)

    start_time = time.time()

    # Deploy to all devices in parallel
    results = []
    with ThreadPoolExecutor(max_workers=len(devices)) as executor:
        futures = {executor.submit(deploy_to_device, device_id): device_id
                   for device_id in devices}

        for future in as_completed(futures):
            device_id, success, message = future.result()
            results.append((device_id, success, message))

    elapsed = time.time() - start_time

    # Summary
    print("\n" + "=" * 60)
    print("DEPLOYMENT SUMMARY")
    print("=" * 60)

    success_count = sum(1 for _, success, _ in results if success)
    fail_count = len(results) - success_count

    print(f"Total devices: {len(devices)}")
    print(f"Successful: {success_count}")
    print(f"Failed: {fail_count}")
    print(f"Time taken: {elapsed:.1f} seconds")

    if fail_count > 0:
        print("\n[FAILED DEVICES]")
        for device_id, success, message in results:
            if not success:
                print(f"  - {device_id}: {message}")

    print("=" * 60)

if __name__ == "__main__":
    main()
