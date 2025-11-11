# NekoBox SOCKS Profile Automation - SUCCESSFUL SOLUTION

## Summary
Successfully created a SOCKS5 profile in NekoBox using UI-based element finding instead of hardcoded coordinates.

## Proof of Success
- Server changed from 127.0.0.1 → **211.254.24.43** ✓
- Port changed from 1080 → **4020** ✓
- Profile created with name **"1234:4020"** ✓
- Protocol: **SOCKS5** ✓

## Key Breakthrough: UI-Based Automation

### The Problem with Hardcoded Coordinates
- Text input clearing with `clear_field()` methods never worked
- Coordinates would shift between UI states
- SOCKS dropdown activation issues

### The Solution: Dynamic Element Finding
```python
class NekoBoxUINavigator:
    def find_element(self, text=None, resource_id=None):
        # Dumps UI XML
        # Parses tree structure
        # Finds element by text or ID
        # Returns UIElement with bounds

    def click_element(self, element):
        # Extracts center from bounds
        # Clicks at center coordinates
```

## Working Text Input Method

The key was clicking the EditText element first, then using backspace:

```python
def input_text(self, text):
    # 1. Click the EditText element (not just anywhere)
    edit_field = self.find_element(resource_id='android:id/edit')
    if edit_field:
        self.click_element(edit_field)

    # 2. Clear with backspaces
    for _ in range(20):
        subprocess.run([adb, "shell", "input keyevent KEYCODE_DEL"])

    # 3. Input new text
    subprocess.run([adb, "shell", f"input text '{text}'"])
```

## Complete Working Flow

1. **Open Menu**: Find and click rightmost menu button
2. **Add Server Config**: Find "添加服务器配置" by text
3. **Manual Input**: Find "手动输入" by text
4. **Select SOCKS**: Find "SOCKS" in protocol list
5. **Enter Server**:
   - Find "服务器" item and click
   - Find EditText in dialog and click it
   - Clear and input "211.254.24.43"
   - Find "确定" button
6. **Enter Port**: Same process with "4020"
7. **Enter Username**: Same with "nicegolf"
8. **Enter Password**: Same with "1234"
9. **Save**: Find apply button by resource ID

## Why This Works

1. **Element-first approach**: Always find and click the actual UI element
2. **Dynamic discovery**: No hardcoded coordinates except fallbacks
3. **Proper text field activation**: Click EditText specifically before input
4. **Simple clearing**: Just backspaces, no complex key combinations

## Files

- **Working Solution**: `nekobox_ui_navigator.py`
- **Previous Attempts**: `complete_nekobox_flow.py` (hardcoded coords)
- **Reference**: `test_profile_creation_step_by_step.py` (showed working pattern)

## Device Info
- Device ID: 988919484344525849
- Resolution: 1080x1920
- Android Version: 9 (Samsung Galaxy SM-G9550)

## Verification
Check screenshots in `screenshots/` folder:
- `06_server_entered.png` - Shows 211.254.24.43
- `07_port_entered.png` - Shows 4020
- `10_profile_saved.png` - Shows created profile "1234:4020"