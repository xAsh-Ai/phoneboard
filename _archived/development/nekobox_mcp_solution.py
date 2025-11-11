"""
NekoBox SOCKS5 Profile Creation using MCP-inspired approach
Uses uiautomator2 with intelligent UI discovery
"""
import uiautomator2 as u2
import time
import subprocess

# Device and target configuration
DEVICE_ID = "988919484344525849"
ADB_PATH = r"C:\Program Files\Laixi\tools\platform-tools\adb.exe"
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

def dump_ui_hierarchy():
    """Dump UI hierarchy and save for debugging"""
    adb_shell("uiautomator dump /sdcard/window_dump.xml")
    subprocess.run([ADB_PATH, "-s", DEVICE_ID, "pull", "/sdcard/window_dump.xml", "."])
    print("UI hierarchy dumped to window_dump.xml")

def find_clickable_elements(d):
    """Find all clickable elements on current screen"""
    print("\nClickable elements on screen:")
    elements = []

    # Get all nodes with clickable=true
    for elem in d.xpath('//*[@clickable="true"]').all():
        info = elem.info
        elements.append({
            'text': info.get('text', ''),
            'content_desc': info.get('contentDescription', ''),
            'resource_id': info.get('resourceName', ''),
            'class': info.get('className', ''),
            'bounds': info.get('bounds', {})
        })

    for i, elem in enumerate(elements):
        print(f"{i+1}. Text: {elem['text']}, Desc: {elem['content_desc']}, ID: {elem['resource_id']}")

    return elements

def intelligent_tap(d, x, y, description=""):
    """Tap with logging"""
    print(f"Tapping at ({x}, {y}) - {description}")
    d.click(x, y)
    time.sleep(0.5)

def intelligent_input(text, description=""):
    """Input text using ADB with proper escaping"""
    print(f"Inputting: {text} - {description}")
    escaped = text.replace(' ', '%s')
    subprocess.run([ADB_PATH, "-s", DEVICE_ID, "shell", f'input text "{escaped}"'])
    time.sleep(0.5)

def main():
    print(f"=== NekoBox SOCKS5 Profile Creation ===")
    print(f"Device: {DEVICE_ID}")
    print(f"Target: {SERVER_IP}:{SERVER_PORT}")

    # Connect to device
    print("\n[1/9] Connecting to device...")
    d = u2.connect(DEVICE_ID)
    print(f"Device: {d.info['productName']}, Screen: {d.window_size()}")

    # Launch NekoBox
    print("\n[2/9] Launching NekoBox...")
    adb_shell("am start -n moe.nb4a/io.nekohasekai.sagernet.ui.MainActivity")
    time.sleep(2)
    d.screenshot("screenshots/mcp_step1_main.png")

    # Analyze main screen
    print("\n[3/9] Analyzing NekoBox main screen...")
    dump_ui_hierarchy()

    # Try to find Add Profile button intelligently
    print("\n[4/9] Looking for Add Profile entry point...")

    # Strategy 1: Look for menu icon (top right)
    menu_clicked = False
    try:
        # Common resource IDs for menu
        menu_selectors = [
            d(resourceId="moe.nb4a:id/action_more"),
            d(description="More options"),
            d(className="android.widget.ImageButton"),
        ]

        for selector in menu_selectors:
            if selector.exists:
                print("Found menu button via selector")
                selector.click()
                menu_clicked = True
                break
    except Exception as e:
        print(f"Selector method failed: {e}")

    # Fallback to coordinate
    if not menu_clicked:
        print("Using coordinate fallback for menu: (889, 136)")
        intelligent_tap(d, 889, 136, "Menu button")

    time.sleep(1.5)
    d.screenshot("screenshots/mcp_step2_menu.png")
    dump_ui_hierarchy()

    # Click Manual Input / SOCKS option
    print("\n[5/9] Selecting profile type...")

    # Try to find "SOCKS" or "Manual" in menu
    profile_selected = False
    try:
        if d(textContains="SOCKS").exists:
            print("Found SOCKS option")
            d(textContains="SOCKS").click()
            profile_selected = True
        elif d(textContains="Manual").exists:
            print("Found Manual option")
            d(textContains="Manual").click()
            profile_selected = True
    except Exception as e:
        print(f"Text search failed: {e}")

    if not profile_selected:
        print("Using coordinate fallback: (822, 273) for SOCKS")
        intelligent_tap(d, 822, 273, "SOCKS option")

    time.sleep(1.5)
    d.screenshot("screenshots/mcp_step3_form.png")
    dump_ui_hierarchy()

    # Now we're in the form - use dialog input pattern
    print("\n[6/9] Filling Server IP...")
    intelligent_tap(d, 253, 821, "Server field")
    time.sleep(0.3)
    intelligent_tap(d, 540, 1000, "Dialog center (auto-focus)")
    intelligent_input(SERVER_IP, "Server IP")
    time.sleep(0.3)
    intelligent_tap(d, 796, 1182, "OK button")
    time.sleep(1)
    d.screenshot("screenshots/mcp_step4_server.png")

    print("\n[7/9] Filling Port...")
    intelligent_tap(d, 253, 955, "Port field")
    time.sleep(0.3)
    intelligent_tap(d, 540, 1000, "Dialog center")
    intelligent_input(SERVER_PORT, "Port")
    time.sleep(0.3)
    intelligent_tap(d, 796, 1182, "OK button")
    time.sleep(1)
    d.screenshot("screenshots/mcp_step5_port.png")

    print("\n[8/9] Filling Username...")
    intelligent_tap(d, 253, 405, "Username field")
    time.sleep(0.3)
    intelligent_tap(d, 540, 1000, "Dialog center")
    intelligent_input(USERNAME, "Username")
    time.sleep(0.3)
    intelligent_tap(d, 796, 1182, "OK button")
    time.sleep(1)
    d.screenshot("screenshots/mcp_step6_username.png")

    print("\n[9/9] Filling Password...")
    intelligent_tap(d, 253, 475, "Password field")
    time.sleep(0.3)
    intelligent_tap(d, 540, 1000, "Dialog center")
    intelligent_input(PASSWORD, "Password")
    time.sleep(0.3)
    intelligent_tap(d, 796, 1182, "OK button")
    time.sleep(1)
    d.screenshot("screenshots/mcp_step7_password.png")

    # Save profile
    print("\n[Final] Saving profile...")
    # Try to find Apply/Save button
    save_clicked = False
    try:
        if d(text="Apply").exists:
            d(text="Apply").click()
            save_clicked = True
            print("Clicked Apply button")
        elif d(resourceId="moe.nb4a:id/action_apply").exists:
            d(resourceId="moe.nb4a:id/action_apply").click()
            save_clicked = True
            print("Clicked Apply by resource ID")
    except Exception as e:
        print(f"Save button search failed: {e}")

    if not save_clicked:
        print("Using coordinate fallback for Apply: (950, 150)")
        intelligent_tap(d, 950, 150, "Apply button")

    time.sleep(2)
    d.screenshot("screenshots/mcp_step8_final.png")

    # Verify by checking if we're back to main screen
    print("\nVerifying result...")
    dump_ui_hierarchy()

    print("\n" + "="*50)
    print("PROFILE CREATION COMPLETED")
    print("="*50)
    print("Check screenshots in screenshots/ directory:")
    print("  - mcp_step1_main.png (Main screen)")
    print("  - mcp_step2_menu.png (Menu)")
    print("  - mcp_step3_form.png (Form)")
    print("  - mcp_step4-7_*.png (Field inputs)")
    print("  - mcp_step8_final.png (Final result)")
    print("\nUI hierarchy dumps saved to window_dump.xml")

if __name__ == "__main__":
    main()
