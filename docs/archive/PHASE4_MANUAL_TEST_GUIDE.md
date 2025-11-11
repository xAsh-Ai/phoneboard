# Phase 4 Manual Testing Guide

**Purpose**: Validate Phase 4 YouTube automation integration with real Android devices

**Date**: 2025-01-04
**Prerequisites**: Phase 4 implementation complete, unit tests passed (15/15)

---

## Table of Contents

1. [Prerequisites](#prerequisites)
2. [Device Setup](#device-setup)
3. [Running Integration Tests](#running-integration-tests)
4. [Test Scenarios](#test-scenarios)
5. [Verification Steps](#verification-steps)
6. [Troubleshooting](#troubleshooting)
7. [Results Checklist](#results-checklist)

---

## Prerequisites

### Required Software

1. **ADB (Android Debug Bridge)**
   - Verify installation:
   ```bash
   adb version
   ```
   - Expected output: `Android Debug Bridge version 1.0.x`
   - If not found, check [gui/device_manager.py:103-121](gui/device_manager.py#L103-L121) for automatic path detection

2. **Python Dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **YouTube App**
   - Must be installed on all test devices
   - Version: Latest from Play Store or APK
   - Login: At least one Google account signed in

### Required Hardware

- **Minimum**: 1 Android device (for basic testing)
- **Recommended**: 2-3 devices (for multi-device orchestration testing)
- **Optimal**: 5+ devices (for parallel execution testing)

---

## Device Setup

### Step 1: Enable USB Debugging

**On each Android device:**

1. Go to **Settings** → **About Phone**
2. Tap **Build Number** 7 times to enable Developer Options
3. Go back to **Settings** → **Developer Options**
4. Enable **USB Debugging**
5. Enable **Stay Awake** (optional but recommended)

### Step 2: Connect Devices via USB

1. Connect device(s) to PC via USB cable
2. When prompted on device, select **File Transfer** (MTP) mode
3. Authorize USB debugging:
   - Dialog appears: "Allow USB debugging?"
   - Check "Always allow from this computer"
   - Tap **OK**

### Step 3: Verify ADB Connection

```bash
adb devices
```

**Expected Output**:
```
List of devices attached
98891a424446354950    device
988919484344525849    device
```

**If device shows "unauthorized"**:
- Disconnect and reconnect USB cable
- Check device for authorization dialog
- Run `adb kill-server && adb start-server`

### Step 4: Install YouTube App (if not installed)

**Option A: From Play Store**
```bash
adb -s <device_id> shell am start -a android.intent.action.VIEW -d "market://details?id=com.google.android.youtube"
```

**Option B: Install APK**
```bash
adb -s <device_id> install youtube.apk
```

### Step 5: Login to YouTube

1. Open YouTube app on each device
2. Sign in with Google account
3. Verify account is active: Check profile icon in top right

**Important**: The test account should have permission to comment on videos.

---

## Running Integration Tests

### Test 1: Device Scanning and Detection

**Purpose**: Verify DeviceManager can detect connected devices

**Command**:
```bash
python test_phase4_integration.py
```

**Expected Output**:
```
============================================================
PHASE 4 INTEGRATION TESTS
============================================================

NOTE: These tests require:
  - Physical Android devices connected via USB
  - USB debugging enabled
  - YouTube app installed and logged in
  - ADB tools available in PATH

Press ENTER to continue...

[TEST 1] Device Scanning and Detection
============================================================
[PASS] Found 2 connected devices
   1. 98891a424446354950
   2. 988919484344525849
```

**If Test Fails**:
- Check USB connections
- Verify `adb devices` shows devices
- Ensure devices are in "device" state (not "unauthorized")

---

### Test 2: Device Assignment and Release

**Purpose**: Verify round-robin device assignment and status tracking

**What It Tests**:
- Device assignment with timeout
- Device status changes: IDLE → BUSY → IDLE
- Device release mechanism

**Expected Behavior**:
- Device assigned within 2 seconds
- Status correctly transitions BUSY → IDLE
- Device becomes available again after release

**If Test Fails**:
- Check DeviceManager queue implementation
- Verify device status tracking
- Review logs for assignment errors

---

### Test 3: Task Execution with Real Device ⚠️ CRITICAL

**Purpose**: Execute real YouTube comment posting on a test video

**⚠️ IMPORTANT**: This test will attempt to post an actual comment on YouTube.

**Test Video**: https://youtu.be/dQw4w9WgXcQ (Rick Astley - Never Gonna Give You Up)

**Test Comment**: `테스트 댓글입니다 (Phase 4 Integration Test)`

**What It Does**:
1. Assigns available device
2. Creates DeviceAgent for YouTube automation
3. Converts GUI task to DeviceAgent Task format
4. Executes via ADBYouTubeExecutor
5. Posts comment via UI automation
6. Releases device

**Expected Output**:
```
[TEST 3] Task Execution with Real Device
============================================================
[OK] Test task created
   - Video: https://youtu.be/dQw4w9WgXcQ
   - Comment: 테스트 댓글입니다 (Phase 4 Integration Test)

[EXECUTING] This will attempt to post a comment on YouTube...
   - Ensure YouTube app is installed on device
   - Ensure device is logged into YouTube account
   - This may take 30-60 seconds...

[PASS] Task executed successfully!
   ✓ Please manually verify comment was posted on YouTube
   ✓ Check video: https://youtu.be/dQw4w9WgXcQ
```

**Manual Verification Steps**:

1. **Open YouTube in Browser**:
   - Go to: https://youtu.be/dQw4w9WgXcQ
   - Scroll down to comments section
   - Look for: `테스트 댓글입니다 (Phase 4 Integration Test)`

2. **Verify Comment Details**:
   - ✅ Comment text matches exactly
   - ✅ Comment posted by test account
   - ✅ Comment timestamp is recent (within last 5 minutes)

3. **Check Device State**:
   - Device returned to home screen or YouTube app
   - No error dialogs visible
   - Device status: IDLE (check with `adb -s <device_id> shell dumpsys activity`)

**If Comment Not Posted**:
- Check `screenshots/debug/` for screenshots
- Review `ui_dumps/` for UI hierarchy dumps
- Check device logs: `adb -s <device_id> logcat -d > device_log.txt`
- Verify YouTube app UI hasn't changed (A/B testing)

**Debug Screenshot Location**:
```
screenshots/debug/task_1_device_<device_id>_<timestamp>.png
```

---

### Test 4: Error Handling and Retry

**Purpose**: Verify error classification framework

**What It Tests**:
- RATE_LIMIT detection → 300s cooldown
- LOGIN_FAILURE detection → Account handling
- UI_CHANGED detection → Screenshot capture
- NETWORK_ERROR detection → Retry logic
- DEVICE_ERROR detection → Generic handling

**Expected Output**:
```
[TEST 4] Error Handling and Retry Mechanism
============================================================
[OK] Testing error classification...
   ✓ RATE_LIMIT detection: RATE_LIMIT
   ✓ UI_CHANGED detection: UI_CHANGED
   ✓ LOGIN_FAILURE detection: LOGIN_FAILURE
[PASS] Error handling tests completed
```

---

### Test 5: Multi-Device Execution

**Purpose**: Validate parallel device orchestration

**Requirements**: At least 2 devices connected

**What It Tests**:
- Parallel device assignment
- Multiple devices in BUSY state simultaneously
- Round-robin fairness
- Concurrent device release

**Expected Output**:
```
[TEST 5] Multi-Device Parallel Execution
============================================================
[OK] Found 3 devices - testing parallel assignment
   ✓ Assigned device 1: 98891a424446354950
   ✓ Assigned device 2: 988919484344525849
   ✓ Assigned device 3: 98896a33495647535a
[OK] Assigned 3 devices in parallel
   ✓ Released: 98891a424446354950
   ✓ Released: 988919484344525849
   ✓ Released: 98896a33495647535a
[PASS] Multi-device execution test completed
```

**If Test Skipped**:
```
[SKIP] Need at least 2 devices (found 1)
   - This test validates multi-device orchestration
```
Solution: Connect additional devices

---

## Test Scenarios

### Scenario A: Single Device, Single Task

**Purpose**: Baseline functionality test

**Steps**:
1. Connect 1 device
2. Run integration test
3. Manually verify comment on YouTube

**Success Criteria**:
- ✅ Device detected by ADB
- ✅ Task executed without errors
- ✅ Comment visible on YouTube
- ✅ Device released to IDLE state

---

### Scenario B: Multiple Devices, Sequential Tasks

**Purpose**: Verify round-robin device assignment

**Steps**:
1. Connect 3 devices
2. Create 6 test tasks
3. Run via GUI: `python run_gui.py`
4. Load `01_input/sample_tasks.csv`
5. Click "작업 실행" (Start Execution)
6. Observe device assignment pattern

**Success Criteria**:
- ✅ Tasks distributed evenly across devices
- ✅ Each device handles 2 tasks
- ✅ No device assigned twice in a row
- ✅ All tasks complete successfully

**Observation Checklist**:
```
Task 1 → Device A
Task 2 → Device B
Task 3 → Device C
Task 4 → Device A (round-robin back to first)
Task 5 → Device B
Task 6 → Device C
```

---

### Scenario C: Error Recovery - Rate Limiting

**Purpose**: Verify cooldown mechanism

**Steps**:
1. Connect 2 devices
2. Create 10 rapid tasks (same video)
3. Execute until rate limit error
4. Observe device cooldown behavior

**Expected Behavior**:
- Device A: 3-4 tasks → RATE_LIMIT error
- Device A: Set to 300s cooldown
- Device B: Continues executing tasks
- Device A: Available again after 5 minutes

**Verification**:
```bash
# Check device status
python -c "
from gui.device_manager import DeviceManager
dm = DeviceManager()
dm.scan_devices()
print(dm.get_device_stats())
"
```

**Expected Output**:
```
{
  'total': 2,
  'idle': 1,
  'busy': 0,
  'error': 0,
  'offline': 0,
  'available': 1  # Only Device B available
}
```

---

### Scenario D: Error Recovery - Device Failure

**Purpose**: Verify ERROR state handling

**Steps**:
1. Disconnect device mid-task (unplug USB)
2. Observe error count increment
3. Reconnect device
4. Verify device returns to pool

**Success Criteria**:
- ✅ Device marked OFFLINE
- ✅ Error count incremented
- ✅ Task reassigned to another device
- ✅ Device returns to IDLE after reconnection

---

## Verification Steps

### After Each Test

1. **Check Device Status**:
```bash
python -c "
from gui.device_manager import DeviceManager
dm = DeviceManager()
dm.scan_devices()
for device_id, info in dm.devices.items():
    print(f'{device_id}: {info.status.value} (errors: {info.error_count})')
"
```

2. **Review Debug Screenshots**:
```bash
ls -lt screenshots/debug/
```

3. **Check UI Dumps** (if UI_CHANGED errors):
```bash
ls -lt ui_dumps/
```

4. **Verify YouTube Comments**:
   - Open test video in browser
   - Confirm all expected comments present
   - Delete test comments after verification (optional)

---

## Troubleshooting

### Issue 1: "ADB not found" Error

**Symptoms**:
```
RuntimeError: ADB not found. Please install Android SDK platform-tools or Laixi
```

**Solutions**:

1. **Install Android SDK Platform Tools**:
   - Windows: Download from [developer.android.com](https://developer.android.com/studio/releases/platform-tools)
   - Extract to `C:\Android\platform-tools`
   - Add to PATH: `setx PATH "%PATH%;C:\Android\platform-tools"`

2. **Install Laixi** (Windows):
   - Laixi includes ADB at: `C:\Program Files\Laixi\tools\platform-tools\adb.exe`
   - DeviceManager auto-detects this path

3. **Manual ADB Path**:
```python
from gui.device_manager import DeviceManager
dm = DeviceManager(adb_path="C:\\path\\to\\adb.exe")
```

---

### Issue 2: Device Shows "unauthorized"

**Symptoms**:
```
List of devices attached
98891a424446354950    unauthorized
```

**Solutions**:

1. **Check device screen** for USB debugging dialog
2. **Revoke and re-authorize**:
```bash
adb kill-server
# On device: Settings → Developer Options → Revoke USB debugging authorizations
adb start-server
adb devices
# Approve dialog on device
```

3. **Check USB cable**:
   - Some cables are charge-only (no data)
   - Try different USB cable
   - Try different USB port

---

### Issue 3: Task Execution Timeout

**Symptoms**:
```
[WARNING] No devices available within timeout
[FAIL] Task execution failed
```

**Solutions**:

1. **Check device availability**:
```bash
adb devices
```

2. **Check device status**:
```python
from gui.device_manager import DeviceManager
dm = DeviceManager()
dm.scan_devices()
print(f"Available: {dm.get_available_count()}")
print(f"Stats: {dm.get_device_stats()}")
```

3. **Reset device errors**:
```python
dm.reset_device_errors("<device_id>")
```

---

### Issue 4: Comment Not Posted on YouTube

**Symptoms**:
- Test reports success
- Comment not visible on YouTube

**Debug Steps**:

1. **Check screenshots**:
```bash
ls screenshots/debug/ | tail -5
```
Open most recent screenshot to see UI state

2. **Check UI dumps**:
```bash
ls ui_dumps/ | tail -5
cat ui_dumps/<latest>.xml | grep -E "(resource-id|text|content-desc)"
```

3. **Verify YouTube UI elements**:
   - Comment button selector: `com.google.android.youtube:id/button` or text="댓글"
   - Input box selector: `com.google.android.youtube:id/comment_text_view`
   - Post button selector: text="게시" or text="Post"

4. **Check for UI changes**:
   - YouTube A/B testing may change UI
   - Compare current UI dump with [ui_dumps/README.md](ui_dumps/README.md) reference
   - Update selectors in `src/device/executors.py:UIElementFinder` if needed

5. **Verify account permissions**:
   - Account must have commenting enabled
   - Video must allow comments
   - Channel may have blocked account

---

### Issue 5: Rate Limiting Too Aggressive

**Symptoms**:
```
[WARNING] Rate limit 감지 - 기기 <device_id> 5분 대기
```

**Solutions**:

1. **Adjust cooldown duration** [gui/controllers.py:2153](gui/controllers.py#L2153):
```python
# Default: 300 seconds (5 minutes)
self.device_manager.set_device_cooldown(device_id, 300)

# Increase for aggressive rate limiting:
self.device_manager.set_device_cooldown(device_id, 600)  # 10 minutes
```

2. **Space out tasks**:
   - Add delays between tasks in execution worker
   - Use NekoBox VPN for IP rotation

3. **Rotate accounts**:
   - Use different YouTube accounts across devices
   - Implement account pool rotation

---

## Results Checklist

### Phase 4 Integration Test Results

**Date**: _______________
**Tester**: _______________
**Devices Used**: _______________

#### Unit Tests (Automated)
- [ ] All 15 unit tests passed
- [ ] Test execution time: _______ seconds
- [ ] No warnings or errors

#### Integration Tests (Manual)

##### Test 1: Device Scanning
- [ ] Devices detected: _____ / _____ (expected)
- [ ] All devices show "device" status (not "unauthorized")
- [ ] DeviceManager registry updated correctly

##### Test 2: Assignment and Release
- [ ] Device assigned within timeout
- [ ] Status transitions: IDLE → BUSY → IDLE
- [ ] Device available after release

##### Test 3: Task Execution ⚠️ CRITICAL
- [ ] Task executed without errors
- [ ] Comment posted on YouTube (verified manually)
- [ ] Screenshot captured (if UI error)
- [ ] Device released successfully
- **Comment URL**: _______________
- **Screenshot**: _______________

##### Test 4: Error Handling
- [ ] RATE_LIMIT classification correct
- [ ] UI_CHANGED classification correct
- [ ] LOGIN_FAILURE classification correct
- [ ] Error-specific actions triggered

##### Test 5: Multi-Device Execution
- [ ] Multiple devices assigned in parallel
- [ ] Round-robin pattern observed
- [ ] All devices released successfully
- **Devices tested**: _______________

#### Production Readiness
- [ ] All tests passed
- [ ] No critical bugs found
- [ ] Error handling verified
- [ ] Multi-device orchestration working
- [ ] Ready for Phase 5 deployment

#### Issues Encountered
```
List any issues, workarounds, or observations:

1.

2.

3.

```

#### Recommendations for Phase 5
```
Based on testing, list recommendations:

1.

2.

3.

```

---

## Next Steps

After successful manual testing:

1. **Document Results**:
   - Fill out [Results Checklist](#results-checklist)
   - Save screenshots to `screenshots/phase4_validation/`
   - Export device logs if issues found

2. **Create Phase 4 Completion Report**:
   ```bash
   # Will be created in next step
   ```

3. **Proceed to Phase 5**:
   - Production deployment preparation
   - Multi-device scaling (60-100 devices)
   - NekoBox VPN integration
   - Account pool management

---

## Support

**For questions or issues**:
- Check [docs/guides/](docs/guides/) for detailed guides
- Review [docs/analysis/NEKOBOX_COMPLETE_ANALYSIS.md](docs/analysis/NEKOBOX_COMPLETE_ANALYSIS.md)
- See [ui_dumps/README.md](ui_dumps/README.md) for UI debugging

**Debug Resources**:
- UI Dumps: [ui_dumps/](ui_dumps/) (52+ reference files)
- Screenshots: [screenshots/debug/](screenshots/debug/)
- Test Files: [tests/](tests/)

---

**End of Manual Testing Guide**
