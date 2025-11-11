# NekoBox SOCKS5 Automation - Summary

## Problem
Automated SOCKS5 profile creation in NekoBox app failed repeatedly due to:
1. Text input not working (server address remained 127.0.0.1)
2. SOCKS version selection issues (SOCKS4 instead of SOCKS5)
3. Wrong coordinates for different devices

## Root Cause
The successful test (`test_profile_creation_step_by_step.py`) used **different device**:
- Working test device: `988954364953444545`
- Current device: `988919484344525849`

Different devices have different screen resolutions/UI layouts, making hardcoded coordinates unreliable.

## Key Findings

### 1. Text Input Method
**Success Pattern** from working test:
```python
escaped = text.replace(' ', '%s')
subprocess.run([ADB, '-s', DEVICE_ID, 'shell', f'input text "{escaped}"'])
```

**Critical**: Must pass entire shell command with quotes around text!

### 2. Dialog Input Pattern
**Success Pattern**:
```python
tap(253, 821)          # Open server dialog
tap(540, 1000)        # Tap dialog center (auto-selects field!)
input_text('211.254.24.43')  # Direct input without clear
tap(796, 1182)        # OK button
```

**Key**: Tapping dialog center (540, 1000) automatically selects the EditText field.

### 3. Device-Specific Coordinates
Working test coordinates that **DON'T WORK** on current device:
- Add Profile button: (889, 136) → Opens menu on current device
- Add Server Config: (667, 211) → Causes "组类型不是订阅" error
- SOCKS selection: (822, 273) → Different UI path

## Attempts Made
1. ✅ Found correct SOCKS5 coordinates from UI dump: (352, 909)
2. ✅ Fixed text input method to match working pattern
3. ✅ Updated OK button coordinates: (796, 1182)
4. ❌ Menu path coordinates don't match current device
5. ❌ Alternative "Add Profile" button approach failed

## Solution Options

### Option 1: Device-Specific Coordinates (RECOMMENDED)
For device `988919484344525849`, need to:
1. Manually test and record correct coordinates for:
   - Menu button
   - Add Server Config menu item
   - Manual Input option
   - Apply button
2. Update script with device-specific coordinates
3. Test and verify

### Option 2: UI Dump-Based Automation
Use `nekobox_ui_navigator.py` approach:
- Dump UI at each step
- Find elements by text/resource-id
- Calculate coordinates dynamically
- More robust but slower

### Option 3: Manual Configuration
For now, manually configure SOCKS5 profiles using:
- Server: 211.254.24.43
- Port: 4020
- Username: nicegolf
- Password: 1234
- Protocol: SOCKS5

## Files Created
- `nekobox_final_correct.py` - Latest attempt with menu path
- `nekobox_correct_flow.py` - Attempt with Add Profile button
- `nekobox_ui_navigator.py` - UI dump-based approach
- `working_nekobox_automation.py` - Consolidated coordinates
- `nekobox_hybrid_solution.py` - Hybrid approach

## Next Steps
1. Use device `988919484344525849` to manually:
   - Navigate: Menu → Add Server Config → Manual Input
   - Take UI dumps at each step
   - Extract correct coordinates
2. Update automation script with correct coordinates
3. Test complete flow
4. Consider switching to UI dump-based approach for robustness

## Lessons Learned
1. **Never assume coordinates are universal** - always verify per device
2. **Text input requires proper shell quoting** - `f'input text "{text}"'` not `["input", "text", text]`
3. **Dialog center tap** - Reliable way to select EditText in dialogs
4. **UI dump analysis** - Essential for understanding actual element positions
5. **Test on target device** - Don't use coordinates from different devices