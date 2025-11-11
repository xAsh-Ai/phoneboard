"""
NekoBox SOCKS5 Profile Creation - Portrait Mode Fixed
Forces portrait orientation and uses correct coordinates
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

def intelligent_input(text, description=""):
    """Input text using ADB with proper escaping"""
    print(f"Inputting: {text} - {description}")
    escaped = text.replace(' ', '%s').replace('.', '.')
    subprocess.run([ADB_PATH, "-s", DEVICE_ID, "shell", f'input text "{escaped}"'])
    time.sleep(0.5)

def main():
    print("="*60)
    print("NekoBox SOCKS5 Profile Creation - Portrait Mode")
    print("="*60)

    # Connect to device
    print("\n[1/10] Connecting to device...")
    d = u2.connect(DEVICE_ID)

    # Force portrait orientation
    print("\n[2/10] Setting portrait orientation...")
    d.set_orientation('n')  # Natural (portrait)
    d.freeze_rotation(True)  # Freeze rotation
    time.sleep(1)
    print(f"Device: {d.info['productName']}, Orientation: portrait")

    # Launch NekoBox
    print("\n[3/10] Launching NekoBox...")
    adb_shell("am start -n moe.nb4a/io.nekohasekai.sagernet.ui.MainActivity")
    time.sleep(2)
    d.screenshot("screenshots/portrait_step1_main.png")

    # Click Add Profile button (+ icon, top right)
    print("\n[4/10] Clicking Add Profile button...")
    try:
        if d(description="Add Profile").exists:
            d(description="Add Profile").click()
            print("Clicked via description")
        else:
            # Use coordinate for + button
            d.click(950, 130)
            print("Clicked via coordinate (950, 130)")
    except Exception as e:
        print(f"Error: {e}, using fallback")
        d.click(950, 130)

    time.sleep(1.5)
    d.screenshot("screenshots/portrait_step2_menu.png")

    # UI dump to see menu options
    print("\n[5/10] Analyzing menu options...")
    adb_shell("uiautomator dump /sdcard/window_dump.xml")
    subprocess.run([ADB_PATH, "-s", DEVICE_ID, "pull", "/sdcard/window_dump.xml", "."])

    # Click SOCKS option
    print("\n[6/10] Selecting SOCKS profile type...")
    try:
        if d(text="SOCKS").exists:
            d(text="SOCKS").click()
            print("Clicked SOCKS via text selector")
        else:
            # Fallback coordinate
            d.click(540, 360)
            print("Clicked SOCKS via coordinate (540, 360)")
    except Exception as e:
        print(f"Error: {e}, using fallback")
        d.click(540, 360)

    time.sleep(1.5)
    d.screenshot("screenshots/portrait_step3_form.png")

    # Now in profile form - fill fields
    print("\n[7/10] Filling Server IP...")
    # Tap Server field
    d.click(270, 700)
    time.sleep(0.5)
    # Tap dialog center to focus EditText
    d.click(540, 960)
    time.sleep(0.3)
    intelligent_input(SERVER_IP, "Server IP")
    time.sleep(0.3)
    # Tap OK button
    d.click(640, 1200)
    time.sleep(1)
    d.screenshot("screenshots/portrait_step4_server.png")

    print("\n[8/10] Filling Port...")
    d.click(270, 820)
    time.sleep(0.5)
    d.click(540, 960)
    time.sleep(0.3)
    intelligent_input(SERVER_PORT, "Port")
    time.sleep(0.3)
    d.click(640, 1200)
    time.sleep(1)
    d.screenshot("screenshots/portrait_step5_port.png")

    print("\n[9/10] Filling Username...")
    d.click(270, 940)
    time.sleep(0.5)
    d.click(540, 960)
    time.sleep(0.3)
    intelligent_input(USERNAME, "Username")
    time.sleep(0.3)
    d.click(640, 1200)
    time.sleep(1)
    d.screenshot("screenshots/portrait_step6_username.png")

    print("\n[10/10] Filling Password...")
    d.click(270, 1060)
    time.sleep(0.5)
    d.click(540, 960)
    time.sleep(0.3)
    intelligent_input(PASSWORD, "Password")
    time.sleep(0.3)
    d.click(640, 1200)
    time.sleep(1)
    d.screenshot("screenshots/portrait_step7_password.png")

    # Save profile
    print("\n[Final] Saving profile...")
    try:
        if d(text="Apply").exists or d(textContains="保存").exists:
            d(text="Apply").click() if d(text="Apply").exists else d(textContains="保存").click()
            print("Clicked Apply/Save button")
        else:
            # Checkmark icon top right
            d.click(950, 130)
            print("Clicked checkmark via coordinate")
    except Exception as e:
        print(f"Error: {e}, using fallback")
        d.click(950, 130)

    time.sleep(2)
    d.screenshot("screenshots/portrait_step8_final.png")

    # Verify
    print("\n[Verification] Checking result...")
    adb_shell("uiautomator dump /sdcard/window_dump.xml")
    subprocess.run([ADB_PATH, "-s", DEVICE_ID, "pull", "/sdcard/window_dump.xml", "window_dump_final.xml"])

    print("\n" + "="*60)
    print("AUTOMATION COMPLETED!")
    print("="*60)
    print(f"Target: {SERVER_IP}:{SERVER_PORT}")
    print(f"Username: {USERNAME}")
    print(f"Password: {PASSWORD}")
    print("\nScreenshots saved to screenshots/portrait_step*.png")
    print("Check final result in portrait_step8_final.png")

if __name__ == "__main__":
    main()
