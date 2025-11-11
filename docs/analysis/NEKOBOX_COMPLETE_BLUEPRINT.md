# NekoBox Complete UI Blueprint for LLM Automation

**Auto-generated with manual verification and enhancements**

---

## 📱 Device Information
- **Device ID**: `988919484344525849`
- **Model**: Samsung Galaxy SM-G9550 (dream2qltezc)
- **Android Version**: 9 (SDK 28)
- **Resolution**: 1080x1920 (Portrait)
- **Package**: `moe.nb4a`
- **Main Activity**: `io.nekohasekai.sagernet.ui.MainActivity`

---

## 🗺️ Screen Architecture

### 1. Main Screen (Profile List)

**Launch Command:**
```bash
adb -s 988919484344525849 shell am start -n moe.nb4a/io.nekohasekai.sagernet.ui.MainActivity
```

**Screenshot**: [blueprint/main_screen.png](blueprint/main_screen.png)

#### UI Elements

**Toolbar** (Top bar):
| Element | Resource ID | Content Description | Coordinates | Clickable |
|---------|-------------|---------------------|-------------|-----------|
| Menu Icon | (ImageButton) | 转到上一层级 | - | ✓ |
| Title | - | "NekoBox" | - | ✗ |
| Search | `moe.nb4a:id/action_search` | 搜索 | (688, 182) | ✓ |
| Misc | `moe.nb4a:id/action_misc` | - | (856, 182) | ✓ |
| More Options | (ImageView) | 更多选项 | - | ✓ |

**Profile Card**:
| Element | Resource ID | Text | Coordinates | Bounds |
|---------|-------------|------|-------------|--------|
| Profile Name | `moe.nb4a:id/profile_name` | "127.0.0.1:1080" | (270, 391) | - |
| Profile Type | `moe.nb4a:id/profile_type` | "SOCKS4A" | - | - |
| **Edit Icon** | `moe.nb4a:id/edit` | - | **(632, 392)** | [548,308][716,476] |
| Share Icon | `moe.nb4a:id/share` | - | (800, 392) | [716,308][884,476] |
| Delete Icon | `moe.nb4a:id/remove` | - | (968, 392) | [884,308][1052,476] |

**Floating Action Button (FAB)**:
| Element | Resource ID | Content Description | Coordinates | Bounds |
|---------|-------------|---------------------|-------------|--------|
| Connect/Disconnect | `moe.nb4a:id/fab` | "连接" | (540, 1598) | [442,1500][638,1696] |

#### Interaction Patterns

**Opening Edit Screen:**
```python
# Method 1: Click Edit Icon (RECOMMENDED)
tap(632, 392)  # Edit icon center
wait(2000)

# Method 2: Long press profile card
long_press(540, 430, duration=1500)
```

**Opening Add Profile Screen:**
- Requires exploration of menu or FAB long-press

---

### 2. Profile Edit Screen

**Access**: Click edit icon (632, 392) from main screen

**Screenshot**: [blueprint/edit_screen.png](blueprint/edit_screen.png)

#### Toolbar Elements

| Element | Resource ID | Content Description | Coordinates | Action |
|---------|-------------|---------------------|-------------|--------|
| Back Button | (ImageButton) | "转到上一层级" | (98, 182) | Go back |
| Title | (TextView) | "服务器配置" | - | - |
| **Apply Button** | `moe.nb4a:id/action_apply` | "应用" | **(856, 182)** | Save changes |
| More Options | (ImageView) | "更多选项" | (1010, 182) | Menu |

⚠️ **CRITICAL**: Must click Apply button to save changes!

#### Settings Fields

<table>
<tr>
<th>Field Name (Chinese)</th>
<th>Field Name (English)</th>
<th>Current Value</th>
<th>Tap Coordinates</th>
<th>Dialog Type</th>
<th>Notes</th>
</tr>

<tr>
<td>配置名称</td>
<td>Profile Name</td>
<td>"未设置" (Not set)</td>
<td>(540, 414)</td>
<td>Text Input</td>
<td>Optional, shown on main screen</td>
</tr>

<tr>
<td>服务器设置</td>
<td>Server Settings</td>
<td>-</td>
<td>-</td>
<td>Section Header</td>
<td>Not clickable</td>
</tr>

<tr>
<td><strong>版本</strong></td>
<td><strong>Version (Protocol)</strong></td>
<td>"SOCKS4A"</td>
<td><strong>(540, 867)</strong></td>
<td>Selection Dialog</td>
<td>⚠️ Must change to "SOCKS5"</td>
</tr>

<tr>
<td><strong>服务器</strong></td>
<td><strong>Server</strong></td>
<td>"127.0.0.1"</td>
<td><strong>(540, 1135)</strong></td>
<td>Text Input Dialog</td>
<td>IP address or domain</td>
</tr>

<tr>
<td><strong>服务器端口</strong></td>
<td><strong>Server Port</strong></td>
<td>"1080"</td>
<td><strong>(540, 1403)</strong></td>
<td>Text Input Dialog</td>
<td>Port number</td>
</tr>

<tr>
<td><strong>用户名 (可选)</strong></td>
<td><strong>Username (Optional)</strong></td>
<td>"未设置" (Not set)</td>
<td><strong>(540, 1644)</strong></td>
<td>Text Input Dialog</td>
<td>May need scroll</td>
</tr>

<tr>
<td><strong>密码 (可选)</strong></td>
<td><strong>Password (Optional)</strong></td>
<td>"未设置" (Not set)</td>
<td>Below username</td>
<td>Text Input Dialog (Password)</td>
<td>Needs scroll down</td>
</tr>

</table>

#### Scrolling

Username and Password fields are below the fold. Scroll down to access:

```python
# Scroll down to reveal password field
adb_shell("input swipe 540 1400 540 800 300")
wait(500)
```

---

## 🔧 Dialog Patterns

### Text Input Dialog

All text input fields (Server, Port, Username, Password) use the same dialog pattern:

**Structure:**
- **Title**: Field name (e.g., "服务器", "服务器端口")
- **EditText**: Current value (resource-id: `android:id/edit`)
- **Buttons**:
  - Cancel (取消): `android:id/button2` - coords vary
  - OK (确定): `android:id/button1` - coords vary

**Example (Server Dialog):**
```xml
<node text="服务器" resource-id="moe.nb4a:id/alertTitle" />
<node text="127.0.0.1" resource-id="android:id/edit" class="android.widget.EditText" bounds="[154,688][926,856]" />
<node text="取消" resource-id="android:id/button2" bounds="[492,863][716,1031]" />
<node text="确定" resource-id="android:id/button1" bounds="[744,863][968,1031]" />
```

**Interaction Workflow:**

```python
# 1. Click field to open dialog
tap(field_tap_coords_x, field_tap_coords_y)
wait(1000)

# 2. Dialog opened - EditText has focus
# 3. Clear existing text and input new value
# ⚠️ CRITICAL: Must clear first, or text will append!

# Method A: Using uiautomator2 (RECOMMENDED)
import uiautomator2 as u2
d = u2.connect(DEVICE_ID)
d(resourceId="android:id/edit").set_text("new_value")

# Method B: Select all + type
adb_shell("input keyevent KEYCODE_MOVE_HOME")
adb_shell("input keyevent --longpress KEYCODE_SHIFT_LEFT")
adb_shell("input keyevent KEYCODE_MOVE_END")
adb_shell("input text 'new_value'")

# 4. Click OK button
tap(ok_button_x, ok_button_y)  # Usually around (856, 947)
wait(500)
```

### Protocol Selection Dialog

Clicking "版本" (Version) opens a list dialog:

**Options** (Expected):
- SOCKS5
- SOCKS4A
- SOCKS4
- HTTP
- (possibly more)

**Selection Method:**
```python
# 1. Click version field
tap(540, 867)
wait(1000)

# 2. Dialog with list appears
# 3. Click on "SOCKS5" option
# Need to analyze dialog structure to find exact coordinates
```

---

## 🎯 Complete Configuration Example

### Goal: Configure SOCKS5 Proxy
- Server: 211.254.24.43
- Port: 4020
- Username: nicegolf
- Password: 1234

### Step-by-Step Automation

```python
import subprocess
import time
import uiautomator2 as u2

DEVICE_ID = "988919484344525849"
ADB_PATH = r"C:\Program Files\Laixi\tools\platform-tools\adb.exe"

def adb_shell(cmd):
    subprocess.run([ADB_PATH, "-s", DEVICE_ID, "shell", cmd])

def tap(x, y):
    adb_shell(f"input tap {x} {y}")
    time.sleep(0.5)

def wait(ms):
    time.sleep(ms / 1000)

# Connect uiautomator2
d = u2.connect(DEVICE_ID)

# Step 1: Launch NekoBox
adb_shell("am start -n moe.nb4a/io.nekohasekai.sagernet.ui.MainActivity")
wait(2000)

# Step 2: Click Edit icon
tap(632, 392)
wait(2000)

# Step 3: Change protocol to SOCKS5
tap(540, 867)  # Click Version field
wait(1000)
# TODO: Click "SOCKS5" in list
# Need to find exact coordinates from dialog UI dump

tap(540, 500)  # Placeholder - adjust based on dialog
wait(500)

# Step 4: Configure Server
tap(540, 1135)  # Server field
wait(1000)
d(resourceId="android:id/edit").set_text("211.254.24.43")
tap(856, 947)  # OK button
wait(500)

# Step 5: Configure Port
tap(540, 1403)  # Port field
wait(1000)
d(resourceId="android:id/edit").set_text("4020")
tap(856, 947)  # OK button
wait(500)

# Step 6: Scroll down
adb_shell("input swipe 540 1400 540 800 300")
wait(500)

# Step 7: Configure Username
tap(540, 970)  # Username field (after scroll)
wait(1000)
d(resourceId="android:id/edit").set_text("nicegolf")
tap(856, 947)  # OK button
wait(500)

# Step 8: Configure Password
tap(540, 1238)  # Password field (after scroll)
wait(1000)
d(resourceId="android:id/edit").set_text("1234")
tap(856, 947)  # OK button
wait(500)

# Step 9: Save changes
tap(856, 182)  # Apply button (toolbar)
wait(2000)

# Step 10: Verify
adb_shell("uiautomator dump /sdcard/verify.xml")
# Check if profile name shows "211.254.24.43:4020"
```

---

## ⚠️ Critical Issues & Solutions

### Issue 1: Text Input Appends Instead of Replacing

**Problem:**
```python
# EditText has "127.0.0.1"
adb_shell("input text '211.254.24.43'")
# Result: "127.0.0.1211.254.24.43" ❌
```

**Solution:**
```python
# Use uiautomator2.set_text() - automatically clears first
d(resourceId="android:id/edit").set_text("211.254.24.43") ✓
```

### Issue 2: Changes Not Saved

**Problem:** Edited fields but values reverted on return to main screen

**Root Cause:** Forgot to click Apply button

**Solution:**
```python
# ALWAYS click Apply before leaving edit screen
tap(856, 182)  # Apply button (moe.nb4a:id/action_apply)
wait(2000)
```

### Issue 3: Dialog OK Button Not Found

**Problem:** Clicked OK but dialog still open

**Possible Causes:**
1. Wrong coordinates (OK button moved)
2. Keyboard covering button
3. Dialog animation not complete

**Solution:**
```python
# Method 1: Use resource ID to find button
d(resourceId="android:id/button1").click()

# Method 2: Dismiss keyboard first
adb_shell("input keyevent KEYCODE_BACK")
wait(500)
# Then click OK

# Method 3: Wait longer for animation
wait(1500)
tap(ok_coords_x, ok_coords_y)
```

### Issue 4: Protocol Selection Dialog Unknown

**Problem:** Don't know how to select "SOCKS5" from version dialog

**Solution Needed:**
```python
# 1. Click version field
tap(540, 867)
wait(1000)

# 2. Take UI dump
adb_shell("uiautomator dump /sdcard/version_dialog.xml")

# 3. Analyze dialog structure
# Look for ListView or RecyclerView with options

# 4. Find "SOCKS5" text element and click it
# OR
# Use uiautomator2:
d(text="SOCKS5").click()
```

---

## 📊 Verification Checklist

After configuration, verify:

### 1. UI Verification
```python
# Return to main screen
adb_shell("input keyevent KEYCODE_BACK")
wait(1000)

# Dump UI
adb_shell("uiautomator dump /sdcard/main_after_config.xml")

# Check profile name displays correct server:port
# Expected: "211.254.24.43:4020"
```

### 2. Edit Screen Re-check
```python
# Re-open edit screen
tap(632, 392)
wait(2000)

# Click each field and check values
# Server: 211.254.24.43
# Port: 4020
# Username: nicegolf
# Password: (check if asterisks shown)
```

### 3. Functional Test
```python
# Activate proxy by clicking FAB
tap(540, 1598)  # FAB (Connect button)
wait(3000)

# Test connection
import subprocess
result = subprocess.run([
    "curl",
    "--proxy", "socks5://nicegolf:1234@211.254.24.43:4020",
    "http://ipinfo.io/ip"
], capture_output=True, text=True)

print(f"External IP: {result.stdout}")
# Should show proxy server's IP, not local IP
```

---

## 🔍 UI Element Discovery Methods

### Method 1: UI Automator Dump
```python
adb_shell("uiautomator dump /sdcard/screen.xml")
subprocess.run([ADB_PATH, "-s", DEVICE_ID, "pull", "/sdcard/screen.xml", "."])

# Parse XML
import xml.etree.ElementTree as ET
tree = ET.parse("screen.xml")

# Find clickable elements
for node in tree.iter('node'):
    if node.get('clickable') == 'true':
        print(f"Clickable: {node.get('text')} - {node.get('resource-id')}")
        print(f"  Bounds: {node.get('bounds')}")
```

### Method 2: Screenshot + Manual Measurement
```python
adb_shell("screencap /sdcard/screen.png")
subprocess.run([ADB_PATH, "-s", DEVICE_ID, "pull", "/sdcard/screen.png", "."])

# Open screen.png in image viewer
# Use measurement tool to find coordinates
```

### Method 3: uiautomator2 Interactive
```python
import uiautomator2 as u2
d = u2.connect(DEVICE_ID)

# Get screen XML
xml = d.dump_hierarchy()

# Find elements
d(text="服务器").click()  # Click by text
d(resourceId="android:id/edit").set_text("value")  # Set by resource-id
d(description="应用").click()  # Click by content-desc
```

---

## 📁 Generated Files Reference

All files in `blueprint/` directory:

### UI Dumps (XML)
- `main_screen.xml` - Main profile list
- `edit_screen.xml` - Profile edit/settings screen
- `dialog_服务器.xml` - Server input dialog
- `dialog_服务器端口.xml` - Port input dialog
- `dialog_用户名.xml` - Username input dialog

### Screenshots (PNG)
- `main_screen.png` - Main screen visual
- `edit_screen.png` - Edit screen visual
- `dialog_*.png` - Dialog screenshots

### Data Files
- `blueprint.json` - Machine-readable blueprint
- `NEKOBOX_BLUEPRINT.md` - This document

---

## 🎓 For Future LLMs

When automating NekoBox:

1. **Always use uiautomator2 for text input** - `d(resourceId="android:id/edit").set_text()`
2. **Always click Apply button after editing** - `tap(856, 182)`
3. **Wait appropriate time between actions** - Dialogs need ~1 second to animate
4. **Verify after each step** - Dump UI and confirm values
5. **Handle scrolling explicitly** - Username/Password need scroll down
6. **Protocol selection needs investigation** - Version dialog structure unknown
7. **Test connection functionally** - Not just UI verification

### Coordinates May Vary If:
- Screen orientation changes
- App version updates
- Android system fonts changed
- Different device resolution

### Robust Approach:
```python
# Instead of hardcoded coordinates:
tap(856, 182)

# Use resource IDs:
d(resourceId="moe.nb4a:id/action_apply").click()

# Or text matching:
d(text="应用").click()
d(description="应用").click()
```

---

## 🚀 Next Steps for Complete Automation

1. **Investigate Protocol Selection Dialog**
   - Click "版本" field
   - Dump dialog UI
   - Find how to select "SOCKS5"

2. **Test Password Field**
   - Scroll down and click password field
   - Confirm dialog appears same as other fields
   - Test if password is masked in UI dump

3. **Test Profile Activation**
   - Click FAB to connect
   - Check if VPN/proxy activates
   - Test actual network traffic routing

4. **Error Handling**
   - What happens if invalid IP?
   - What happens if port unreachable?
   - What error dialogs appear?

5. **Multiple Profiles**
   - How to add new profile (not edit existing)?
   - How to switch between profiles?
   - How to delete profiles?

---

*Blueprint generated and verified on 2025-10-30*
*Device: 988919484344525849 (Samsung Galaxy SM-G9550)*
*NekoBox Package: moe.nb4a*
