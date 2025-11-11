# Phase 4: QUESTION_DETERMINE - Implementation Strategy

**Date**: 2025-10-30
**Session**: session_1761830096724_cjxq1obkg

---

## 🎯 Implementation Goals

Based on Phase 2 (AUDIT) and Phase 3 (COMPARE), we need to:

1. **Fix false positive reporting** (60% false positive rate)
2. **Add screenshot-based verification** (definitive success/failure detection)
3. **Implement fallback selector chains** (handle UI detection failures)
4. **Add early exit on critical failures** (don't continue after Dialog EditText detection fails)
5. **Test on all 15 devices** to achieve 100% success rate

---

## 🔧 Strategy 1: Screenshot-Based Verification System

### Decision: How to Verify Profile Exists?

**Option A: UI XML Parsing** ⭐ **SELECTED**
```python
def verify_profile_exists_via_xml(self, server, port):
    """Check UI tree for profile text"""
    ui = self.get_ui_tree()
    if not ui:
        return False

    profile_text = f"{server}:{port}"

    # Check multiple node types
    checks = [
        ui.findall(f".//node[@text='{profile_text}']"),
        ui.findall(f".//node[contains(@text, '{server}')]"),
        ui.findall(f".//node[@text='SOCKS5']")
    ]

    # If any check finds the profile, success
    for check in checks:
        if check:
            return True

    return False
```

**Pros**:
- ✅ Fast (no OCR needed)
- ✅ Reliable (exact text matching)
- ✅ Already implemented (get_ui_tree() exists)
- ✅ Works offline

**Cons**:
- ⚠️ Depends on UI tree availability
- ⚠️ May miss profile if UI structure changes

---

**Option B: OCR on Screenshot**
```python
def verify_profile_exists_via_ocr(self, screenshot_path, server, port):
    """Use OCR to read screenshot text"""
    from PIL import Image
    import pytesseract

    img = Image.open(screenshot_path)
    text = pytesseract.image_to_string(img, lang='eng')

    profile_text = f"{server}:{port}"
    return profile_text in text
```

**Pros**:
- ✅ Works even if UI tree unavailable
- ✅ Visual confirmation

**Cons**:
- ❌ Requires pytesseract dependency
- ❌ Slower than XML parsing
- ❌ May have OCR errors
- ❌ Overkill for this use case

---

**Option C: Hybrid (XML Primary, Screenshot Fallback)**
```python
def verify_profile_exists(self, server, port):
    """Try XML first, fallback to screenshot OCR"""
    # Try XML parsing first
    if self.verify_profile_exists_via_xml(server, port):
        return True

    # Fallback: OCR screenshot
    screenshot_path = f"03_output/temp_verify_{self.device_id}.png"
    if self.take_screenshot(screenshot_path):
        return self.verify_profile_exists_via_ocr(screenshot_path, server, port)

    return False
```

**Pros**:
- ✅ Best of both worlds
- ✅ Fallback for edge cases

**Cons**:
- ⚠️ More complex
- ⚠️ Still requires OCR dependency

---

### **FINAL DECISION**: **Option A (UI XML Parsing)**

**Rationale**:
- Current success devices all have detectable UI elements
- get_ui_tree() already implemented and working
- No additional dependencies needed
- Fast and reliable for our use case

**Implementation Location**: `create_profile_with_autoconfirm.py:317` (after line 316)

---

## 🔗 Strategy 2: Fallback Selector Chain

### Decision: How to Handle UI Element Detection Failures?

**Current Problem**:
```python
# Only tries ONE selector
def find_and_tap_by_text(self, text):
    elements = ui.findall(f".//node[@text='{text}']")  # Single attempt
    if elements:
        # tap...
        return True
    return False  # Gives up immediately!
```

---

**Solution: Multi-Selector Fallback Chain**

```python
def find_and_tap_with_fallback(self, selector_chain):
    """
    Try multiple selectors in priority order

    Args:
        selector_chain: List of (type, value) tuples
        Example: [
            ('text', 'Add Profile'),
            ('desc', '프로필 추가'),
            ('id', 'moe.nb4a:id/add_profile'),
            ('bounds', '[x1,y1][x2,y2]')  # Last resort coordinates
        ]

    Returns:
        True if any selector succeeded, False if all failed
    """
    for selector_type, value in selector_chain:
        if selector_type == 'text':
            if self.find_and_tap_by_text(value):
                return True

        elif selector_type == 'desc':
            if self.find_and_tap_by_desc(value):
                return True

        elif selector_type == 'id':
            if self.find_and_tap_by_id(value):  # New method needed
                return True

        elif selector_type == 'bounds':
            # Last resort: blind coordinate tap
            x, y = value
            self.tap(x, y)
            time.sleep(0.5)
            # Verify tap worked (check if dialog appeared, etc.)
            return True  # Or add verification

    return False  # All selectors failed
```

---

### **Selector Chains for Each Step**

**1. Open Menu:**
```python
MENU_SELECTORS = [
    ('desc', '옵션 더보기'),         # Korean
    ('desc', 'More options'),       # English
    ('text', '메뉴'),                # Korean text
    ('text', 'Menu'),               # English text
    ('id', 'moe.nb4a:id/action_menu'),
    ('bounds', (760, 96))           # Last resort coordinate
]
```

**2. Add Profile:**
```python
ADD_PROFILE_SELECTORS = [
    ('text', 'Add Profile'),
    ('text', '프로필 추가'),
    ('id', 'moe.nb4a:id/add_profile'),
    ('bounds', (540, 400))  # Approximate center of menu
]
```

**3. Manual Settings:**
```python
MANUAL_SETTINGS_SELECTORS = [
    ('text', 'Manual Settings'),
    ('text', '수동 설정'),
    ('id', 'moe.nb4a:id/manual_config'),
    ('bounds', (540, 600))
]
```

**4. SOCKS Protocol:**
```python
SOCKS_SELECTORS = [
    ('text', 'SOCKS'),
    ('text', 'Socks5'),
    ('text', 'SOCKS5'),
    ('id', 'moe.nb4a:id/protocol_socks'),
    ('bounds', (540, 800))
]
```

---

### **Implementation Location**: New method in `RobustNekoBoxAutomation` class

---

## ⏹️ Strategy 3: Early Exit on Critical Failures

### Decision: When to Abort Profile Creation?

**Critical Failure Points** (must abort if these fail):

1. **Launch NekoBox** - If app doesn't start, can't continue
2. **Open Menu** - If menu doesn't open, can't add profile
3. **Dialog EditText Detection** - If dialog doesn't open, can't input server/port

**Non-Critical Failures** (can retry):
- Confirm button not found (might appear after wait)
- Scroll required (can adjust scroll amount)

---

**Implementation Strategy**:

```python
def create_socks5_profile(self, server, port, username, password):
    """Create SOCKS5 profile with early exit on critical failures"""

    print("=" * 60)
    print("Creating NekoBox SOCKS5 Profile (Robust Mode with Verification)")
    print("=" * 60)

    # Step 1: Launch NekoBox (CRITICAL)
    if not self.safe_step("Launch NekoBox", lambda: (
        self.run_adb('shell am start -n moe.nb4a/io.nekohasekai.sagernet.ui.MainActivity'),
        time.sleep(3),
        True
    )[-1]):
        print("[ABORT] Failed to launch NekoBox")
        return False  # EARLY EXIT!

    # Step 2: Open menu (CRITICAL)
    if not self.safe_step_with_fallback("Open menu", MENU_SELECTORS):
        print("[ABORT] Failed to open menu")
        return False  # EARLY EXIT!

    # Step 3: Add Profile (CRITICAL)
    if not self.safe_step_with_fallback("Click Add Profile", ADD_PROFILE_SELECTORS):
        print("[ABORT] Failed to add profile")
        return False  # EARLY EXIT!

    # ... continue for other steps ...

    # Step 6: Input server (CRITICAL - Dialog must appear!)
    if not self.input_field_with_clear_critical(540, 1135, server):
        print("[ABORT] Failed to input server - dialog not detected")
        return False  # EARLY EXIT!

    # ... rest of workflow ...

    # FINAL VERIFICATION (CRITICAL!)
    print("\n[VERIFICATION] Checking if profile was actually created...")
    if not self.verify_profile_exists(server, port):
        print("[FAILED] Profile not detected after creation!")
        return False  # Not successful!

    print("[SUCCESS] Profile verified!")
    return True  # Only return True if verification passed!
```

---

### **Modified input_field_with_clear() → input_field_with_clear_critical()**

```python
def input_field_with_clear_critical(self, tap_x, tap_y, new_text, wait_dialog_s=3.0):
    """
    Critical version: Returns False and aborts if dialog not detected

    Difference from original:
    - Original: Warns but continues even if dialog not found
    - Critical: Returns False immediately if dialog not found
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

---

## 🔄 Strategy 4: Retry Logic

### Decision: Should We Retry Failed Steps?

**Option A: No Retries** ⭐ **SELECTED for Phase 5**
- Simpler implementation
- Clear failure reporting
- Can add retries in Phase 7 (ITERATE) if needed

**Option B: Automatic Retries**
```python
def safe_step_with_retry(self, step_name, action_func, max_retries=3):
    for attempt in range(max_retries):
        if self.safe_step(step_name, action_func):
            return True
        print(f"  [RETRY] Attempt {attempt + 1}/{max_retries}")
        time.sleep(1)
    return False
```

**Decision**: Start with **Option A** (no retries) for Phase 5. Add retries in Phase 7 if needed based on test results.

---

## 📋 Implementation Plan Summary

### Files to Modify

1. **`create_profile_with_autoconfirm.py`** (MAIN)
   - Add `verify_profile_exists_via_xml()` method
   - Add `find_and_tap_with_fallback()` method
   - Add `find_and_tap_by_id()` method (new)
   - Rename `input_field_with_clear()` → `input_field_with_clear_critical()`
   - Modify `create_socks5_profile()` to use early exit
   - Add final verification before `return True`

2. **`batch_nekobox_deployment.py`**
   - Modify `deploy_to_single_device()` to handle False returns correctly
   - Ensure `print_summary()` accurately reflects true success/failure

3. **`src/utils/safe_confirm_handler.py`** (NO CHANGES NEEDED)
   - Already working correctly
   - Keep as-is

---

### New Constants to Add

```python
# Selector chains for fallback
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
    ('bounds', (540, 800))
]
```

---

### Testing Strategy

**Phase 6 Testing Plan**:

1. **Single Success Device Test** (Device #5)
   - Verify new code doesn't break working device
   - Expected: Still succeeds, verification passes

2. **Single Failed Device Test** (Device #8)
   - Test if fallback selectors help
   - Expected: Either succeeds (if selectors work) OR fails early with clear error

3. **Batch Test (3 devices)** - Devices #1, #2, #3
   - Mix of previous success/failure
   - Expected: 2-3 successes

4. **Full Deployment (15 devices)**
   - Target: 100% success rate
   - Expected: 12-15 successes (80-100%)

---

## ✅ Phase 4 Complete - Implementation Strategy Confirmed

### Summary of Decisions

1. ✅ **Verification Method**: UI XML parsing (Option A)
2. ✅ **Fallback Selectors**: Multi-selector chain with priority order
3. ✅ **Early Exit**: Abort on critical failures (Launch, Menu, Dialog detection)
4. ✅ **Retry Logic**: No retries in Phase 5, add in Phase 7 if needed
5. ✅ **Testing Plan**: Incremental (single → batch → full)

### Success Criteria for Phase 5

- [ ] All new methods implemented and tested
- [ ] Code compiles without errors
- [ ] Verification logic functional
- [ ] Early exit on critical failures works
- [ ] Fallback selectors correctly prioritized

### Success Criteria for Phase 6

- [ ] Device #5 (previous success) still succeeds
- [ ] Device #8 (previous failure) shows improvement
- [ ] At least 12/15 devices succeed (80%+)
- [ ] False positive rate reduced to <10%

**Ready to proceed to Phase 5: WRITE_OR_REFACTOR**

---

*Generated by Structured Workflow MCP - Phase 4: QUESTION_DETERMINE*
