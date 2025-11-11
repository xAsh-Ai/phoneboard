#!/usr/bin/env python3
"""
Test all 16 proxy servers on Android device via NekoBox
"""

import subprocess
import time
import re

# All 16 proxy servers
PROXIES = [
    ("211.241.190.9", 5009),
    ("211.254.24.120", 4020),
    ("211.254.24.43", 4043),
    ("211.254.24.61", 4061),
    ("211.254.24.98", 4098),
    ("211.254.26.175", 5075),
    ("211.254.28.68", 5068),
    ("211.254.38.140", 2040),
    ("211.254.52.150", 2050),
    ("211.254.60.16", 2016),
    ("211.254.69.212", 2012),
    ("211.254.70.135", 2035),
    ("211.254.70.227", 3027),
    ("211.254.70.242", 3042),
    ("211.254.72.66", 3066),
    ("211.254.74.11", 3111),
]

USERNAME = "nicegolf"
PASSWORD = "1234"
DEVICE_ID = "988919484344525849"

def adb_command(device_id, cmd):
    """Execute ADB command"""
    full_cmd = f'adb -s {device_id} shell "{cmd}"'
    result = subprocess.run(full_cmd, shell=True, capture_output=True, text=True)
    return result.stdout.strip()

def create_nekobox_profile(device_id, server, port):
    """Create NekoBox SOCKS5 profile via UI automation"""
    print(f"Creating profile for {server}:{port}...")

    # Open NekoBox
    adb_command(device_id, "am start -n moe.nb4a/io.nekohasekai.sagernet.ui.MainActivity")
    time.sleep(2)

    # Delete existing profile (if any)
    adb_command(device_id, "input tap 968 392")
    time.sleep(1)

    # Menu -> Add server -> Manual input -> SOCKS
    adb_command(device_id, "input tap 1010 182")
    time.sleep(1)
    adb_command(device_id, "input tap 667 210")
    time.sleep(1)
    adb_command(device_id, "input tap 681 882")
    time.sleep(1)
    adb_command(device_id, "input tap 737 363")  # SOCKS
    time.sleep(2)

    # Enter server
    adb_command(device_id, f"input tap 540 1135")
    time.sleep(1)
    adb_command(device_id, f"input text '{server}'")
    adb_command(device_id, "input tap 856 947")  # OK
    time.sleep(1)

    # Enter port
    adb_command(device_id, "input tap 540 1403")
    time.sleep(1)
    adb_command(device_id, f"input text '{port}'")
    adb_command(device_id, "input tap 856 947")  # OK
    time.sleep(1)

    # Scroll and enter username
    adb_command(device_id, "input swipe 540 1500 540 800 300")
    time.sleep(1)
    adb_command(device_id, "input tap 540 970")
    time.sleep(1)
    adb_command(device_id, f"input text '{USERNAME}'")
    adb_command(device_id, "input tap 856 947")  # OK
    time.sleep(1)

    # Scroll and enter password
    adb_command(device_id, "input swipe 540 1500 540 800 300")
    time.sleep(1)
    adb_command(device_id, "input tap 540 1238")
    time.sleep(1)
    adb_command(device_id, f"input text '{PASSWORD}'")
    adb_command(device_id, "input tap 856 947")  # OK
    time.sleep(1)

    # Save profile
    adb_command(device_id, "input tap 856 182")  # Apply
    time.sleep(2)

def connect_vpn(device_id):
    """Connect VPN"""
    print("Connecting VPN...")
    adb_command(device_id, "input tap 540 1598")  # FAB button
    time.sleep(5)

def check_vpn_status(device_id):
    """Check if VPN is connected"""
    # Check tun0 interface
    result = adb_command(device_id, "ip addr show tun0 2>&1")

    if "UP" in result and "LOWER_UP" in result:
        return "CONNECTED"
    elif "DOWN" in result:
        return "DOWN"
    else:
        return "NOT_FOUND"

def test_network(device_id):
    """Test network connectivity by opening browser"""
    print("Testing network...")
    adb_command(device_id, "am start -a android.intent.action.VIEW -d https://ipinfo.io/ip")
    time.sleep(5)

    # Take screenshot
    subprocess.run(f'adb -s {device_id} exec-out screencap -p > test_result.png', shell=True)
    return "test_result.png"

def main():
    print("=" * 60)
    print("Testing all 16 proxy servers on Android device")
    print("=" * 60)

    results = []

    for i, (server, port) in enumerate(PROXIES, 1):
        print(f"\n[{i}/16] Testing {server}:{port}")
        print("-" * 60)

        try:
            # Create profile
            create_nekobox_profile(DEVICE_ID, server, port)

            # Connect VPN
            connect_vpn(DEVICE_ID)

            # Check status
            status = check_vpn_status(DEVICE_ID)
            print(f"VPN Status: {status}")

            # Test network
            screenshot = test_network(DEVICE_ID)

            # Simple check - if VPN is UP, consider it working
            if status == "CONNECTED":
                result = "✅ SUCCESS"
            else:
                result = "❌ FAILED"

            results.append((server, port, result, status))
            print(f"Result: {result}")

        except Exception as e:
            print(f"Error: {e}")
            results.append((server, port, "❌ ERROR", str(e)))

        # Disconnect VPN before next test
        adb_command(DEVICE_ID, "input tap 540 1411")  # Stop button
        time.sleep(2)

    # Print summary
    print("\n" + "=" * 60)
    print("SUMMARY - All 16 Proxy Servers")
    print("=" * 60)

    working_proxies = []
    for server, port, result, status in results:
        print(f"{server}:{port:5d} - {result} ({status})")
        if "SUCCESS" in result:
            working_proxies.append((server, port))

    print("\n" + "=" * 60)
    print(f"Working proxies: {len(working_proxies)}/16")
    print("=" * 60)

    if working_proxies:
        print("\nWorking proxy list:")
        for server, port in working_proxies:
            print(f"  - {server}:{port}")

if __name__ == "__main__":
    main()
