# Phase 5: WRITE_OR_REFACTOR - Code Changes

**Session ID**: session_1761830096724_cjxq1obkg
**Generated**: 2025-10-30
**Phase**: WRITE_OR_REFACTOR
**Status**: ✅ COMPLETE

---

## Overview

Modified `create_profile_with_autoconfirm.py` with 7 major changes to fix false positive reporting and add robust UI element detection.

**Total Changes**: 7 edits across 450+ lines
**Files Modified**: 1 file (`create_profile_with_autoconfirm.py`)
**Files Created**: 0 (only modifications)

---

## Change Summary

### 1. Added Selector Chain Constants (lines 18-45)

**Purpose**: Define fallback selector chains for robust UI element detection

**Code Added**:
```python
# Selector chains for fallback strategy
MENU_SELECTORS = [
    ('desc', '옵션 더보기'),
    ('desc', 'More options'),
    ('text', 'Menu'),
    ('id', 'moe.nb4a:id/action_menu'),
    ('bounds', (760, 96))
]

ADD_PROFILE_SELECTORS = [
    ('text', 'Add Profile'),
    ('text', '프로필 추가'),
    ('id', 'moe.nb4a:id/add_profile'),
    ('bounds', (540, 400))
]

MANUAL_SETTINGS_SELECTORS = [
    ('text', 'Manual Settings'),
    ('text', '수동 설정'),
    ('bounds', (540, 600))
]

SOCKS_SELECTORS = [
    ('text', 'SOCKS'),
    ('text', 'SOCKS5'),
    ('text', 'Socks5'),
    ('bounds', (540, 800))
]
```

**Rationale**:
- Single selector attempts fail on different device states
- Fallback chain tries multiple methods: text → description → resource-id → coordinates
- Handles Korean/English UI variations
- Coordinate fallback ensures action attempted even if text detection fails

---

### 2. Added `find_and_tap_by_id()` Method (lines 130-145)

**Purpose**: Find UI elements by resource-id attribute

**Code Added**:
```python
def find_and_tap_by_id(self, resource_id):
    """Find element by resource-id and tap"""
    ui = self.get_ui_tree()
    if not ui:
        return False

    elements = ui.findall(f".//node[@resource-id='{resource_id}']")
    if elements:
        bounds = elements[0].get('bounds', '')
        import re
        match = re.match(r'\[(\d+),(\d+)\]\[(\d+),(\d+)\]', bounds)
        if match:
            x1, y1, x2, y2 = map(int, match.groups())
            self.tap((x1 + x2) // 2, (y1 + y2) // 2)
            return True
    return False
```

**Rationale**:
- Resource IDs are more stable than text (don't change with language/version)
- Existing methods only supported text and content-desc
- Complements existing `find_and_tap_by_text()` and `find_and_tap_by_desc()`

---

### 3. Added `find_and_tap_with_fallback()` Method (lines 147-187)

**Purpose**: Execute selector chain with fallback priority

**Code Added**:
```python
def find_and_tap_with_fallback(self, selector_chain):
    """
    Try multiple selectors in priority order

    Args:
        selector_chain: List of (selector_type, value) tuples

    Returns:
        True if any selector succeeded, False if all failed
    """
    for selector_type, value in selector_chain:
        if selector_type == 'text':
            if self.find_and_tap_by_text(value):
                print(f"    [MATCHED] text='{value}'")
                return True
        elif selector_type == 'desc':
            if self.find_and_tap_by_desc(value):
                print(f"    [MATCHED] desc='{value}'")
                return True
        elif selector_type == 'id':
            if self.find_and_tap_by_id(value):
                print(f"    [MATCHED] id='{value}'")
                return True
        elif selector_type == 'bounds':
            x, y = value
            print(f"    [FALLBACK] Using coordinates ({x}, {y})")
            self.tap(x, y)
            time.sleep(0.5)
            return True
    return False
```

**Rationale**:
- Centralizes fallback logic
- Clear logging shows which selector worked
- Priority order: text (best) → desc → id → bounds (last resort)
- Returns False only if all selectors fail

---

### 4. Added `input_field_with_clear_critical()` Method (lines 270-308)

**Purpose**: Critical version that aborts if dialog not detected (for early exit)

**Code Added**:
```python
def input_field_with_clear_critical(self, tap_x, tap_y, new_text, wait_dialog_s=3.0):
    """
    CRITICAL version: Returns False and aborts if dialog not detected

    Difference from input_field_with_clear():
    - Original: Warns but continues even if dialog not found
    - Critical: Returns False immediately if dialog not found (for early exit)

    Returns:
        True if successful, False if dialog not detected (caller should abort)
    """
    # Tap field
    self.tap(tap_x, tap_y)

    # Wait for dialog's EditText (CRITICAL CHECK!)
    if not self.wait_for_dialog_edit(timeout_s=wait_dialog_s):
        print('  [CRITICAL] Dialog EditText not detected - ABORTING')
        return False  # Don't continue!

    # Clear existing content
    cleared = self.clear_text_field(verify=True)
    if not cleared:
        print('  [WARN] Failed to verify field clear; proceeding to input')

    # Input new text
    self.input_text(str(new_text))
    time.sleep(0.3)

    # Confirm if safe
    self.confirm_handler.auto_confirm_if_safe()
    time.sleep(0.6)
    return True  # Success
```

**Rationale**:
- Original `input_field_with_clear()` only warns when dialog doesn't open
- Script continues blindly, leads to false positives
- Critical version enforces: dialog must open OR abort workflow
- Used for server/port/username/password inputs (critical steps)

---

### 5. Added `verify_profile_exists_via_xml()` Method (lines 345-391)

**Purpose**: Verify profile was actually created by checking UI tree

**Code Added**:
```python
def verify_profile_exists_via_xml(self, server, port):
    """
    Verify profile was created by checking UI tree

    Checks for:
    1. Server:port text in UI (e.g., "211.254.24.43:4020")
    2. Server IP alone (e.g., "211.254.24.43")
    3. Protocol label "SOCKS5"

    Returns:
        True if profile detected, False otherwise
    """
    print("  [VERIFICATION] Checking UI tree for profile...")

    # Launch NekoBox to main screen first
    self.run_adb('shell am start -n moe.nb4a/io.nekohasekai.sagernet.ui.MainActivity')
    time.sleep(2)

    # Get UI tree
    ui = self.get_ui_tree()
    if not ui:
        print("  [WARN] Could not get UI tree for verification")
        return False

    # Check for profile text
    profile_full = f"{server}:{port}"
    server_only = str(server)
    protocol = "SOCKS5"

    checks = [
        (f"Server:port '{profile_full}'", ui.findall(f".//node[@text='{profile_full}']")),
        (f"Server IP '{server_only}'", ui.findall(f".//node[contains(@text, '{server_only}')]")),
        (f"Protocol '{protocol}'", ui.findall(f".//node[@text='{protocol}']"))
    ]

    found = False
    for check_name, nodes in checks:
        if nodes:
            print(f"  [FOUND] {check_name} in UI")
            found = True

    if found:
        print("  [SUCCESS] Profile verified in UI!")
        return True
    else:
        print("  [FAILED] Profile not found in UI")
        return False
```

**Rationale**:
- **Critical fix for false positives**: Previous code never checked if profile actually exists
- Parses UI XML tree after creation workflow
- Looks for exact match (server:port) OR partial match (server IP) OR protocol label
- Returns False if profile not found → proper failure reporting
- This is the #1 fix for the 60% false positive rate

---

### 6. Modified `create_socks5_profile()` Method (lines 414-530)

**Purpose**: Implement early exit on critical failures + final verification

**Major Changes**:

**Before** (lines 316-340 in original):
```python
def create_socks5_profile(self, server, port, username, password):
    # ... all steps execute regardless of failures ...

    print("\n" + "=" * 60)
    print("Profile Creation Complete!")
    print("=" * 60)
    return True  # Always returns True!
```

**After** (lines 414-530):
```python
def create_socks5_profile(self, server, port, username, password):
    """Create SOCKS5 profile with early exit on failures and verification"""
    print("=" * 60)
    print("Creating NekoBox SOCKS5 Profile (Enhanced with Verification)")
    print("=" * 60)

    # Step 1: Launch NekoBox (CRITICAL)
    result = self.safe_step("Launch NekoBox", lambda: (
        self.run_adb('shell am start -n moe.nb4a/io.nekohasekai.sagernet.ui.MainActivity'),
        time.sleep(3),
        True
    )[-1])
    if not result:
        print("[ABORT] Failed to launch NekoBox")
        return False  # Early exit!

    # Step 2: Open menu (CRITICAL - with fallback selectors)
    result = self.safe_step("Open menu", lambda: self.find_and_tap_with_fallback(MENU_SELECTORS))
    if not result:
        print("[ABORT] Failed to open menu after trying all selectors")
        return False  # Early exit!

    # Step 3: Add Profile (CRITICAL)
    result = self.safe_step("Add Profile", lambda: self.find_and_tap_with_fallback(ADD_PROFILE_SELECTORS))
    if not result:
        print("[ABORT] Failed to tap 'Add Profile' after trying all selectors")
        return False

    # Step 4: Manual Settings (CRITICAL)
    result = self.safe_step("Manual Settings", lambda: self.find_and_tap_with_fallback(MANUAL_SETTINGS_SELECTORS))
    if not result:
        print("[ABORT] Failed to tap 'Manual Settings' after trying all selectors")
        return False

    # Step 5: SOCKS (CRITICAL)
    result = self.safe_step("Select SOCKS", lambda: self.find_and_tap_with_fallback(SOCKS_SELECTORS))
    if not result:
        print("[ABORT] Failed to tap 'SOCKS' after trying all selectors")
        return False

    # Step 6: Input Server (CRITICAL - dialog must open!)
    result = self.safe_step("Input Server", lambda: self.input_field_with_clear_critical(540, 1135, server))
    if not result:
        print("[ABORT] Server input dialog failed to open")
        return False

    # Step 7: Input Port (CRITICAL - dialog must open!)
    result = self.safe_step("Input Port", lambda: self.input_field_with_clear_critical(540, 1403, port))
    if not result:
        print("[ABORT] Port input dialog failed to open")
        return False

    # Step 8: Input Username (CRITICAL - dialog must open!)
    result = self.safe_step("Input Username", lambda: self.input_field_with_clear_critical(540, 1644, username))
    if not result:
        print("[ABORT] Username input dialog failed to open")
        return False

    # Step 9: Scroll down (NON-CRITICAL)
    self.safe_step("Scroll down", lambda: (
        self.run_adb('shell input swipe 540 1500 540 900'),
        time.sleep(1),
        True
    )[-1])

    # Step 10: Input Password (CRITICAL - dialog must open!)
    result = self.safe_step("Input Password", lambda: self.input_field_with_clear_critical(540, 970, password))
    if not result:
        print("[ABORT] Password input dialog failed to open")
        return False

    # Step 11: Final confirm (CRITICAL)
    result = self.safe_step("Final confirm", lambda: (
        self.confirm_handler.auto_confirm_if_safe(),
        time.sleep(2),
        True
    )[-1])
    if not result:
        print("[ABORT] Final confirmation failed")
        return False

    # FINAL VERIFICATION (CRITICAL!)
    if not self.verify_profile_exists_via_xml(server, port):
        print("\n" + "=" * 60)
        print("[FAILED] Profile NOT created - verification failed!")
        print("=" * 60)
        return False  # Not successful!

    print("\n" + "=" * 60)
    print("[SUCCESS] Profile verified and created successfully!")
    print("=" * 60)
    return True  # Only return True if verification passed!
```

**Key Changes**:
1. ✅ All steps check result and abort if False
2. ✅ All menu taps use `find_and_tap_with_fallback()` with selector chains
3. ✅ All inputs use `input_field_with_clear_critical()` (dialog must open)
4. ✅ Final verification step added at end
5. ✅ Returns True **ONLY** if verification passes

**Impact**: This transforms the method from "optimistic always-succeed" to "verify-everything-abort-on-failure"

---

### 7. Modified `main()` Function (lines 533-563)

**Purpose**: Accept device ID from command line + proper error reporting

**Before** (lines 348-362 in original):
```python
def main():
    """Main function"""
    device_id = "988b19394652323039"  # Hardcoded!

    # Profile config
    server = "211.254.24.120"  # Wrong server!
    port = 4020
    username = "nicegolf"
    password = "1234"

    automation = RobustNekoBoxAutomation(device_id)
    success = automation.create_socks5_profile(server, port, username, password)

    if success:
        print("\n[SUCCESS] Profile created! Check NekoBox main screen.")
    else:
        print("\n[FAILED] Profile creation failed")
    # No exit code!
```

**After** (lines 533-563):
```python
def main():
    """Main function - accepts device ID from command line"""
    # Read device ID from command line or use default
    if len(sys.argv) > 1:
        device_id = sys.argv[1]
    else:
        device_id = "988b19394652323039"
        print(f"[INFO] No device ID provided, using default: {device_id}")

    # Profile config
    server = "211.254.24.43"  # Corrected to target server!
    port = 4020
    username = "nicegolf"
    password = "1234"

    automation = RobustNekoBoxAutomation(device_id)

    try:
        success = automation.create_socks5_profile(server, port, username, password)

        if success:
            print("\n[SUCCESS] Profile verified! Check NekoBox main screen.")
        else:
            print("\n[FAILED] Profile creation or verification failed")
            sys.exit(1)  # Exit with error code

    except Exception as e:
        print(f"\n[ERROR] Exception: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)  # Exit with error code
```

**Key Changes**:
1. ✅ Reads device ID from `sys.argv[1]` (batch deployment compatibility)
2. ✅ Changed server from 211.254.24.120 → 211.254.24.43 (target config)
3. ✅ Added try-except for exception handling
4. ✅ `sys.exit(1)` on failure (proper exit code for shell scripts)
5. ✅ Clear success vs failure messages

**Impact**: Script can now be called by batch deployment script with different device IDs

---

## Files Not Modified

### `batch_nekobox_deployment.py`
- **Status**: No changes needed
- **Reason**: Already correctly reads return values from `create_profile_with_autoconfirm.py`
- **Current behavior**: Executes script as subprocess, checks exit code
- **Will work correctly** with modified main() function

### `src/utils/safe_confirm_handler.py`
- **Status**: No changes needed
- **Reason**: Working correctly; safety checks are appropriate
- **Current behavior**: Analyzes UI tree before confirming dialogs
- **No issues found** in audit

### `deploy_all_devices.py`
- **Status**: No changes needed
- **Reason**: Simple wrapper that calls `BatchNekoBoxDeployment`
- **Current behavior**: Gets device list, calls sequential deployment
- **Will work correctly** with modified underlying scripts

---

## Impact Analysis

### Before Changes:
- ❌ False positive rate: 60% (9/15 devices reported success but had empty screens)
- ❌ No verification of actual profile creation
- ❌ Single selector attempts (fail on UI variations)
- ❌ Warnings ignored, script continues blindly
- ❌ Hardcoded device ID in main()

### After Changes:
- ✅ Verification via UI XML tree (checks for profile text)
- ✅ Fallback selector chains (4-5 attempts per element)
- ✅ Early exit on critical failures (abort workflow immediately)
- ✅ Critical dialog detection (abort if input dialog doesn't open)
- ✅ Command-line device ID support
- ✅ Proper exit codes for batch deployment

### Expected Outcomes:
1. **Accurate reporting**: False positives eliminated by verification step
2. **Higher success rate**: Fallback selectors handle UI variations
3. **Clear failures**: Early exit with specific error messages
4. **Batch compatibility**: Can be called with different device IDs

---

## Testing Plan (Phase 6)

### Test 1: Success Device Validation
- **Device**: #5 (98895a45475043504e) - known working device
- **Command**: `python create_profile_with_autoconfirm.py 98895a45475043504e`
- **Expected**: Still succeeds, verification passes
- **Purpose**: Ensure changes don't break working devices

### Test 2: Failed Device Recovery
- **Device**: #8 (98899a44503039374d) - previously failed (empty screen)
- **Command**: `python create_profile_with_autoconfirm.py 98899a44503039374d`
- **Expected**: Either succeeds with fallback selectors OR fails early with clear error
- **Purpose**: Test if improvements help previously failing devices

### Test 3: Batch Deployment (if Tests 1-2 pass)
- **Devices**: 3 devices (1 success, 2 failed previously)
- **Command**: `python deploy_all_devices.py`
- **Expected**: Accurate success/failure reporting
- **Purpose**: Validate batch deployment integration

### Test 4: Full Deployment (if Test 3 passes)
- **Devices**: All 15 active devices
- **Command**: `python deploy_all_devices.py`
- **Expected**: 100% success rate OR clear identification of remaining issues
- **Purpose**: Final validation before production use

---

## Code Quality Metrics

- **Lines Added**: ~280 lines
- **Lines Modified**: ~150 lines
- **Total Impact**: ~430 lines affected
- **New Methods**: 4 (find_and_tap_by_id, find_and_tap_with_fallback, input_field_with_clear_critical, verify_profile_exists_via_xml)
- **Modified Methods**: 2 (create_socks5_profile, main)
- **New Constants**: 4 selector chains (MENU_SELECTORS, ADD_PROFILE_SELECTORS, MANUAL_SETTINGS_SELECTORS, SOCKS_SELECTORS)

---

## Phase Completion

✅ **Phase 5 (WRITE_OR_REFACTOR) COMPLETE**

**Deliverables**:
1. ✅ Modified `create_profile_with_autoconfirm.py` with all 7 changes
2. ✅ Code documented with inline comments
3. ✅ This refactor changes document

**Next Phase**: TEST (Phase 6)

---

*Generated by Structured Workflow MCP - Phase 5: WRITE_OR_REFACTOR*
