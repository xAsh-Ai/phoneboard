# QUESTION_DETERMINE Phase - Implementation Planning

## Questions & Clarifications

### Q1: What proxy information should be displayed?
**Answer**: Based on current code analysis (device_panel.py lines 299-304, 465-470):
- Server IP:Port (e.g., "211.254.24.43:4020")
- Protocol (e.g., "SOCKS5")
- Connection status indicator (✓ connected / ✗ not configured)
- Authentication status (optional: show if username exists)

### Q2: Should IP be completely removed or just hidden?
**Answer**: COMPLETELY REMOVED per requirements:
- Remove from columns tuple
- Remove column header
- Remove column width setting
- Remove from data values
- Remove from detail dialog

### Q3: What happens to existing code that references device['ip']?
**Answer**: 
- Controllers may still provide 'ip' in device data (for internal use)
- GUI will simply not display it
- No backend changes needed - this is UI-only modification

### Q4: How to handle error states for proxy?
**Answer**: Clear visual indicators:
- "N/A" text when proxy not configured
- Red/warning color when proxy unavailable
- Green/success color when proxy active
- Gray when status unknown

## Assumptions

1. **Backend Data Structure**: Proxy data from controllers includes:
   ```python
   proxy_info = {
       'ip': '211.254.24.43',
       'port': 4020,
       'protocol': 'socks5',  # May be missing
       'username': 'nicegolf',  # May be missing
       'password': '****'  # Should never be displayed
   }
   ```

2. **No Backend Changes**: Controllers continue to provide IP data, GUI just doesn't display it

3. **Layout Stability**: Removing one column won't break layout (other columns expand)

4. **Refresh Rate**: Current 1-second refresh is acceptable (no changes needed)

## Implementation Plan

### Step 1: Remove IP Column from TreeView
**File**: gui/device_panel.py
**Changes**:
- Line 113: Remove "ip" from columns tuple
- Line 129: Remove `self.tree.heading("ip", text="IP 주소")`
- Line 140: Remove `self.tree.column("ip", width=130)`
- Line 314: Remove `device.get("ip", "N/A")` from values tuple

**Validation**: TreeView renders without IP column, no errors

**Dependencies**: None (foundational change)

### Step 2: Enhance Proxy Display Format
**File**: gui/device_panel.py
**Changes**:
- Lines 299-304: Update proxy_display formatting logic
  ```python
  # Current format: "IP:Port"
  # New format: "IP:Port (PROTOCOL) STATUS"
  
  proxy_info = device.get("proxy")
  if proxy_info and proxy_info.get("ip"):
      protocol = proxy_info.get('protocol', 'unknown').upper()
      has_auth = '🔐' if proxy_info.get('username') else ''
      proxy_display = f"{proxy_info['ip']}:{proxy_info['port']} ({protocol}) {has_auth}"
  else:
      proxy_display = "N/A ✗"
  ```

**Validation**: Proxy column shows enhanced format

**Dependencies**: Step 1 complete

### Step 3: Remove IP from Detail Dialog
**File**: gui/device_panel.py
**Changes**:
- Line 478: Remove `IP 주소: {details.get('ip', 'N/A')}` line
- Lines 465-470: Enhance proxy display in dialog
  ```python
  if proxy_info and proxy_info.get('ip'):
      auth_status = f"✓ 인증 ({proxy_info.get('username', 'N/A')})" if proxy_info.get('username') else "✗ 인증 없음"
      proxy_text = f"{proxy_info['ip']}:{proxy_info['port']} ({proxy_info.get('protocol', 'unknown').upper()}) - {auth_status}"
  else:
      proxy_text = "N/A (미설정)"
  ```

**Validation**: Detail dialog shows only proxy, no IP field

**Dependencies**: Steps 1-2 complete

### Step 4: Adjust Column Widths
**File**: gui/device_panel.py
**Changes**:
- Line 141: Increase proxy column width from 150 to 250 (to accommodate new format)
- Verify other columns adjust properly

**Validation**: All columns visible, no horizontal scrolling needed

**Dependencies**: Steps 1-3 complete

### Step 5: Add Visual Status Indicators
**File**: gui/device_panel.py
**Changes**:
- Add color coding for proxy status in TreeView tags
  ```python
  # After line 331, add:
  self.tree.tag_configure("proxy_active", background="#E8F5E9")  # Green
  self.tree.tag_configure("proxy_inactive", background="#FFEBEE")  # Red
  ```
- Update _get_status_tag() to consider proxy status

**Validation**: Proxy column cells show color indicators

**Dependencies**: Steps 1-4 complete

### Step 6: Update Sorting Logic
**File**: gui/device_panel.py
**Changes**:
- Check if any sort handlers reference "ip" column
- Update column header click bindings if needed

**Validation**: Clicking column headers still sorts correctly

**Dependencies**: Step 1 complete

## Success Criteria

✅ **Functional Requirements**:
1. IP column completely removed from TreeView
2. IP field removed from detail dialog
3. Proxy column displays: IP:Port (PROTOCOL) AUTH_ICON
4. Proxy errors show "N/A ✗" with clear indicators
5. Layout remains intact, no UI breakage

✅ **Performance Requirements**:
1. Proxy updates reflect within 1 second (existing refresh mechanism)
2. No new performance degradation

✅ **Compatibility Requirements**:
1. Backend controllers unchanged (still provide IP data internally)
2. Logging/monitoring unaffected
3. Other GUI panels unaffected

## Validation Strategy

### Per-Step Testing
- After each step: Run GUI and verify no errors
- Check TreeView renders correctly
- Verify data population works
- Check detail dialog displays properly

### Final Integration Test
```bash
python run_gui.py
```
**Test Cases**:
1. GUI launches without errors
2. Device list shows all columns except IP
3. Proxy column shows enhanced format
4. Detail dialog shows only proxy (no IP)
5. Selecting devices works normally
6. Refresh updates proxy status correctly
7. No layout overflow or breakage

## Rollback Plan

If issues occur:
1. **Git Reset**: Restore device_panel.py from version control
2. **Manual Revert**: Re-add "ip" column to tuple, headers, values
3. **Quick Fix**: Comment out Step 2-5 changes, keep basic IP removal

## Risk Assessment

**Low Risk**:
- UI-only changes
- No backend modifications
- Single file primary target (device_panel.py)
- Easy to test and verify

**Potential Issues**:
- Column width adjustments may need tweaking
- Proxy data structure may be incomplete (handle with N/A defaults)

## Next Phase

Proceed to **WRITE_OR_REFACTOR** phase to implement changes.

---
**Phase Complete**: QUESTION_DETERMINE
**Total Steps**: 6
**Estimated Time**: 15-20 minutes
**Risk Level**: LOW
