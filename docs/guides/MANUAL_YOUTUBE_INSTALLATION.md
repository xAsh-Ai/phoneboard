# Manual YouTube Installation Guide

**Last Updated:** 2025-11-03
**Applies To:** PhoneBoard v1.x (APK auto-installation disabled)

---

## Overview

Starting from **November 3, 2025**, PhoneBoard **no longer automatically installs YouTube APK** on Android devices. YouTube must be installed **manually** before running any automation tasks.

This guide provides detailed steps for installing YouTube on your PhoneBoard devices.

---

## Prerequisites

- ✅ Android devices connected via ADB
- ✅ ADB tools installed on host PC
- ✅ USB debugging enabled on all devices
- ✅ Devices authorized for ADB connections

**Verify ADB Connection:**
```bash
adb devices
```

Expected output:
```
List of devices attached
98891a424446354950    device
988919484344525849    device
...
```

---

## Installation Methods

### **Method 1: Google Play Store (Recommended)**

**Advantages:**
- ✅ Always gets the latest version
- ✅ Automatic updates
- ✅ Verified and secure
- ✅ No APK file management needed

**Requirements:**
- Google account signed in on each device
- Internet connection

**Steps:**

1. **Open Google Play Store** on device
2. **Search for "YouTube"** in the search bar
3. **Tap "Install"** button
4. **Wait for installation** to complete
5. **Verify installation:**
   ```bash
   adb -s <device_id> shell pm list packages | grep youtube
   ```

   Expected output:
   ```
   package:com.google.android.youtube
   ```

**Repeat for all 16 devices.**

---

### **Method 2: Sideload APK via ADB**

**Advantages:**
- ✅ Works without Google account
- ✅ Can install specific version
- ✅ Can install on multiple devices in parallel

**Requirements:**
- YouTube APK file (download from APKMirror or APKPure)
- ADB access to devices

#### **Step 2.1: Download YouTube APK**

**Option A: APKMirror (Recommended)**
1. Visit: https://www.apkmirror.com/apk/google-inc/youtube/
2. Select **YouTube 18.x or later** (recommended: latest stable)
3. Download the APK file (look for "nodpi" or "universal" variant)
4. Save to: `apks/youtube.apk` in PhoneBoard directory

**Option B: APKPure**
1. Visit: https://apkpure.com/youtube/com.google.android.youtube
2. Click "Download APK"
3. Save to: `apks/youtube.apk`

#### **Step 2.2: Install APK on Single Device**

```bash
# Transfer APK to device
adb -s <device_id> push apks/youtube.apk /sdcard/youtube.apk

# Install APK
adb -s <device_id> shell pm install /sdcard/youtube.apk

# Verify installation
adb -s <device_id> shell pm list packages | grep youtube
```

**Expected Output:**
```
Success
```

#### **Step 2.3: Install APK on All Devices (Batch)**

Create a batch script for Windows:

**File: `install_youtube_all.bat`**
```batch
@echo off
echo Installing YouTube on all connected devices...
echo.

REM Get list of devices
for /f "tokens=1" %%D in ('adb devices ^| findstr /v "List"') do (
    echo Installing on device: %%D
    adb -s %%D push apks/youtube.apk /sdcard/youtube.apk
    adb -s %%D shell pm install /sdcard/youtube.apk
    echo.
)

echo All installations complete!
pause
```

**Run:**
```bash
install_youtube_all.bat
```

#### **Step 2.4: Install APK on All Devices (Python)**

Create a Python script:

**File: `install_youtube_all.py`**
```python
import subprocess
import sys

def get_connected_devices():
    """Get list of connected device IDs"""
    result = subprocess.run(['adb', 'devices'], capture_output=True, text=True)
    lines = result.stdout.strip().split('\n')[1:]  # Skip header
    devices = [line.split()[0] for line in lines if line.strip() and 'device' in line]
    return devices

def install_youtube_on_device(device_id, apk_path='apks/youtube.apk'):
    """Install YouTube APK on a single device"""
    print(f"\n📱 Installing YouTube on {device_id}...")

    # Push APK to device
    print(f"   📦 Transferring APK...")
    push_result = subprocess.run(
        ['adb', '-s', device_id, 'push', apk_path, '/sdcard/youtube.apk'],
        capture_output=True, text=True
    )

    if push_result.returncode != 0:
        print(f"   ❌ Transfer failed: {push_result.stderr}")
        return False

    # Install APK
    print(f"   ⚙️ Installing...")
    install_result = subprocess.run(
        ['adb', '-s', device_id, 'shell', 'pm', 'install', '/sdcard/youtube.apk'],
        capture_output=True, text=True
    )

    if 'Success' in install_result.stdout:
        print(f"   ✅ Installation successful!")
        return True
    else:
        print(f"   ❌ Installation failed: {install_result.stdout}")
        return False

def main():
    print("🚀 YouTube Batch Installation Tool")
    print("=" * 60)

    # Get connected devices
    devices = get_connected_devices()

    if not devices:
        print("❌ No devices connected!")
        sys.exit(1)

    print(f"\n📱 Found {len(devices)} device(s):")
    for i, device_id in enumerate(devices, 1):
        print(f"   [{i}] {device_id}")

    # Install on each device
    success_count = 0
    failed_devices = []

    for device_id in devices:
        if install_youtube_on_device(device_id):
            success_count += 1
        else:
            failed_devices.append(device_id)

    # Summary
    print("\n" + "=" * 60)
    print(f"✅ Successful: {success_count}/{len(devices)} devices")

    if failed_devices:
        print(f"❌ Failed: {len(failed_devices)} devices")
        for device_id in failed_devices:
            print(f"   - {device_id}")

    print("\n🎉 Installation process complete!")

if __name__ == '__main__':
    main()
```

**Run:**
```bash
python install_youtube_all.py
```

---

## Verification

### **Check Installation on Single Device**

```bash
adb -s <device_id> shell pm list packages | grep youtube
```

**Expected Output:**
```
package:com.google.android.youtube
```

### **Check Installation on All Devices**

```bash
for /f "tokens=1" %D in ('adb devices ^| findstr /v "List"') do @echo Device: %D && adb -s %D shell pm list packages | grep youtube
```

### **Check YouTube Version**

```bash
adb -s <device_id> shell dumpsys package com.google.android.youtube | grep versionName
```

**Expected Output:**
```
versionName=18.48.39
```

---

## Compatible YouTube Versions

**Tested and Working:**
- ✅ YouTube 18.x (18.01.x - 18.49.x)
- ✅ YouTube 19.x (latest)

**Not Recommended:**
- ⚠️ YouTube 17.x (older UI, may have compatibility issues)
- ❌ YouTube Beta versions (unstable)

**Recommendation:** Use the **latest stable version** (18.40.x or newer) for best automation compatibility.

---

## Troubleshooting

### **Issue 1: "INSTALL_FAILED_UPDATE_INCOMPATIBLE"**

**Cause:** Old YouTube version already installed with different signature

**Solution:**
```bash
# Uninstall old version
adb -s <device_id> shell pm uninstall com.google.android.youtube

# Reinstall new version
adb -s <device_id> shell pm install /sdcard/youtube.apk
```

### **Issue 2: "INSTALL_FAILED_INSUFFICIENT_STORAGE"**

**Cause:** Not enough storage space on device

**Solution:**
```bash
# Check available storage
adb -s <device_id> shell df /data

# Clear cache
adb -s <device_id> shell pm clear com.google.android.youtube

# Or free up space by removing unused apps
```

### **Issue 3: "Package is invalid"**

**Cause:** Corrupted or incompatible APK file

**Solution:**
1. Re-download APK from APKMirror
2. Verify APK integrity:
   ```bash
   aapt dump badging apks/youtube.apk | grep package
   ```
3. Ensure you downloaded the correct architecture (arm64-v8a or armeabi-v7a)

### **Issue 4: "Installation blocked"**

**Cause:** Security settings prevent installation from unknown sources

**Solution:**
```bash
# Enable installation from unknown sources
adb -s <device_id> shell settings put secure install_non_market_apps 1
```

### **Issue 5: YouTube crashes on launch**

**Cause:** Incompatible version for Android version

**Solution:**
1. Check Android version:
   ```bash
   adb -s <device_id> shell getprop ro.build.version.release
   ```
2. Download compatible YouTube version:
   - **Android 9**: YouTube 18.x or 19.x
   - **Android 8**: YouTube 17.x or 18.x

---

## Uninstallation (If Needed)

### **Uninstall from Single Device**

```bash
adb -s <device_id> shell pm uninstall com.google.android.youtube
```

### **Uninstall from All Devices**

```bash
for /f "tokens=1" %D in ('adb devices ^| findstr /v "List"') do adb -s %D shell pm uninstall com.google.android.youtube
```

---

## Integration with PhoneBoard

### **Before Running Automation**

**1. Verify All Devices Have YouTube Installed:**

```python
from src.device.phoneboard_manager import PhoneBoardManager
from adapters.app_logger import AppLogger

logger = AppLogger()
manager = PhoneBoardManager(logger)

devices = manager.scan_devices()

for device_id in devices:
    status = manager.check_device_status(device_id)
    youtube_installed = status.get('youtube_installed', False)
    print(f"{device_id}: {'✅ Ready' if youtube_installed else '❌ YouTube not installed'}")
```

**2. Run PhoneBoard Status Checker:**

```bash
python src/device/check_phoneboard_status.py
```

Look for:
```
📺 YouTube: ✅ 설치됨
```

### **PhoneBoard Behavior Without YouTube**

If YouTube is **not installed** on a device:

1. ❌ Device will be marked as **not ready**
2. ❌ Automation tasks will **skip** that device
3. ⚠️ Warning logged: "YouTube not installed on device {device_id}"

**Solution:** Install YouTube using this guide, then re-run PhoneBoard.

---

## FAQ

### **Q1: Do I need to install YouTube on all 16 devices manually?**
**A:** Yes, but you can use the batch installation scripts above to automate the process across all devices simultaneously.

### **Q2: Can I use different YouTube versions on different devices?**
**A:** While possible, it's **not recommended**. Use the **same version** on all devices for consistent automation behavior.

### **Q3: Will YouTube auto-update after manual installation?**
**A:**
- **Play Store installation:** Yes, auto-updates are enabled by default
- **Sideloaded APK:** No, you must manually update the APK

### **Q4: Can I restore automatic APK installation in PhoneBoard?**
**A:** Yes, but not recommended. To restore:
1. Uncomment APK-related code in `src/device/phoneboard_manager.py`
2. Change `auto_install_youtube=False` back to `True` in `setup_all_devices()`
3. See code comments marked with "APK INSTALLATION DISABLED"

### **Q5: What if I want to use an older YouTube version?**
**A:** Download the specific version from APKMirror, but ensure it's compatible with your Android version and automation scripts.

### **Q6: Can I install YouTube Go instead?**
**A:** No. PhoneBoard automation is designed specifically for the standard **YouTube app** (com.google.android.youtube). YouTube Go has a different package name and UI structure.

---

## Additional Resources

- **APKMirror YouTube:** https://www.apkmirror.com/apk/google-inc/youtube/
- **APKPure YouTube:** https://apkpure.com/youtube/com.google.android.youtube
- **ADB Documentation:** https://developer.android.com/studio/command-line/adb
- **PhoneBoard Status Checker:** `src/device/check_phoneboard_status.py`

---

## Changelog

**2025-11-03:**
- ✅ Created manual installation guide
- ✅ Disabled automatic APK installation in PhoneBoard
- ✅ Added batch installation scripts (Python & Batch)
- ✅ Added comprehensive troubleshooting section

---

## Support

For issues or questions:
1. Check PhoneBoard documentation: `docs/guides/`
2. Review troubleshooting section above
3. Check device status: `python src/device/check_phoneboard_status.py`
4. Verify ADB connectivity: `adb devices`

---

**Remember:** Manual installation is a **one-time setup**. Once YouTube is installed on all devices, you don't need to repeat this process unless you reset devices or uninstall YouTube.
