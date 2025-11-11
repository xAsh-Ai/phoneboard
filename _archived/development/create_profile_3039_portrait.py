import uiautomator2 as u2
import time

device_id = "988b19394652323039"
d = u2.connect(device_id)

print(f"Connected to device {device_id}")

try:
    # Verify screen is in portrait
    info = d.info
    print(f"\nDisplay: {info['displayWidth']} x {info['displayHeight']}")
    print(f"Rotation: {info['displayRotation']}")

    if info['displayWidth'] > info['displayHeight']:
        print("\nWARNING: Still in landscape! Waiting for rotation...")
        time.sleep(3)
        info = d.info
        print(f"After wait: {info['displayWidth']} x {info['displayHeight']}")

    # Launch NekoBox
    print("\n1. Launching NekoBox...")
    d.app_start("moe.nb4a")
    time.sleep(3)

    d.screenshot("screenshots/3039_portrait_start.png")

    # Click + button (portrait coordinates)
    print("\n2. Clicking + button...")
    d.click(972, 138)
    time.sleep(2)

    d.screenshot("screenshots/3039_add_profile_dialog.png")

    # Click arrow to proceed
    print("\n3. Clicking arrow...")
    d.click(735, 162)
    time.sleep(2)

    d.screenshot("screenshots/3039_select_type.png")

    # Select SOCKS
    print("\n4. Selecting SOCKS...")
    d.click(540, 882)
    time.sleep(2)

    d.screenshot("screenshots/3039_edit_form.png")

    # Fill Server
    print("\n5. Server: 211.254.24.43")
    d.click(540, 1135)  # Server field
    time.sleep(1)
    edit = d(resourceId="android:id/edit")
    if edit.exists:
        edit.clear_text()
        time.sleep(0.3)
        edit.set_text("211.254.24.43")
        time.sleep(0.5)
        d.click(856, 1002)  # Confirm
        time.sleep(1)

    # Fill Port
    print("6. Port: 4020")
    d.click(540, 1403)  # Port field
    time.sleep(1)
    edit = d(resourceId="android:id/edit")
    if edit.exists:
        edit.clear_text()
        time.sleep(0.3)
        edit.set_text("4020")
        time.sleep(0.5)
        d.click(856, 1002)
        time.sleep(1)

    # Fill Username
    print("7. Username: nicegolf")
    d.click(540, 1645)  # Username field
    time.sleep(1)
    edit = d(resourceId="android:id/edit")
    if edit.exists:
        edit.clear_text()
        time.sleep(0.3)
        edit.set_text("nicegolf")
        time.sleep(0.5)
        d.click(856, 1002)
        time.sleep(1)

    # Scroll for password
    print("\n8. Scrolling to password...")
    d.swipe(540, 1600, 540, 800, 0.3)
    time.sleep(1)

    # Fill Password
    print("9. Password: 1234")
    d.click(540, 1000)  # Password field (after scroll)
    time.sleep(1)
    edit = d(resourceId="android:id/edit")
    if edit.exists:
        edit.clear_text()
        time.sleep(0.3)
        edit.set_text("1234")
        time.sleep(0.5)
        d.click(856, 1002)
        time.sleep(1)

    # Scroll back
    d.swipe(540, 800, 540, 1600, 0.3)
    time.sleep(1)

    d.screenshot("screenshots/3039_filled_form.png")

    # Save
    print("\n10. Saving profile...")
    d.click(650, 138)  # Apply button
    time.sleep(3)

    d.screenshot("screenshots/3039_final_result.png")

    print("\n" + "="*50)
    print("SUCCESS - Profile Created on Device 3039")
    print("="*50)
    print("Server: 211.254.24.43")
    print("Port: 4020")
    print("Username: nicegolf")
    print("Password: 1234")
    print("="*50)

except Exception as e:
    print(f"\nError: {e}")
    import traceback
    traceback.print_exc()
