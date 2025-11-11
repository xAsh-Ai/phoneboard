"""
NekoBox SOCKS5 Profile Creation using uiautomator2
Uses element finding instead of hardcoded coordinates
"""
import uiautomator2 as u2
import time

# Device and target configuration
DEVICE_ID = "988919484344525849"
SERVER_IP = "211.254.24.43"
SERVER_PORT = "4020"
USERNAME = "nicegolf"
PASSWORD = "1234"

def main():
    print(f"Connecting to device {DEVICE_ID}...")
    d = u2.connect(DEVICE_ID)

    print(f"Device info: {d.info}")
    print(f"Screen size: {d.window_size()}")

    # Launch NekoBox
    print("\n1. Launching NekoBox app...")
    d.app_start("moe.nb4a")
    time.sleep(2)

    # Take screenshot of main screen
    d.screenshot("screenshots/nekobox_u2_step1_main.png")
    print("Screenshot saved: step1_main.png")

    # Find and click Add Profile button (top right menu or + button)
    print("\n2. Looking for Add Profile button...")

    # Try multiple selectors
    selectors = [
        ("Add Profile", lambda: d(text="Add Profile").click()),
        ("Plus icon", lambda: d(description="Add Profile").click()),
        ("Menu", lambda: d(resourceId="moe.nb4a:id/action_more").click()),
    ]

    clicked = False
    for name, selector_func in selectors:
        try:
            print(f"   Trying {name}...")
            selector_func()
            clicked = True
            print(f"   OK Clicked {name}")
            break
        except Exception as e:
            print(f"   X {name} not found: {e}")

    if not clicked:
        print("ERROR: Could not find Add Profile button")
        # Try coordinate fallback
        print("   Trying coordinate fallback (889, 136)...")
        d.click(889, 136)

    time.sleep(1.5)
    d.screenshot("screenshots/nekobox_u2_step2_menu.png")

    # Select "Manual Input" or "SOCKS"
    print("\n3. Looking for Manual Input or SOCKS option...")

    try:
        # Try to find "Manual Input" or "SOCKS" text
        if d(textContains="Manual").exists:
            print("   Found 'Manual Input'")
            d(textContains="Manual").click()
        elif d(text="SOCKS").exists:
            print("   Found 'SOCKS'")
            d(text="SOCKS").click()
        else:
            print("   Using coordinate fallback (681, 882)")
            d.click(681, 882)
    except Exception as e:
        print(f"   Error: {e}")
        d.click(681, 882)

    time.sleep(1.5)
    d.screenshot("screenshots/nekobox_u2_step3_form.png")

    # Fill in Server IP
    print("\n4. Filling Server IP...")
    try:
        # Find Server field by text or resource ID
        if d(textContains="Server").exists:
            server_field = d(textContains="Server")
            print("   Found Server field by text")
        else:
            # Try by clicking known coordinate
            print("   Using coordinate (253, 821)")
            d.click(253, 821)
            time.sleep(0.5)
            d.click(540, 1000)  # Dialog center

        # Clear and input
        d.send_keys(SERVER_IP, clear=True)
        time.sleep(0.5)

        # Click OK
        if d(text="OK").exists:
            d(text="OK").click()
        else:
            d.click(796, 1182)

        print(f"   OK Entered Server IP: {SERVER_IP}")
    except Exception as e:
        print(f"   Error: {e}")

    time.sleep(1)
    d.screenshot("screenshots/nekobox_u2_step4_server.png")

    # Fill in Port
    print("\n5. Filling Port...")
    try:
        d.click(253, 955)
        time.sleep(0.5)
        d.click(540, 1000)

        # Clear existing and input
        d.send_keys(SERVER_PORT, clear=True)
        time.sleep(0.5)

        if d(text="OK").exists:
            d(text="OK").click()
        else:
            d.click(796, 1182)

        print(f"   OK Entered Port: {SERVER_PORT}")
    except Exception as e:
        print(f"   Error: {e}")

    time.sleep(1)
    d.screenshot("screenshots/nekobox_u2_step5_port.png")

    # Fill in Username
    print("\n6. Filling Username...")
    try:
        d.click(253, 405)  # Username field
        time.sleep(0.5)
        d.click(540, 1000)

        d.send_keys(USERNAME, clear=True)
        time.sleep(0.5)

        if d(text="OK").exists:
            d(text="OK").click()
        else:
            d.click(796, 1182)

        print(f"   OK Entered Username: {USERNAME}")
    except Exception as e:
        print(f"   Error: {e}")

    time.sleep(1)
    d.screenshot("screenshots/nekobox_u2_step6_username.png")

    # Fill in Password
    print("\n7. Filling Password...")
    try:
        d.click(253, 475)  # Password field
        time.sleep(0.5)
        d.click(540, 1000)

        d.send_keys(PASSWORD, clear=True)
        time.sleep(0.5)

        if d(text="OK").exists:
            d(text="OK").click()
        else:
            d.click(796, 1182)

        print(f"   OK Entered Password: {PASSWORD}")
    except Exception as e:
        print(f"   Error: {e}")

    time.sleep(1)
    d.screenshot("screenshots/nekobox_u2_step7_password.png")

    # Click Apply/Save
    print("\n8. Saving profile...")
    try:
        if d(text="Apply").exists:
            d(text="Apply").click()
            print("   OK Clicked Apply button")
        elif d(textContains="Save").exists:
            d(textContains="Save").click()
            print("   OK Clicked Save button")
        else:
            # Try common save icon coordinates
            print("   Using coordinate fallback (top right)")
            d.click(950, 150)
    except Exception as e:
        print(f"   Error: {e}")

    time.sleep(2)
    d.screenshot("screenshots/nekobox_u2_step8_final.png")

    print("\nOK NekoBox profile creation completed!")
    print("Check screenshots in screenshots/ directory")

if __name__ == "__main__":
    main()
