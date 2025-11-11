#!/usr/bin/env python3
"""Manually configure NekoBox SOCKS5 profile fields"""
import uiautomator2 as u2
import time

DEVICE_ID = "988919484344525849"

def main():
    print(f"Connecting to device {DEVICE_ID}...")
    d = u2.connect(DEVICE_ID)

    # Current screen should be on the profile edit page
    time.sleep(1)

    # 1. Configure Server (211.254.24.43)
    print("\n1. Configuring Server...")
    server_field = d(text="127.0.0.1")
    if server_field.exists:
        server_field.click()
        time.sleep(0.5)
        d.clear_text()
        d.send_keys("211.254.24.43")
        print("   OK Server set to 211.254.24.43")
    else:
        print("   X Server field not found")

    time.sleep(0.5)

    # 2. Configure Port (4020)
    print("\n2. Configuring Port...")
    port_field = d(text="1080")
    if port_field.exists:
        port_field.click()
        time.sleep(0.5)
        d.clear_text()
        d.send_keys("4020")
        print("   OK Port set to 4020")
    else:
        print("   X Port field not found")

    time.sleep(0.5)

    # 3. Configure Username (nicegolf)
    print("\n3. Configuring Username...")
    username_field = d(text="用户名 (可选)")
    if username_field.exists:
        username_field.click()
        time.sleep(0.5)
        d.send_keys("nicegolf")
        print("   OK Username set to nicegolf")
    else:
        print("   X Username field not found")

    time.sleep(0.5)

    # 4. Scroll down to find password field
    print("\n4. Scrolling to Password field...")
    d.swipe(540, 1400, 540, 800, 0.3)
    time.sleep(0.5)

    # 5. Configure Password (1234)
    print("\n5. Configuring Password...")
    password_field = d(text="密码 (可选)")
    if password_field.exists:
        password_field.click()
        time.sleep(0.5)
        d.send_keys("1234")
        print("   OK Password set to 1234")
    else:
        print("   X Password field not found")

    time.sleep(0.5)

    # 6. Click Apply button
    print("\n6. Clicking Apply button...")
    d.swipe(540, 800, 540, 1400, 0.3)  # Scroll back up
    time.sleep(0.5)
    apply_button = d(resourceId="moe.nb4a:id/action_apply")
    if apply_button.exists:
        apply_button.click()
        print("   OK Apply button clicked")
    else:
        print("   X Apply button not found, using coordinates")
        d.click(856, 182)

    time.sleep(2)

    print("\nOK Profile configuration completed!")
    print("Taking final screenshot...")
    d.screenshot("screenshots/config_complete.png")
    print("Screenshot saved: screenshots/config_complete.png")

if __name__ == "__main__":
    main()
