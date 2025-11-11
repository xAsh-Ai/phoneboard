"""
Test complete VPN connection workflow:
1. Profile creation
2. VPN connection (with dialog handling)
3. Connection verification

This tests the full automation from profile -> connection -> verification.
"""

import time
from src.nekobox.profile_creator import RobustNekoBoxAutomation
from src.nekobox.vpn_connector import VPNConnector
from src.nekobox.connection_verifier import ConnectionVerifier

# Test device
DEVICE_ID = "98891a424446354950"

# Proxy configuration (from proxy_assignments.json)
PROXY_CONFIG = {
    'server': '211.254.24.120',
    'port': 4020,
    'username': 'nicegolf',
    'password': '1234'
}


def main():
    print("\n" + "="*70)
    print("COMPLETE VPN WORKFLOW TEST")
    print("="*70 + "\n")

    print(f"Device: {DEVICE_ID}")
    print(f"Proxy: {PROXY_CONFIG['server']}:{PROXY_CONFIG['port']}")
    print(f"Username: {PROXY_CONFIG['username']}\n")

    # Phase 1: Create Profile
    print("\n" + "="*70)
    print("PHASE 1: CREATE NEKOBOX PROFILE")
    print("="*70 + "\n")

    automation = RobustNekoBoxAutomation(DEVICE_ID)

    profile_success = automation.create_socks5_profile(
        server=PROXY_CONFIG['server'],
        port=str(PROXY_CONFIG['port']),
        username=PROXY_CONFIG['username'],
        password=PROXY_CONFIG['password']
    )

    if not profile_success:
        print("\n[FAILED] Profile creation failed!")
        return False

    print("\n[SUCCESS] Profile created successfully")

    # Wait for profile to settle
    time.sleep(2)

    # Phase 2: Connect VPN
    print("\n" + "="*70)
    print("PHASE 2: CONNECT TO VPN")
    print("="*70 + "\n")

    connector = VPNConnector(DEVICE_ID)

    connect_success = connector.connect_profile(
        server=PROXY_CONFIG['server'],
        port=PROXY_CONFIG['port']
    )

    if not connect_success:
        print("\n[FAILED] VPN connection failed!")
        return False

    print("\n[SUCCESS] VPN connection initiated")

    # Wait for VPN to establish
    print("\n[WAIT] Waiting 10 seconds for VPN to establish...")
    time.sleep(10)

    # Phase 3: Verify Connection
    print("\n" + "="*70)
    print("PHASE 3: VERIFY CONNECTION")
    print("="*70 + "\n")

    verifier = ConnectionVerifier(DEVICE_ID)

    verification = verifier.comprehensive_check(PROXY_CONFIG, timeout=20)

    # Final Results
    print("\n" + "="*70)
    print("FINAL RESULTS")
    print("="*70 + "\n")

    print(f"Profile Created: {profile_success}")
    print(f"VPN Connected: {connect_success}")
    print(f"Connection Verified: {verification['overall_success']}")

    if verification['overall_success']:
        print(f"\nExternal IP: {verification['proxy_verification']['external_ip']}")
        print(f"Expected Server: {verification['proxy_verification']['expected_server']}")
        print(f"Latency: {verification['proxy_verification']['latency']:.2f}s")

    print("\n" + "="*70)
    if profile_success and connect_success and verification['overall_success']:
        print("TEST PASSED - Complete VPN workflow successful!")
    else:
        print("TEST FAILED - Some steps did not complete")
        if not profile_success:
            print("  - Profile creation failed")
        if not connect_success:
            print("  - VPN connection failed")
        if not verification['overall_success']:
            print("  - Connection verification failed")
            error = verification.get('proxy_verification', {}).get('error')
            if error:
                print(f"    Error: {error}")
    print("="*70 + "\n")

    return profile_success and connect_success and verification['overall_success']


if __name__ == "__main__":
    import sys
    try:
        success = main()
        sys.exit(0 if success else 1)
    except Exception as e:
        print(f"\n[ERROR] Test failed with exception: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
