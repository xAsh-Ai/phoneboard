"""
Device 4950 NekoBox Profile Fix Script
Uses production-verified RobustNekoBoxAutomation (100% success rate)
"""

import sys
sys.path.insert(0, 'src')

from nekobox.profile_creator import RobustNekoBoxAutomation

def fix_device_4950():
    """Fix incorrect profile on device 4950"""

    device_id = "98891a424446354950"

    print("=" * 80)
    print(f"[FIX] Device 4950 NekoBox Profile Correction")
    print("=" * 80)

    print(f"\n[INFO] Target Configuration:")
    print(f"  - Server: 211.254.24.43:4020")
    print(f"  - Protocol: SOCKS5")
    print(f"  - Username: nicegolf")
    print(f"  - Password: 1234")

    print(f"\n[START] Initializing RobustNekoBoxAutomation...")
    automation = RobustNekoBoxAutomation(device_id)

    print(f"[DEPLOY] Creating SOCKS5 profile on device {device_id}...")
    success = automation.create_socks5_profile(
        server="211.254.24.43",
        port=4020,
        username="nicegolf",
        password="1234"
    )

    print("\n" + "=" * 80)
    if success:
        print("[SUCCESS] Profile created successfully!")
        print(f"[NEXT] Please verify in NekoBox app:")
        print(f"  Expected: 211.254.24.43:4020 (SOCKS5)")
    else:
        print("[FAILED] Profile creation failed")
        print("[DEBUG] Check logs and screenshots for details")
    print("=" * 80)

    return success

if __name__ == "__main__":
    result = fix_device_4950()
    sys.exit(0 if result else 1)
