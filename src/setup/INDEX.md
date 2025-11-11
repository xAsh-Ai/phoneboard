# Device Setup Index

## 📁 Folder Purpose
Initial device configuration and environment standardization for Android automation. Handles device settings, screen configuration, and environment preparation for 60-100 devices.

## 📄 File List

### device_standardization.py (CRITICAL - Mass Device Support)
- **Purpose**: Standardize device environment (locale, rotation, density) across 60-100 devices
- **Key Classes**: DeviceStandardizer
- **Key Operations**:
  - Set locale to ko-KR
  - Disable auto-rotation
  - Reset screen density
  - Reboot devices
- **Dependencies**: None (pure ADB wrapper)
- **Status**: PRODUCTION - Supports 60-100 devices
- **Usage**: Run once during initial setup or when adding new devices

### disable_auto_rotation.py
- **Purpose**: Disable auto-rotation on all connected devices
- **Key Functions**: Set accelerometer_rotation to 0
- **Use Case**: Quick fix for rotation issues without full standardization
- **Dependencies**: None (pure ADB)
- **Status**: PRODUCTION

### reset_screen_settings.py
- **Purpose**: Reset screen settings to default values
- **Key Functions**: Reset density, size, rotation
- **Use Case**: Recover from incorrect screen settings
- **Dependencies**: None (pure ADB)
- **Status**: PRODUCTION

## 📝 Addition Guidelines

**Before Adding Setup Scripts:**
1. Check if device_standardization.py can be extended
2. Setup operations should be idempotent (safe to run multiple times)
3. Always support batch operations for multiple devices
4. Include verification step to confirm changes applied

**Naming Conventions:**
- Environment setup: `{what}_standardization.py` or `standardize_{what}.py`
- Quick fixes: `disable_{what}.py`, `enable_{what}.py`, `reset_{what}.py`
- Configuration: `configure_{what}.py` or `setup_{what}.py`

## 🔧 Standard Device Configuration
- **Locale**: ko-KR (Korean)
- **Timezone**: Asia/Seoul
- **Auto-rotation**: OFF (0)
- **User rotation**: Portrait (0)
- **Density**: Reset to device default
- **Reboot**: Required for changes to take effect

## ⚠️ Critical Notes
- Run device_standardization.py BEFORE any automation
- Devices must reboot for locale changes to apply
- Wait 60 seconds after batch reboot before testing
- Verify standardization with `verify_standardization()` method
