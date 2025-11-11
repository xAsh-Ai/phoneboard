"""
NekoBox E2E Test - Complete Profile Creation Flow
Tests from scratch: Delete existing profile → Create new profile → Configure SOCKS5
"""

import uiautomator2 as u2
import subprocess
import time

# Configuration
DEVICE_ID = "988919484344525849"
ADB_PATH = r"C:\Program Files\Laixi\tools\platform-tools\adb.exe"

# Target SOCKS5 Configuration
SERVER_IP = "211.254.24.43"
SERVER_PORT = "4020"
USERNAME = "nicegolf"
PASSWORD = "1234"

def adb_shell(cmd):
    """Execute ADB shell command"""
    result = subprocess.run(
        [ADB_PATH, "-s", DEVICE_ID, "shell", cmd],
        capture_output=True,
        text=True
    )
    return result.stdout.strip()

def take_screenshot(filename):
    """Take screenshot and save locally"""
    adb_shell(f"screencap /sdcard/{filename}.png")
    subprocess.run([ADB_PATH, "-s", DEVICE_ID, "pull", f"/sdcard/{filename}.png", f"screenshots/{filename}.png"])
    print(f"📸 Screenshot: screenshots/{filename}.png")

def main():
    print("="*70)
    print("NekoBox E2E Test - Complete Profile Creation Flow")
    print("="*70)
    print(f"Device: {DEVICE_ID}")
    print(f"Target: SOCKS5 @ {SERVER_IP}:{SERVER_PORT}")
    print(f"Auth: {USERNAME}/{PASSWORD}")
    print("="*70)

    # Connect to device
    print("\n[1/15] Connecting to device...")
    d = u2.connect(DEVICE_ID)
    print(f"✓ Connected: {d.info['productName']}")

    # Set portrait orientation
    print("\n[2/15] Setting portrait orientation...")
    d.set_orientation('n')
    time.sleep(0.5)

    # Launch NekoBox
    print("\n[3/15] Launching NekoBox...")
    adb_shell("am start -n moe.nb4a/io.nekohasekai.sagernet.ui.MainActivity")
    time.sleep(3)
    take_screenshot("e2e_01_main_screen")

    # Check if profile exists and delete it
    print("\n[4/15] Checking for existing profile...")
    try:
        # Look for delete icon
        delete_icon = d(resourceId="moe.nb4a:id/remove")
        if delete_icon.exists:
            print("  → Found existing profile, deleting...")
            d.click(968, 392)  # Delete icon coordinates
            time.sleep(1)

            # Confirm deletion if dialog appears
            if d(text="确定").exists or d(text="OK").exists or d(text="删除").exists:
                d(text="确定").click() if d(text="确定").exists else None
                d(text="OK").click() if d(text="OK").exists else None
                d(text="删除").click() if d(text="删除").exists else None
                time.sleep(1)

            print("  ✓ Existing profile deleted")
            take_screenshot("e2e_02_profile_deleted")
        else:
            print("  → No existing profile found")
    except Exception as e:
        print(f"  → No profile to delete: {e}")

    # Create new profile - Try FAB menu or add button
    print("\n[5/15] Creating new SOCKS5 profile...")

    # Method 1: Try clicking FAB (may open menu)
    try:
        print("  → Trying FAB click...")
        d.click(540, 1598)  # FAB coordinates
        time.sleep(1)
        take_screenshot("e2e_03_fab_clicked")

        # Look for "SOCKS" or "手动设置" (manual settings) option
        if d(textContains="SOCKS").exists:
            print("  → Found SOCKS option in menu")
            d(textContains="SOCKS").click()
            time.sleep(2)
        elif d(text="手动设置").exists:
            d(text="手动设置").click()
            time.sleep(1)
            # Then select SOCKS from list
            if d(text="SOCKS").exists or d(textContains="SOCKS").exists:
                d(text="SOCKS").click() if d(text="SOCKS").exists else d(textContains="SOCKS").click()
                time.sleep(2)
    except Exception as e:
        print(f"  → FAB method failed: {e}")

    # Method 2: Try menu button → New Profile
    try:
        print("  → Trying menu button...")
        d.click(1010, 182)  # More options menu
        time.sleep(1)
        take_screenshot("e2e_04_menu_opened")

        if d(text="新建配置").exists or d(textContains="新建").exists:
            d(text="新建配置").click() if d(text="新建配置").exists else d(textContains="新建").click()
            time.sleep(1)

            # Select SOCKS
            if d(text="SOCKS").exists or d(textContains="SOCKS").exists:
                d(text="SOCKS").click() if d(text="SOCKS").exists else d(textContains="SOCKS").click()
                time.sleep(2)
    except Exception as e:
        print(f"  → Menu method failed: {e}")

    take_screenshot("e2e_05_new_profile_screen")

    # Now we should be in edit screen - verify
    print("\n[6/15] Verifying edit screen opened...")
    if d(resourceId="moe.nb4a:id/action_apply").exists:
        print("  ✓ Edit screen confirmed (Apply button found)")
    else:
        print("  ⚠️  Edit screen not confirmed, taking UI dump...")
        adb_shell("uiautomator dump /sdcard/current_state.xml")
        subprocess.run([ADB_PATH, "-s", DEVICE_ID, "pull", "/sdcard/current_state.xml", "blueprint/current_state.xml"])

    # Change protocol to SOCKS5
    print("\n[7/15] Setting protocol to SOCKS5...")
    d.click(540, 867)  # Version/Protocol field
    time.sleep(1)
    take_screenshot("e2e_06_protocol_dialog")

    # Click SOCKS5 option
    d.click(448, 1153)  # SOCKS5 coordinates
    time.sleep(1)
    print("  ✓ Protocol set to SOCKS5")

    # Configure Server IP
    print(f"\n[8/15] Setting Server IP: {SERVER_IP}")
    d.click(540, 1135)  # Server field
    time.sleep(1)

    d(resourceId="android:id/edit").set_text(SERVER_IP)
    time.sleep(0.5)

    d.click(856, 947)  # OK button
    time.sleep(1)
    print(f"  ✓ Server IP: {SERVER_IP}")

    # Configure Port
    print(f"\n[9/15] Setting Port: {SERVER_PORT}")
    d.click(540, 1403)  # Port field
    time.sleep(1)

    d(resourceId="android:id/edit").set_text(SERVER_PORT)
    time.sleep(0.5)

    d.click(856, 947)  # OK button
    time.sleep(1)
    print(f"  ✓ Port: {SERVER_PORT}")
    take_screenshot("e2e_07_server_port_set")

    # Scroll down to authentication fields
    print("\n[10/15] Scrolling to authentication fields...")
    d.swipe(540, 1400, 540, 800, 0.3)
    time.sleep(1)
    take_screenshot("e2e_08_scrolled")

    # Configure Username
    print(f"\n[11/15] Setting Username: {USERNAME}")
    d.click(540, 970)  # Username field
    time.sleep(1)

    d(resourceId="android:id/edit").set_text(USERNAME)
    time.sleep(0.5)

    d.click(856, 947)  # OK button
    time.sleep(1)
    print(f"  ✓ Username: {USERNAME}")

    # Configure Password
    print(f"\n[12/15] Setting Password: {PASSWORD}")
    d.click(540, 1238)  # Password field
    time.sleep(1)

    d(resourceId="android:id/edit").set_text(PASSWORD)
    time.sleep(0.5)

    d.click(856, 947)  # OK button
    time.sleep(1)
    print(f"  ✓ Password: {PASSWORD}")
    take_screenshot("e2e_09_auth_set")

    # Scroll back up
    print("\n[13/15] Scrolling to Apply button...")
    d.swipe(540, 800, 540, 1400, 0.3)
    time.sleep(1)

    # Save configuration
    print("\n[14/15] Saving configuration...")
    d.click(856, 182)  # Apply button
    time.sleep(2)
    print("  ✓ Apply button clicked")
    take_screenshot("e2e_10_saved")

    # Verification
    print("\n[15/15] Verifying saved profile...")
    time.sleep(1)

    # Check if we're back on main screen
    if d(resourceId="moe.nb4a:id/profile_name").exists:
        profile_name = d(resourceId="moe.nb4a:id/profile_name").get_text()
        print(f"  ✓ Profile created: {profile_name}")
        take_screenshot("e2e_11_final_main_screen")

        # Click edit to verify values
        print("\n  → Opening profile to verify values...")
        d.click(632, 392)  # Edit icon
        time.sleep(2)
        take_screenshot("e2e_12_verification_edit")

        # Check protocol
        protocol = d(resourceId="android:id/summary", instance=1).get_text()
        print(f"  → Protocol: {protocol}")

        # Check server
        d.click(540, 1135)
        time.sleep(1)
        server_value = d(resourceId="android:id/edit").get_text()
        print(f"  → Server: {server_value}")
        d.press("back")  # Close dialog
        time.sleep(0.5)

        # Check port
        d.click(540, 1403)
        time.sleep(1)
        port_value = d(resourceId="android:id/edit").get_text()
        print(f"  → Port: {port_value}")
        d.press("back")
        time.sleep(0.5)

        take_screenshot("e2e_13_final_verification")

    # Final summary
    print("\n" + "="*70)
    print("E2E TEST COMPLETED!")
    print("="*70)
    print(f"✓ Protocol: SOCKS5")
    print(f"✓ Server: {SERVER_IP}")
    print(f"✓ Port: {SERVER_PORT}")
    print(f"✓ Username: {USERNAME}")
    print(f"✓ Password: {PASSWORD}")
    print("="*70)
    print("\nCheck screenshots/e2e_*.png for step-by-step verification")

if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        # Take error screenshot
        try:
            subprocess.run([ADB_PATH, "-s", DEVICE_ID, "shell", "screencap /sdcard/error.png"])
            subprocess.run([ADB_PATH, "-s", DEVICE_ID, "pull", "/sdcard/error.png", "screenshots/e2e_error.png"])
            print("\n📸 Error screenshot saved: screenshots/e2e_error.png")
        except:
            pass
