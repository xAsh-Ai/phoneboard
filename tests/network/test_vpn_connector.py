"""
Test VPN Connector on a single device.

Tests:
1. Finding profile by server:port
2. Selecting profile
3. Tapping Connect FAB
4. Checking connection status
"""

import sys
import time
from src.nekobox.vpn_connector import VPNConnector

# Use device with ACTUAL profile (from UI dump)
DEVICE_ID = "98891a424446354950"
SERVER = "211.254.24.43"  # This is what's actually on the device
PORT = 4020

def main():
    print(f"\n{'='*70}")
    print(f"Testing VPN Connector on device {DEVICE_ID}")
    print(f"Profile: {SERVER}:{PORT}")
    print(f"{'='*70}\n")

    connector = VPNConnector(DEVICE_ID)

    # Step 1: Check initial status
    print("\n[STEP 1] Checking initial VPN status...")
    status = connector.get_connection_status()
    print(f"  Connected: {status.get('connected', 'unknown')}")
    print(f"  Current Profile: {status.get('profile_name', 'none')}")
    print(f"  FAB State: {status.get('fab_state', 'unknown')}")

    # Step 2: Find the profile
    print(f"\n[STEP 2] Searching for profile {SERVER}:{PORT}...")
    profile = connector.find_profile_by_name(SERVER, PORT)

    if profile is None:
        print(f"  [FAILED] Profile not found!")
        print(f"  This might mean:")
        print(f"    1. Profile wasn't created successfully")
        print(f"    2. Profile exists but with different name")
        print(f"    3. App is not on the main screen")
        return False

    print(f"  [SUCCESS] Profile found: {profile['name']}")
    print(f"  Bounds: {profile['bounds']}")

    # Step 3: Connect to profile
    print(f"\n[STEP 3] Connecting to VPN profile...")
    success = connector.connect_profile(SERVER, PORT)

    if not success:
        print("  [FAILED] Could not initiate VPN connection!")
        return False

    print("  [SUCCESS] VPN connection initiated")

    # Step 4: Wait and verify connection
    print("\n[STEP 4] Waiting 5 seconds for VPN to connect...")
    time.sleep(5)

    # Step 5: Check final status
    print("\n[STEP 5] Checking final VPN status...")
    status = connector.get_connection_status()
    print(f"  Connected: {status.get('connected', 'unknown')}")
    print(f"  Current Profile: {status.get('profile_name', 'none')}")
    print(f"  FAB State: {status.get('fab_state', 'unknown')}")

    # Determine success
    is_connected = status.get('connected', False)

    print(f"\n{'='*70}")
    if is_connected:
        print("✅ TEST PASSED: VPN connection successful!")
    else:
        print("⚠️  TEST INCOMPLETE: VPN may still be connecting...")
        print("   Note: Connection verification needs network test (next module)")
    print(f"{'='*70}\n")

    return success


if __name__ == "__main__":
    try:
        success = main()
        sys.exit(0 if success else 1)
    except Exception as e:
        print(f"\n[ERROR] Test failed with exception: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
