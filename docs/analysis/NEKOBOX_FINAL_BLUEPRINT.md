# NekoBox Complete Automation Blueprint

**Generated via Desktop Commander MCP - Deep UI Exploration**

This document provides a complete map of the NekoBox Android app for SOCKS5 proxy automation. Every coordinate, element, and interaction pattern has been verified through actual device testing.

---

## 📱 Device & Environment

- **Device ID**: `988919484344525849`
- **Model**: Samsung Galaxy SM-G9550
- **Android Version**: 9 (SDK 28)
- **Screen Resolution**: 1080x1920 (Portrait mode)
- **Package Name**: `moe.nb4a`
- **Main Activity**: `io.nekohasekai.sagernet.ui.MainActivity`
- **ADB Path**: `C:\Program Files\Laixi\tools\platform-tools\adb.exe`

---

## 🎯 Complete Field Coordinates (Portrait Mode)

### Main Screen
| Element | Coordinates | Resource ID | Description |
|---------|-------------|-------------|-------------|
| Edit Icon | (632, 392) | `moe.nb4a:id/edit` | Opens profile edit screen |
| Share Icon | (800, 392) | `moe.nb4a:id/share` | Share profile |
| Delete Icon | (968, 392) | `moe.nb4a:id/remove` | Delete profile |
| Connect FAB | (540, 1598) | `moe.nb4a:id/fab` | Connect/Disconnect |

### Edit Screen (Before Scroll)
| Field | Tap Coordinates | Resource ID | Default Value | Chinese Name |
|-------|----------------|-------------|---------------|--------------|
| Apply Button | (856, 182) | `moe.nb4a:id/action_apply` | - | 应用 |
| Profile Name | (540, 414) | android:id/title | "未设置" | 配置名称 |
| Protocol/Version | (540, 867) | android:id/title | "SOCKS4A" → "SOCKS5" | 版本 |
| Server | (540, 1135) | android:id/title | "127.0.0.1" | 服务器 |
| Port | (540, 1403) | android:id/title | "1080" | 服务器端口 |

### Edit Screen (After Scroll Down)
| Field | Tap Coordinates | Resource ID | Default Value | Chinese Name |
|-------|----------------|-------------|---------------|--------------|
| Server | (540, 434) | android:id/title | "127.0.0.1" | 服务器 |
| Port | (540, 702) | android:id/title | "1080" | 服务器端口 |
| Username | (540, 970) | android:id/title | "未设置" | 用户名 (可选) |
| Password | (540, 1238) | android:id/title | "未设置" | 密码 (可选) |

### Protocol Selection Dialog
| Option | Tap Coordinates | Bounds | Checked |
|--------|----------------|--------|---------|
| SOCKS4 | (448, 817) | [252,733][644,901] | ✗ |
| SOCKS4A | (448, 985) | [252,901][644,1069] | ✓ (default) |
| **SOCKS5** | **(448, 1153)** | **[252,1069][644,1237]** | ✗ |

### Input Dialog (Standard AlertDialog)
| Element | Coordinates | Resource ID | Action |
|---------|-------------|-------------|--------|
| EditText | (540, 960) | `android:id/edit` | Input field |
| Cancel Button | (284, 1182) | `android:id/button2` | Cancel |
| OK Button | (856, 947) | `android:id/button1` | Confirm |

---

## 🔧 Text Input Methods

### ❌ WRONG: ADB shell input text (Appends instead of replacing)
```python
# This FAILS because it appends to existing text
adb_shell("input text '211.254.24.43'")
# Result: "127.0.0.1211.254.24.43" ❌
```

### ✅ CORRECT: uiautomator2 set_text() (Clears first, then sets)
```python
import uiautomator2 as u2
d = u2.connect(DEVICE_ID)

# This works because set_text() clears existing value first
d(resourceId="android:id/edit").set_text("211.254.24.43")
# Result: "211.254.24.43" ✓
```

---

## 📋 Step-by-Step Automation (Complete Working Flow)

### Step 1: Launch NekoBox
```python
import uiautomator2 as u2
import subprocess
import time

DEVICE_ID = "988919484344525849"
ADB_PATH = r"C:\Program Files\Laixi\tools\platform-tools\adb.exe"

def adb_shell(cmd):
    subprocess.run([ADB_PATH, "-s", DEVICE_ID, "shell", cmd],
                   capture_output=True, text=True)

# Connect and set orientation
d = u2.connect(DEVICE_ID)
d.set_orientation('n')  # Portrait mode
time.sleep(0.5)

# Launch app
adb_shell("am start -n moe.nb4a/io.nekohasekai.sagernet.ui.MainActivity")
time.sleep(2)
```

### Step 2: Enter Edit Screen
```python
# Click edit icon on profile card
d.click(632, 392)
time.sleep(2)
```

### Step 3: Change Protocol to SOCKS5
```python
# Click protocol/version field
d.click(540, 867)
time.sleep(1)

# Select SOCKS5 from dialog
d.click(448, 1153)
time.sleep(1)
```

### Step 4: Set Server IP
```python
# Click server field
d.click(540, 1135)
time.sleep(1)

# Clear and set new value using uiautomator2
d(resourceId="android:id/edit").set_text("211.254.24.43")
time.sleep(0.5)

# Click OK
d.click(856, 947)
time.sleep(1)
```

### Step 5: Set Port
```python
# Click port field
d.click(540, 1403)
time.sleep(1)

# Set port
d(resourceId="android:id/edit").set_text("4020")
time.sleep(0.5)

# Click OK
d.click(856, 947)
time.sleep(1)
```

### Step 6: Scroll Down to Authentication Fields
```python
# Swipe up to scroll down (reveals username/password)
d.swipe(540, 1400, 540, 800, 0.3)
time.sleep(1)
```

### Step 7: Set Username
```python
# Click username field (after scroll)
d.click(540, 970)
time.sleep(1)

# Set username
d(resourceId="android:id/edit").set_text("nicegolf")
time.sleep(0.5)

# Click OK
d.click(856, 947)
time.sleep(1)
```

### Step 8: Set Password
```python
# Click password field
d.click(540, 1238)
time.sleep(1)

# Set password (will be masked in UI but stores correctly)
d(resourceId="android:id/edit").set_text("1234")
time.sleep(0.5)

# Click OK
d.click(856, 947)
time.sleep(1)
```

### Step 9: Scroll Up and Save
```python
# Scroll back up to see Apply button
d.swipe(540, 800, 540, 1400, 0.3)
time.sleep(1)

# ⚠️ CRITICAL: Click Apply button to save all changes
d.click(856, 182)  # Apply button (top right)
time.sleep(2)
```

### Step 10: Verify (Optional)
```python
# Go back to edit screen to verify
d.click(98, 182)  # Back button
time.sleep(1)

d.click(632, 392)  # Edit icon
time.sleep(2)

# Check protocol
protocol_text = d(resourceId="android:id/summary",
                  instance=1).get_text()
print(f"Protocol: {protocol_text}")  # Should show "SOCKS5"

# Check server
d.click(540, 1135)
time.sleep(1)
server_value = d(resourceId="android:id/edit").get_text()
print(f"Server: {server_value}")  # Should show "211.254.24.43"
```

---

## ⚠️ Critical Success Factors

### 1. **Text Input Method**
- **MUST** use `uiautomator2.set_text()` instead of `adb shell input text`
- `adb input text` appends to existing value (127.0.0.1 + 211.254.24.43 = 127.0.0.1211.254.24.43)
- `set_text()` clears field first, then inputs new value

### 2. **Apply Button**
- **MUST** click Apply button (856, 182) after making changes
- Without Apply, changes are discarded when leaving screen
- Toast message "添加服务器配置" confirms save

### 3. **Protocol Selection**
- Default is SOCKS4A, must manually select SOCKS5
- Protocol dialog coordinates: SOCKS5 at (448, 1153)

### 4. **Screen Orientation**
- All coordinates are for Portrait mode (1080x1920)
- Must call `d.set_orientation('n')` before automation
- Landscape mode has completely different coordinates

### 5. **Scrolling**
- Username and Password fields require scrolling down
- Use `d.swipe(540, 1400, 540, 800, 0.3)` to scroll down
- Use `d.swipe(540, 800, 540, 1400, 0.3)` to scroll back up

---

## 🐛 Common Issues & Solutions

### Issue 1: Text Input Appends Instead of Replacing
**Problem**: Server shows "127.0.0.1211.254.24.43"

**Cause**: Using `adb shell input text` which appends

**Solution**: Use `d(resourceId="android:id/edit").set_text()`

### Issue 2: Changes Not Saved
**Problem**: After automation, profile still shows default values

**Cause**: Forgot to click Apply button

**Solution**: Always click (856, 182) before leaving edit screen

### Issue 3: Wrong Protocol (SOCKS4A Instead of SOCKS5)
**Problem**: Profile shows SOCKS4A

**Cause**: Skipped protocol selection step

**Solution**: Click protocol field (540, 867), then select SOCKS5 (448, 1153)

### Issue 4: Username/Password Fields Not Found
**Problem**: Cannot find username or password fields

**Cause**: Fields are below viewport, need scrolling

**Solution**: Swipe up `d.swipe(540, 1400, 540, 800, 0.3)` to reveal

### Issue 5: Coordinates Don't Work
**Problem**: Taps go to wrong locations

**Cause**: Phone is in Landscape mode instead of Portrait

**Solution**: Force portrait mode: `d.set_orientation('n')`

---

## 📸 Screenshot Reference

All screenshots stored in `blueprint/` directory:

- `main_screen.png` - Main profile list screen
- `edit_screen.png` - Profile edit settings screen (before scroll)
- `after_scroll.png` - Edit screen after scrolling (shows username/password)
- `protocol_dialog.png` - Protocol selection dialog (SOCKS4/4A/5)
- `socks5_selected.png` - After selecting SOCKS5
- `server_dialog_mcp.xml` - Server input dialog UI dump
- `port_dialog_mcp.xml` - Port input dialog UI dump

---

## 🎓 Usage for Other LLMs

This blueprint allows any LLM to automate NekoBox configuration by:

1. **Reading this document** to understand UI structure
2. **Using uiautomator2** for reliable automation
3. **Following step-by-step coordinates** for each action
4. **Avoiding common pitfalls** documented in Issues section
5. **Verifying results** using optional verification step

### Complete Working Script

See `nekobox_complete_automation.py` for a fully working implementation that uses all discoveries from this blueprint.

---

## 📚 XML UI Dumps

All UI hierarchy dumps available in `blueprint/`:
- `main_screen.xml`
- `edit_screen.xml`
- `after_scroll.xml`
- `protocol_dialog.xml`
- `server_dialog_mcp.xml`
- `port_dialog_mcp.xml`

These can be parsed to extract exact bounds and resource IDs if coordinates change in future app versions.

---

**Document Created**: 2025-10-30
**Method**: Desktop Commander MCP deep exploration
**Device**: Samsung Galaxy SM-G9550 (988919484344525849)
**NekoBox Version**: As tested on Android 9

---

## ✅ Verification Checklist

After running automation, verify:

- [ ] Protocol shows "SOCKS5" (not SOCKS4A)
- [ ] Server shows "211.254.24.43" (not 127.0.0.1)
- [ ] Port shows "4020" (not 1080)
- [ ] Username shows "nicegolf" (not "未设置")
- [ ] Password shows "****" or "1234"
- [ ] Apply button was clicked (toast message appeared)
- [ ] Profile can connect successfully

---

**End of Blueprint**
