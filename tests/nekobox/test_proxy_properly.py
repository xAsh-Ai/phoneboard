#!/usr/bin/env python3
"""
Properly test proxy servers one by one on Android device
"""

import subprocess
import time
import json
import sys

# Force unbuffered output
sys.stdout = open(sys.stdout.fileno(), mode='w', buffering=1)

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

def adb(cmd):
    """Execute ADB command"""
    full_cmd = f'adb -s {DEVICE_ID} shell "{cmd}"'
    result = subprocess.run(full_cmd, shell=True, capture_output=True, text=True, timeout=30, encoding='utf-8', errors='ignore')
    return result.stdout.strip()

def adb_tap(x, y):
    """Tap at coordinates"""
    adb(f"input tap {x} {y}")

def adb_text(text):
    """Input text"""
    adb(f"input text '{text}'")

def adb_keyevent(event):
    """Press key"""
    adb(f"input keyevent {event}")

def clear_field_and_input(text):
    """Clear field completely and input new text"""
    # Select all and delete
    adb("input keyevent KEYCODE_MOVE_END")
    for _ in range(30):  # Delete up to 30 characters
        adb("input keyevent KEYCODE_DEL")
    time.sleep(0.3)
    # Input new text
    adb_text(text)
    time.sleep(0.5)

def create_socks5_profile(server, port):
    """Create SOCKS5 profile"""
    print(f"  Creating profile: {server}:{port}")

    # Open NekoBox
    adb("am start -n moe.nb4a/io.nekohasekai.sagernet.ui.MainActivity")
    time.sleep(2)

    # Delete existing profile if any
    adb_tap(968, 392)
    time.sleep(1)

    # Menu -> Add server configuration -> Manual input -> SOCKS
    adb_tap(1010, 182)
    time.sleep(1)
    adb_tap(667, 210)
    time.sleep(1)
    adb_tap(681, 882)
    time.sleep(1)
    adb_tap(737, 363)  # SOCKS
    time.sleep(2)

    # Server field
    adb_tap(540, 1135)
    time.sleep(1)
    clear_field_and_input(server)
    adb_tap(856, 947)  # OK
    time.sleep(1)

    # Port field
    adb_tap(540, 1403)
    time.sleep(1)
    clear_field_and_input(str(port))
    adb_tap(856, 947)  # OK
    time.sleep(1)

    # Scroll to username
    adb("input swipe 540 1500 540 800 300")
    time.sleep(1)

    # Username field
    adb_tap(540, 970)
    time.sleep(1)
    clear_field_and_input(USERNAME)
    adb_tap(856, 947)  # OK
    time.sleep(1)

    # Scroll to password
    adb("input swipe 540 1500 540 800 300")
    time.sleep(1)

    # Password field
    adb_tap(540, 1238)
    time.sleep(1)
    clear_field_and_input(PASSWORD)
    adb_tap(856, 947)  # OK
    time.sleep(1)

    # Save profile
    adb_tap(856, 182)  # Apply button
    time.sleep(2)

def connect_vpn():
    """Connect VPN"""
    print("  Connecting VPN...")
    adb_tap(540, 1598)  # FAB connect button
    time.sleep(7)  # Wait for connection

def check_result():
    """Check connection result from UI"""
    print("  Checking result...")

    # Get UI dump
    adb("uiautomator dump")
    xml_content = adb("cat /sdcard/window_dump.xml")

    # Check for success indicators
    if "Success" in xml_content or "成功" in xml_content:
        # Check traffic
        if "KB" in xml_content or "MB" in xml_content:
            return "[OK] SUCCESS (with traffic)"
        return "[OK] SUCCESS"
    elif "0B/s" in xml_content or "0 B/s" in xml_content:
        return "[FAIL] FAILED (no traffic)"
    else:
        return "[UNKNOWN]"

def disconnect_vpn():
    """Disconnect VPN"""
    adb_tap(540, 1411)  # Stop button
    time.sleep(2)

def main():
    print("=" * 70)
    print("Testing All 16 Proxy Servers")
    print("=" * 70)
    print()

    results = []

    for i, (server, port) in enumerate(PROXIES, 1):
        print(f"[{i}/16] Testing {server}:{port}")
        print("-" * 70)

        try:
            # Create profile and connect
            create_socks5_profile(server, port)
            connect_vpn()

            # Check result
            result = check_result()
            results.append({
                "server": server,
                "port": port,
                "result": result
            })

            print(f"  Result: {result}")

            # Disconnect before next test
            disconnect_vpn()

        except Exception as e:
            print(f"  Error: {e}")
            results.append({
                "server": server,
                "port": port,
                "result": f"[ERROR] {str(e)}"
            })

        print()

    # Print summary
    print("=" * 70)
    print("SUMMARY")
    print("=" * 70)

    working = []
    failed = []

    for r in results:
        status_line = f"{r['server']}:{r['port']:5d} - {r['result']}"
        print(status_line)

        if "SUCCESS" in r['result']:
            working.append((r['server'], r['port']))
        else:
            failed.append((r['server'], r['port']))

    print()
    print("=" * 70)
    print(f"[OK] Working proxies: {len(working)}/16")
    print(f"[FAIL] Failed proxies: {len(failed)}/16")
    print("=" * 70)

    if working:
        print()
        print("Working proxy list:")
        for server, port in working:
            print(f"  {server}:{port}")

    # Save results to file
    with open("proxy_test_results.json", "w") as f:
        json.dump(results, f, indent=2)

    print()
    print("Results saved to: proxy_test_results.json")

if __name__ == "__main__":
    main()
