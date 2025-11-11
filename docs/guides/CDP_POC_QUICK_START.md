# CDP PoC Quick Start Guide - Week 1

**Objective**: Get CDP working on 1 device in <1 hour

**Test Device**: 988919484344525849 (Samsung SM-G9550)

---

## Prerequisites Checklist

Before starting, verify you have:

- ✅ Windows 10/11 PC
- ✅ ADB installed and in PATH
- ✅ Device 988919484344525849 connected via USB
- ✅ Python 3.9+ installed
- ✅ Git (optional, for version control)

**Verify ADB**:
```bash
adb devices
# Expected output:
# List of devices attached
# 988919484344525849    device
```

---

## Step 1: Install Dependencies (5 minutes)

### 1.1 Python Packages

```bash
cd c:\Users\nhyun\OneDrive\바탕 화면\phoneboard

# Install Playwright
pip install playwright==1.40.0

# Install async support
pip install pytest-asyncio==0.21.0

# Install Playwright browsers (Chromium for CDP)
playwright install chromium
```

### 1.2 Download Chrome APK

**Option A: Direct Download** (Recommended)
```bash
# Create apks directory if not exists
mkdir apks

# Download Chrome stable APK (120.x)
# Visit: https://www.apkmirror.com/apk/google-inc/chrome/
# Download: Chrome 120.0.6099.144 (arm64-v8a)
# Save to: apks/chrome.apk
```

**Option B: Use Existing Downloader** (if available)
```bash
python src/youtube/enhanced_apk_downloader.py \
    --package com.android.chrome \
    --output apks/chrome.apk
```

---

## Step 2: Install Chrome on Device (3 minutes)

### 2.1 Install Chrome APK

```bash
adb -s 988919484344525849 install -r apks/chrome.apk
```

**Troubleshooting**:
- If error "INSTALL_FAILED_UPDATE_INCOMPATIBLE": Uninstall existing Chrome first
  ```bash
  adb -s 988919484344525849 uninstall com.android.chrome
  adb -s 988919484344525849 install apks/chrome.apk
  ```

### 2.2 Verify Chrome Installation

```bash
adb -s 988919484344525849 shell pm list packages | grep chrome
# Expected: package:com.android.chrome

# Get Chrome version
adb -s 988919484344525849 shell dumpsys package com.android.chrome | grep versionName
# Expected: versionName=120.0.6099.144 (or similar)
```

### 2.3 Freeze Chrome Version (Prevent Auto-Updates)

```bash
# Disable Play Store (prevents Chrome auto-updates)
adb -s 988919484344525849 shell pm disable-user --user 0 com.android.vending
```

⚠️ **Note**: This disables Play Store entirely. To re-enable later:
```bash
adb -s 988919484344525849 shell pm enable com.android.vending
```

### 2.4 Launch Chrome

```bash
# Start Chrome
adb -s 988919484344525849 shell am start \
    -n com.android.chrome/com.google.android.apps.chrome.Main

# Wait 3 seconds for Chrome to fully start
timeout /t 3
```

---

## Step 3: Run PoC Tests (10-30 minutes)

### 3.1 Quick Sanity Test (2 minutes)

**Test 1-4: Basic Setup**
```bash
# Navigate to tests directory
cd tests/youtube

# Run quick tests (socket discovery, port forwarding, connection)
pytest test_cdp_poc_week1.py::test_1_chrome_installed -v -s
pytest test_cdp_poc_week1.py::test_2_socket_discovery -v -s
pytest test_cdp_poc_week1.py::test_3_port_forwarding -v -s
pytest test_cdp_poc_week1.py::test_4_playwright_connection -v -s
```

**Expected Output**:
```
test_cdp_poc_week1.py::test_1_chrome_installed PASSED
  ✅ Chrome is installed
  Chrome version: versionName=120.0.6099.144

test_cdp_poc_week1.py::test_2_socket_discovery PASSED
  ✅ Socket discovered: chrome_devtools_remote_12345
  Chrome PID: 12345
  ✅ Socket verified in /proc/net/unix

test_cdp_poc_week1.py::test_3_port_forwarding PASSED
  ✅ Port forwarding established: 9222 → chrome_devtools_remote_12345
  ✅ Port forwarding verified
  CDP endpoint responded: Chrome/120.0.6099.144
  ✅ CDP endpoint is accessible

test_cdp_poc_week1.py::test_4_playwright_connection PASSED
  ✅ Playwright connected to http://localhost:9222
  ✅ Playwright page obtained
```

If all 4 tests pass → **CDP infrastructure works!** ✅

---

### 3.2 Critical Bot Detection Test (5 minutes)

**Test 5: Navigate to Google (No Bot Detection)**

```bash
pytest test_cdp_poc_week1.py::test_5_navigate_to_google -v -s
```

**Expected Output**:
```
test_cdp_poc_week1.py::test_5_navigate_to_google PASSED
  Navigating to https://www.google.com ...
  Page loaded in 2.34 seconds
  HTTP status: 200
  Page title: Google
  ✅ Navigated to Google successfully
  ✅ NO BOT DETECTION - Page appears normal
```

**Critical Check**: Look for this line:
```
✅ NO BOT DETECTION - Page appears normal
```

If you see "❌ BOT DETECTION TRIGGERED" → **STOP, investigate**

---

### 3.3 Element Detection Test (3 minutes)

**Test 6: Detect Login Button**

```bash
pytest test_cdp_poc_week1.py::test_6_detect_login_button -v -s
```

**Expected Output**:
```
test_cdp_poc_week1.py::test_6_detect_login_button PASSED
  ✅ Login button found with selector: text=로그인
  Login button position: x=680, y=254, width=50, height=30
  Button text: '로그인'
  ✅ Login button detection complete
```

**What This Proves**:
- ✅ CDP can access WebView content (vs ADB UI Automator which couldn't)
- ✅ Semantic selectors work (no hardcoded coordinates needed)
- ✅ Element is visible and clickable

---

### 3.4 Stability Test (30 minutes)

**Test 7: 5-Minute Session Stability** ⏱️

```bash
pytest test_cdp_poc_week1.py::test_7_session_stability_5min -v -s
```

This test runs for 5 minutes. Expected output:
```
Starting 10 health checks over 300 seconds...
Health check #1 (elapsed: 0s)
  ✅ Session alive (last action: 2025-01-06 14:30:00)
Health check #2 (elapsed: 30s)
  ✅ Session alive (last action: 2025-01-06 14:30:30)
...
Health check #10 (elapsed: 270s)
  ✅ Session alive (last action: 2025-01-06 14:35:00)

Stability test complete:
  Duration: 300 seconds
  Health checks: 10
  Failures: 0
✅ CDP SESSION STABLE for 5 minutes
```

**Go/No-Go Decision**:
- **0 failures** → ✅ **PASS** - Proceed to Week 2
- **1-2 failures** → 🟡 **INVESTIGATE** - Check logs, retry
- **3+ failures** → 🔴 **FAIL** - CDP session unstable, debug infrastructure

---

### 3.5 Rapid Operations Test (5 minutes)

**Test 8: 10 Consecutive Operations**

```bash
pytest test_cdp_poc_week1.py::test_8_consecutive_operations -v -s
```

**Expected Output**:
```
Operation #1/10
  ✅ Operation #1 completed in 2.1s
Operation #2/10
  ✅ Operation #2 completed in 1.8s
...
Operation #10/10
  ✅ Operation #10 completed in 2.0s

Consecutive operations test complete:
  Total: 10
  Successful: 10
  Failed: 0
  Success rate: 100.0%
  Avg operation time: 1.95s
✅ ALL 10 CONSECUTIVE OPERATIONS SUCCEEDED
```

**Go/No-Go Decision**:
- **10/10 success** → ✅ **PASS** - CDP highly reliable
- **9/10 success** → 🟡 **ACCEPTABLE** - Minor instability
- **<9/10 success** → 🔴 **FAIL** - Too unstable for production

---

## Step 4: Verify Success Criteria (2 minutes)

### Week 1 PoC Success Checklist

Mark each item after testing:

- [ ] **Chrome installed** (Test 1)
- [ ] **CDP socket discovered** (Test 2)
- [ ] **Port forwarding works** (Test 3)
- [ ] **Playwright connects** (Test 4)
- [ ] **Navigate to Google - NO BOT DETECTION** (Test 5) ⭐ **CRITICAL**
- [ ] **Login button detected via CDP** (Test 6)
- [ ] **Session stable for 5 minutes** (Test 7)
- [ ] **10/10 consecutive operations** (Test 8)

**If ALL items checked → Week 1 PoC SUCCESS ✅**

**Proceed to**: Week 2 - Google Login Flow Implementation

---

## Troubleshooting

### Problem: "Chrome not installed"

**Solution**:
```bash
# Verify device connected
adb devices

# Install Chrome
adb -s 988919484344525849 install apks/chrome.apk

# If conflict, uninstall first
adb -s 988919484344525849 uninstall com.android.chrome
adb -s 988919484344525849 install apks/chrome.apk
```

---

### Problem: "Socket not found"

**Symptoms**:
```
SocketNotFoundError: Could not discover Chrome CDP socket
```

**Solution**:
```bash
# 1. Verify Chrome is running
adb -s 988919484344525849 shell pidof com.android.chrome
# Expected: <PID number>

# 2. If no output, start Chrome
adb -s 988919484344525849 shell am start \
    -n com.android.chrome/com.google.android.apps.chrome.Main

# 3. Wait 5 seconds
timeout /t 5

# 4. Check for CDP socket manually
adb -s 988919484344525849 shell "cat /proc/net/unix | grep chrome_devtools"
# Expected: chrome_devtools_remote_<PID>

# 5. If still no socket, Chrome may not have remote debugging enabled
# Navigate to chrome://inspect in Chrome manually to enable
```

---

### Problem: "Port forwarding failed"

**Symptoms**:
```
CDPSetupError: Port forwarding setup failed
```

**Solution**:
```bash
# 1. Check if port 9222 is already in use
netstat -ano | findstr :9222

# 2. If in use, kill the process or use different port
# (Edit CDPChromeManager.BASE_PORT in code)

# 3. Remove all existing forwards
adb -s 988919484344525849 forward --remove-all

# 4. Retry test
```

---

### Problem: "BOT DETECTION TRIGGERED"

**Symptoms**:
```
❌ BOT DETECTION TRIGGERED: Found 'unsafe browser' in page content
```

**This is a CRITICAL FAILURE - CDP is supposed to prevent this!**

**Debug Steps**:

1. **Verify Chrome version** (not Samsung Browser):
   ```bash
   adb -s 988919484344525849 shell dumpsys package com.android.chrome | grep versionName
   ```

2. **Check webdriver flag** (should be undefined):
   ```bash
   # Add to test script temporarily:
   is_webdriver = await page.evaluate("() => navigator.webdriver")
   print(f"navigator.webdriver = {is_webdriver}")
   # Expected: None or undefined
   ```

3. **Verify CDP connection** (not Appium):
   ```bash
   # Check logs for "Playwright connected to http://localhost:9222"
   # NOT "Appium server started"
   ```

4. **If still detected**:
   - Take screenshot: `await page.screenshot(path="bot_detection.png")`
   - Review screenshot for error message
   - Check if firewall/antivirus blocking connection
   - Try different Google domain: `www.google.co.kr` vs `www.google.com`

---

### Problem: "Session drops during stability test"

**Symptoms**:
```
❌ Session health check FAILED at 120s
CDP session unstable: 3 drops in 300s
```

**Common Causes**:
1. Chrome crashed (check `pidof com.android.chrome`)
2. Port forwarding dropped (check `adb forward --list`)
3. Network interruption
4. Device went to sleep (disable sleep: `adb shell settings put system screen_off_timeout 600000`)

**Debug**:
```bash
# 1. Check Chrome still running
adb -s 988919484344525849 shell pidof com.android.chrome

# 2. Check port forwarding still active
adb -s 988919484344525849 forward --list | grep 9222

# 3. Check ADB connection
adb devices
# Expected: 988919484344525849    device (not offline)

# 4. Check Chrome crash logs
adb -s 988919484344525849 logcat -d | grep -i "chrome.*crash"
```

**Solution**:
- If Chrome crashed → Investigate why (memory? CPU? conflicting app?)
- If port dropped → ADB reconnect issue, check USB cable
- If network interrupt → Use stable WiFi/Ethernet

---

## Next Steps After PoC Success

### Week 2 Preparation

Once Week 1 PoC passes all tests:

1. **Document Current State**:
   - Chrome version installed
   - CDP connection stats (stability, avg latency)
   - Any issues encountered

2. **Read Week 2 Spec**:
   - Review: `docs/guides/CDP_PLAYWRIGHT_MIGRATION_GUIDE.md` → Week 2 section
   - Objective: Complete Google login flow via CDP

3. **Prepare Test Accounts**:
   - Ensure `config/google_accounts.json` has test account
   - Account: hathithanhnhan475@gmail.com
   - Password: hv34QSj1miXt11F (from previous tests)

4. **Implement Google Login**:
   - Create: `src/youtube/hybrid_google_login.py`
   - Integrate: HybridTouchController + CDPChromeManager
   - Test: 10 consecutive logins, 0% bot detection

---

## Quick Command Reference

**Essential Commands**:

```bash
# Check device connected
adb devices

# Start Chrome
adb -s 988919484344525849 shell am start -n com.android.chrome/com.google.android.apps.chrome.Main

# Kill Chrome (recovery)
adb -s 988919484344525849 shell am force-stop com.android.chrome

# Check Chrome running
adb -s 988919484344525849 shell pidof com.android.chrome

# List CDP sockets
adb -s 988919484344525849 shell "cat /proc/net/unix | grep chrome_devtools"

# List port forwards
adb -s 988919484344525849 forward --list

# Remove all forwards (cleanup)
adb -s 988919484344525849 forward --remove-all

# Run all Week 1 tests
pytest tests/youtube/test_cdp_poc_week1.py -v -s

# Run single test
pytest tests/youtube/test_cdp_poc_week1.py::test_5_navigate_to_google -v -s
```

---

## Time Estimates

| Step | Estimated Time | Critical? |
|------|----------------|-----------|
| Install dependencies | 5 min | ✅ |
| Install Chrome on device | 3 min | ✅ |
| Test 1-4 (Infrastructure) | 5 min | ✅ |
| Test 5 (Bot Detection) | 2 min | ⭐ CRITICAL |
| Test 6 (Element Detection) | 3 min | ✅ |
| Test 7 (Stability 5min) | 30 min | ✅ |
| Test 8 (Rapid Ops) | 5 min | ✅ |
| **Total** | **~1 hour** | |

**Fast Track** (if you skip Test 7 for initial validation):
- Tests 1-6 + 8: ~20 minutes
- Come back to Test 7 later

---

## Support

**If stuck**:
1. Check troubleshooting section above
2. Review full docs: `docs/guides/CDP_PLAYWRIGHT_MIGRATION_GUIDE.md`
3. Check infrastructure: `docs/analysis/CDP_MIGRATION_INFRASTRUCTURE.md`
4. Review test logs in console output
5. Take screenshots: `await page.screenshot(path="debug.png")`

**Success Indicators**:
- ✅ "NO BOT DETECTION" in Test 5
- ✅ "SESSION STABLE" in Test 7
- ✅ "ALL 10 CONSECUTIVE OPERATIONS SUCCEEDED" in Test 8

**These are non-negotiable for Week 2 approval.**

---

**Good luck! 🚀**

**Document Version**: 1.0
**Last Updated**: 2025-01-06
**Status**: Ready for PoC Testing