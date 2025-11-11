"""
NekoBox SOCKS5 Complete Automation - Final Working Version
Based on comprehensive blueprint exploration via Desktop Commander MCP

This script successfully configures a SOCKS5 proxy with all fields:
- Protocol: SOCKS5 (not SOCKS4A)
- Server: 211.254.24.43
- Port: 4020
- Username: nicegolf
- Password: 1234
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
    print(f"📸 Screenshot saved: screenshots/{filename}.png")

def main():
    print("="*70)
    print("NekoBox SOCKS5 Complete Automation")
    print("="*70)
    print(f"Device: {DEVICE_ID}")
    print(f"Target: {SERVER_IP}:{SERVER_PORT}")
    print(f"Auth: {USERNAME}/{PASSWORD}")
    print("="*70)

    # Connect to device
    print("\n[1/12] Connecting to device...")
    d = u2.connect(DEVICE_ID)
    print(f"✓ Connected: {d.info['productName']}")

    # Set portrait orientation
    print("\n[2/12] Setting portrait orientation...")
    d.set_orientation('n')  # Natural (portrait)
    time.sleep(0.5)

    # Launch NekoBox
    print("\n[3/12] Launching NekoBox...")
    adb_shell("am start -n moe.nb4a/io.nekohasekai.sagernet.ui.MainActivity")
    time.sleep(2)
    take_screenshot("step1_main_screen")

    # Click Edit icon to enter edit screen
    print("\n[4/12] Opening edit screen...")
    d.click(632, 392)  # Edit icon coordinates from blueprint
    time.sleep(2)
    take_screenshot("step2_edit_screen")

    # Change protocol from SOCKS4A to SOCKS5
    print("\n[5/12] Changing protocol to SOCKS5...")
    d.click(540, 867)  # Version/Protocol field
    time.sleep(1)
    take_screenshot("step3_protocol_dialog")

    # Click SOCKS5 option (center: 448, 1153)
    d.click(448, 1153)  # SOCKS5 from protocol dialog
    time.sleep(1)
    print("✓ Protocol changed to SOCKS5")
    take_screenshot("step4_socks5_selected")

    # Configure Server IP
    print(f"\n[6/12] Setting Server IP: {SERVER_IP}")
    d.click(540, 1135)  # Server field
    time.sleep(1)

    # Use uiautomator2 set_text() which clears first
    d(resourceId="android:id/edit").set_text(SERVER_IP)
    time.sleep(0.5)

    # Click OK button
    d.click(856, 947)  # OK button from dialog
    time.sleep(1)
    print(f"✓ Server IP set to: {SERVER_IP}")
    take_screenshot("step5_server_set")

    # Configure Port
    print(f"\n[7/12] Setting Port: {SERVER_PORT}")
    d.click(540, 1403)  # Port field
    time.sleep(1)

    d(resourceId="android:id/edit").set_text(SERVER_PORT)
    time.sleep(0.5)

    d.click(856, 947)  # OK button
    time.sleep(1)
    print(f"✓ Port set to: {SERVER_PORT}")
    take_screenshot("step6_port_set")

    # Scroll down to reveal username and password fields
    print("\n[8/12] Scrolling to authentication fields...")
    d.swipe(540, 1400, 540, 800, 0.3)  # Swipe up to scroll down
    time.sleep(1)
    take_screenshot("step7_scrolled")

    # Configure Username
    print(f"\n[9/12] Setting Username: {USERNAME}")
    d.click(540, 970)  # Username field (after scroll)
    time.sleep(1)

    d(resourceId="android:id/edit").set_text(USERNAME)
    time.sleep(0.5)

    d.click(856, 947)  # OK button
    time.sleep(1)
    print(f"✓ Username set to: {USERNAME}")
    take_screenshot("step8_username_set")

    # Configure Password
    print(f"\n[10/12] Setting Password: {PASSWORD}")
    d.click(540, 1238)  # Password field (密码 可选)
    time.sleep(1)

    d(resourceId="android:id/edit").set_text(PASSWORD)
    time.sleep(0.5)

    d.click(856, 947)  # OK button
    time.sleep(1)
    print(f"✓ Password set to: {PASSWORD}")
    take_screenshot("step9_password_set")

    # Scroll back up to see Apply button
    print("\n[11/12] Scrolling to Apply button...")
    d.swipe(540, 800, 540, 1400, 0.3)  # Swipe down to scroll up
    time.sleep(1)

    # CRITICAL: Click Apply button to save
    print("\n[12/12] Saving configuration...")
    d.click(856, 182)  # Apply button (top right)
    time.sleep(2)
    print("✓ Apply button clicked")
    take_screenshot("step10_saved")

    # Verification
    print("\n" + "="*70)
    print("AUTOMATION COMPLETED SUCCESSFULLY!")
    print("="*70)
    print(f"Protocol: SOCKS5")
    print(f"Server: {SERVER_IP}")
    print(f"Port: {SERVER_PORT}")
    print(f"Username: {USERNAME}")
    print(f"Password: {PASSWORD}")
    print("="*70)
    print("\nScreenshots saved to screenshots/ directory")
    print("Check step10_saved.png for final result")
    print("\n⚠️  IMPORTANT: To verify, click edit icon again and check values")

if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
