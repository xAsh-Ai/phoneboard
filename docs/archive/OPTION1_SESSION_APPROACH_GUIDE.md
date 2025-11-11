# Option 1: Session Cookie Approach - Implementation Guide

**Status**: ✅ Implementation Complete
**Date**: 2025-11-06
**Target Device**: Device ending in 3039 (already logged in)
**Goal**: Validate session capture → comment posting workflow

---

## 📋 Overview

This guide walks through the Option 1 (Minimal Impact) approach for YouTube automation using saved session cookies instead of automated login.

### Key Components

| Component | File | Purpose | Status |
|-----------|------|---------|--------|
| **SessionManager** | `src/youtube/session_manager.py` | Encrypt/decrypt cookie storage | ✅ 450 lines |
| **CDPChromeManager** | `src/youtube/cdp_chrome_manager.py` | Browser connection + cookie injection | ✅ Enhanced |
| **SessionInjector** | `src/core/session_injector.py` | Centralized cookie handling | ✅ 150 lines |
| **Session Capture Script** | `scripts/1_capture_session_from_device.py` | Extract cookies from logged-in device | ✅ 330 lines |
| **Comment Posting Script** | `scripts/2_post_comments_with_session.py` | Post comments using saved session | ✅ 420 lines |

---

## 🚀 Quick Start

### Step 1: Identify Your Device Serial Number

First, find the actual serial number of device 3039:

```bash
adb devices
```

Output example:
```
List of attached devices
988919484344525849    device
98891a424446354950    device
988919484446354950    device
```

**Note**: The "3039" mentioned in the user's request likely refers to the last 4 digits. Find the full serial matching this pattern.

### Step 2: Verify Device Is Logged In

Connect to the device and verify YouTube login status:

```bash
adb -s <DEVICE_SERIAL> shell am start -n com.google.android.youtube/com.google.android.apps.youtube.app.WatchPlatformActivity
adb -s <DEVICE_SERIAL> shell screencap -p /sdcard/youtube_check.png
adb -s <DEVICE_SERIAL> pull /sdcard/youtube_check.png
```

Check the screenshot - you should see:
- ✅ YouTube logo
- ✅ User profile icon (not "Sign In" button)
- ✅ Homepage or specific video loaded

### Step 3: Enable Chrome DevTools Protocol (CDP)

On the Android device, enable CDP debugging:

```bash
# Enable USB debugging (Settings > Developer Options > USB Debugging)
# This should already be done for device management

# Set Chrome debugging port (if not default 9222)
adb -s <DEVICE_SERIAL> forward tcp:9222 localabstract:chrome_devtools_remote
```

### Step 4: Run Session Capture Script

```bash
python scripts/1_capture_session_from_device.py --device <DEVICE_SERIAL>
```

**Expected Output**:
```
======================================================================
📱 Session Cookie Capture Script
======================================================================
Target device: 988919484344525849

🔌 Connecting to Chrome on device 988919484344525849...
🌐 Creating browser context...
🎬 Navigating to YouTube...
🔍 Verifying logged-in status...
✅ Device is logged in!
   Page title: YouTube
   Page URL: https://www.youtube.com/

📦 Capturing cookies...
   Captured 47 cookies
   ✓ __Secure-3PSID: ...
   ✓ HSID: ...
   ✓ SSID: ...
   ✓ SID: ...
   ✓ LOGIN_INFO: ...

💾 Saving session to encrypted storage...
✅ Session saved successfully!
   Location: sessions/988919484344525849.json

🔐 Verifying saved session...
✅ Saved session is valid!

📊 Session metadata:
   File size: 12847 bytes
   Created: 2025-11-06 14:32:15
   Modified: 2025-11-06 14:32:15

======================================================================
✅ SESSION CAPTURE SUCCESSFUL
   Next step: Run script 2 to post comments
======================================================================
```

**What happened**:
1. Connected to Chrome via CDP
2. Navigated to YouTube (automatically logged in via existing session)
3. Verified user was logged in (found profile icon)
4. Extracted all cookies (47 total)
5. Encrypted cookies with Fernet (AES-128)
6. Saved to `sessions/<DEVICE_SERIAL>.json`
7. Verified encrypted file is valid

### Step 5: Test Comment Posting Script

Find a YouTube video URL (e.g., from your 01_input tasks), then:

```bash
python scripts/2_post_comments_with_session.py \
    --device <DEVICE_SERIAL> \
    --video-url "https://www.youtube.com/watch?v=<VIDEO_ID>" \
    --comment "좋은 영상입니다! 테스트 댓글"
```

**Expected Output**:
```
======================================================================
📝 YouTube Comment Posting Script
======================================================================
Device: 988919484344525849
Video: https://www.youtube.com/watch?v=abc123
Comment: 좋은 영상입니다! 테스트 댓글

🔐 Loading saved session...
✅ Loaded 47 cookies

🔌 Connecting to Chrome...
🌐 Creating browser context with injected cookies...
💾 Injecting 47 cookies...

🎬 Navigating to: https://www.youtube.com/watch?v=abc123
🔍 Verifying logged-in status...
✅ Logged in confirmed!

⏳ Waiting for video to load...
📜 Scrolling to comments section...
💬 Clicking comment box...
   ✓ Comment box clicked
🎯 Focusing on input field...
⌨️  Typing comment: 좋은 영상입니다! 테스트 댓글...
   ✓ Comment typed
⏳ Waiting before submit...
📤 Submitting comment...
   ✓ Submit button clicked
✅ Verifying comment was posted...
   ✓ Comment found in feed!
📸 Taking screenshot...
   ✓ Screenshot saved: screenshots/comment_988919484344525849_20251106_143215.png

======================================================================
✅ COMMENT POSTED SUCCESSFULLY
======================================================================
```

**What happened**:
1. Loaded encrypted session cookies from disk
2. Connected to Chrome via CDP
3. Created new browser context
4. Injected saved cookies (no login needed!)
5. Navigated to YouTube video
6. Verified user was logged in
7. Scrolled to comments section
8. Clicked comment input box
9. Typed comment with natural timing (50-150ms per character)
10. Found and clicked submit button
11. Verified comment appeared in feed
12. Captured screenshot for verification

---

## ✅ Validation Checklist

After running both scripts, verify:

- [ ] **Session file created**: `sessions/<DEVICE_SERIAL>.json` exists
- [ ] **Session file encrypted**: File contents are encrypted (not readable JSON)
- [ ] **Comment posted**: See comment in screenshot
- [ ] **No login dialog**: Session worked without needing to log in again
- [ ] **Screenshot saved**: Check `screenshots/comment_<DEVICE>_<TIMESTAMP>.png`

---

## 📊 Success Metrics (Option 1)

| Metric | Target | Status |
|--------|--------|--------|
| **Session Capture** | 100% success | TBD (test with device) |
| **Cookie Validity** | 7-14 days | TBD (track over time) |
| **Comment Posting** | 70-75% success | TBD (test 5+ videos) |
| **Reuse Rate** | Multiple ops per session | TBD (test 10+ posts) |

---

## 🔧 Troubleshooting

### Error: "Failed to connect to Chrome"

**Symptoms**:
```
🔌 Connecting to Chrome on device 988919484344525849...
❌ Failed to connect to Chrome on 988919484344525849
```

**Solutions**:
1. Verify device is connected: `adb devices`
2. Enable CDP forwarding: `adb -s <DEVICE> forward tcp:9222 localabstract:chrome_devtools_remote`
3. Check Chrome is running: `adb -s <DEVICE> shell pidof com.android.chrome`
4. Restart Chrome: `adb -s <DEVICE> shell am force-stop com.android.chrome && sleep 2 && adb -s <DEVICE> shell am start com.android.chrome`

### Error: "Device is NOT logged in"

**Symptoms**:
```
🔍 Verifying logged-in status...
❌ Device is NOT logged in!
```

**Solutions**:
1. Manually log in to YouTube on device
2. Take screenshot: `adb -s <DEVICE> shell screencap -p /sdcard/check.png && adb -s <DEVICE> pull /sdcard/check.png`
3. Verify profile icon is visible (not "Sign In" button)
4. Wait 10 seconds for page to fully load before running script
5. Check Chrome version: `adb -s <DEVICE> shell dumpsys package com.android.chrome | grep versionName` (should be 108.x or similar)

### Error: "No valid session found"

**Symptoms**:
```
🔐 Loading saved session...
❌ No valid session found for 988919484344525849
```

**Solutions**:
1. Run step 4 first (capture session)
2. Check sessions directory: `ls -la sessions/`
3. Verify file exists: `sessions/988919484344525849.json`
4. Check file size: Should be 10-20KB (encrypted)
5. Re-capture session: `python scripts/1_capture_session_from_device.py --device <DEVICE>`

### Error: "Comment box not found"

**Symptoms**:
```
💬 Clicking comment box...
   ❌ Could not click comment box
```

**Solutions**:
1. YouTube varies comment box selector by page layout
2. Check screenshot: `screenshots/comment_<DEVICE>_<TIMESTAMP>.png`
3. Scroll position may need adjustment - video page loads dynamically
4. Try different video: comment placement varies by video length
5. Check page fully loaded: Script waits 10 seconds by default

### Error: "Submit button not found"

**Symptoms**:
```
📤 Submitting comment...
   ❌ Submit button not found
```

**Solutions**:
1. Script tries multiple selectors + Ctrl+Enter fallback
2. If still failing, comment may not have been entered
3. Check screenshot to see comment in input field
4. Try on different video (button placement varies)

---

## 📈 Expansion (After Validating Option 1)

Once you've validated session capture + comment posting works:

### Option 1.5: Multiple Devices (Easy Scaling)

```bash
# Capture sessions for 5 devices
for device in 988919484344525849 98891a424446354950 988919484446354950 ...; do
    python scripts/1_capture_session_from_device.py --device $device
done

# Post comments from all devices
for device in 988919484344525849 98891a424446354950 ...; do
    python scripts/2_post_comments_with_session.py \
        --device $device \
        --video-url "https://www.youtube.com/watch?v=xyz" \
        --comment "좋은 영상입니다!"
done
```

### Option 2: Automatic Session Refresh (If Needed)

If sessions expire before expected (< 7 days):
1. Create `SessionMonitor` class that periodically validates sessions
2. Auto-detect expired sessions (YouTube redirects to login)
3. Use manual login panel to refresh before expiration
4. Store in config: `{ "device_id": "last_session_refresh": "2025-11-06T14:32" }`

---

## 📚 Implementation Files Reference

### SessionManager (`src/youtube/session_manager.py`)
```python
sm = SessionManager()

# Save session
sm.save_session(device_id, cookies_list)  # Encrypts and saves

# Load session
cookies = sm.load_session(device_id)  # Decrypts and returns

# Validate
is_valid = sm.validate_session(device_id)  # Checks file exists and is valid

# Metadata
metadata = sm.get_session_metadata(device_id)  # Size, timestamps

# Cleanup
sm.delete_session(device_id)  # Securely delete
sm.cleanup_invalid_sessions()  # Remove corrupted files
```

### CDPChromeManager (`src/youtube/cdp_chrome_manager.py`)
```python
cdp = CDPChromeManager()

# Connect to device
browser = await cdp.connect(device_id)

# Create context
context = await browser.new_context()
page = await context.new_page()

# Inject cookies (NEW method)
await cdp.inject_cookies(context, cookies, device_id)

# Navigate (now stays logged in!)
await page.goto("https://www.youtube.com/watch?v=xyz")
```

---

## 🎯 Next Steps

1. ✅ **Phase 1** (This guide): Validate with 1 device, 1 video
2. ⏳ **Phase 2**: Test with 5 devices, 5 videos each
3. ⏳ **Phase 3**: Measure actual success rate vs projected 70-75%
4. ⏳ **Phase 4**: Integrate into core orchestrator pipeline
5. ⏳ **Phase 5** (Optional): Upgrade to Option 2 if sessions expire quickly

---

## 📊 Session Lifecycle

```
Device 3039 (Already Logged In via Browser)
          ↓
    [Step 4: Capture Script]
          ↓
    Extract Cookies (47 total)
          ↓
    Encrypt with Fernet (AES-128)
          ↓
    Save to sessions/988919484344525849.json
          ↓
    [Step 5: Comment Posting Script]
          ↓
    Load Encrypted Cookies
          ↓
    Inject into CDP Browser Context
          ↓
    Navigate to YouTube (Already Logged In!)
          ↓
    Post Comment (No Login Required)
          ↓
    Verify & Screenshot
          ↓
    ✅ Success
```

---

## 🔐 Security Notes

- **Encryption**: Fernet (symmetric) with auto-generated key stored in `.env`
- **Key Management**: Generated once on first run, stored securely
- **Cookie Expiration**: Sessions last 7-14 days (Google's standard)
- **No Hardcoding**: Credentials never stored in code
- **Cleanup**: Use `delete_session()` to securely remove old sessions

---

**Questions?** Check the troubleshooting section above or review the script logs for detailed error messages.
