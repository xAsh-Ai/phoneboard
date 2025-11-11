# NekoBox SOCKS Profile Creation - Flow Fix

## Issue Identified

User reported: "너가 클릭한 좌표가 socks 드롭다운을 활성화 한거 같아" (Your coordinate click seems to activate the SOCKS dropdown)

## Root Cause

The previous code was missing a critical step: clicking the "Server" item in the SOCKS config screen before accessing the server input dialog.

## XML Analysis

### debug_03_manual_input.xml
- Shows protocol selection list after "Manual Input"
- SOCKS item: `bounds="[394,280][1080,448]"` → center (737, 364)
- This is the **protocol selection**, not the config screen

### socks_config.xml
- Shows the server input **dialog** that appears after clicking "Server" item
- Server input field: `bounds="[154,816][926,984]"` → center (540, 900)
- Confirm button: `bounds="[744,991][968,1159]"` → center (856, 1075)

## Corrected Flow

```
1. Menu button (1030, 117)
2. "添加服务器配置" (667, 211)
3. "手动输入" (737, 883)
4. Protocol list appears
5. Click SOCKS (737, 364) → Enters SOCKS config screen
6. Click Server item (253, 821) → Opens server input dialog
7. Enter server in dialog
8. Click Port item (253, 955) → Opens port input dialog
9. Enter port in dialog
10. (Optional) Username/Password
11. Save (911, 136)
```

## Key Fix

**BEFORE (Wrong)**:
```python
tap(737, 364)  # SOCKS selection
# Missing: tap server item
tap(540, 900)  # Tried to click input field directly
```

**AFTER (Correct)**:
```python
tap(737, 364)  # SOCKS selection → enters config screen
time.sleep(2)  # Wait for config screen
tap(253, 821)  # Click "Server" item → opens dialog
time.sleep(1)  # Wait for dialog
tap(540, 900)  # Click input field in dialog
```

## Coordinate Reference

From `socks_config.xml` and previous successful tests:

- **Server item**: (253, 821)
- **Port item**: (253, 955)
- **Username item**: (253, 1089) [estimated]
- **Password item**: (253, 1223) [estimated]
- **Dialog input field**: (540, 900) for server, (540, 1000) for others
- **Dialog confirm**: (856, 1075) for server, (796, 1182) for others
- **Apply button**: (911, 136)

## Testing

Run the corrected flow:
```bash
python complete_nekobox_flow.py
```

Check screenshots in `screenshots/` directory for each step verification.
