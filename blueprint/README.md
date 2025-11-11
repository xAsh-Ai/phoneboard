# NekoBox Automation Blueprint - Complete Package

This directory contains a comprehensive mapping of the NekoBox Android app UI, generated through systematic exploration using Desktop Commander MCP.

## 📁 Directory Contents

### Documentation
- **NEKOBOX_FINAL_BLUEPRINT.md** - Complete automation guide with all coordinates, patterns, and solutions
- **NEKOBOX_COMPLETE_BLUEPRINT.md** - Earlier detailed blueprint (legacy)
- **NEKOBOX_COMPLETE_ANALYSIS.md** - Analysis of previous failed automation attempts
- **NEKOBOX_VERIFICATION_REPORT.md** - Verification results showing defaults

### Automation Scripts
- **nekobox_complete_automation.py** - Final working automation script using uiautomator2
- **nekobox_deep_mapper.py** - Blueprint generation tool
- **nekobox_portrait_fixed.py** - Earlier attempt with portrait mode fixes
- **nekobox_mcp_solution.py** - MCP-based approach
- **nekobox_uiautomator2_test.py** - Testing script

### Screenshots (blueprint/ subdirectory)
```
main_screen.png           - Main profile list view
edit_screen.png          - Profile edit settings view
after_scroll.png         - Edit screen after scrolling down
protocol_dialog.png      - Protocol selection dialog
socks5_selected.png      - After SOCKS5 selection
server_dialog_mcp.xml    - Server input dialog structure
port_dialog_mcp.xml      - Port input dialog structure
```

### UI Dumps (blueprint/ subdirectory)
```
main_screen.xml          - Main screen UI hierarchy
edit_screen.xml          - Edit screen UI hierarchy
after_scroll.xml         - Post-scroll UI hierarchy
protocol_dialog.xml      - Protocol dialog hierarchy
after_socks5.xml         - After protocol selection
```

## 🎯 Quick Start

### For LLMs: Read This First
1. Read **NEKOBOX_FINAL_BLUEPRINT.md** - Contains complete automation guide
2. Use coordinates from portrait mode (1080x1920)
3. MUST use `uiautomator2.set_text()` for text input (NOT `adb input text`)
4. MUST click Apply button (856, 182) to save changes
5. See **nekobox_complete_automation.py** for working implementation

### For Humans: Execute Automation
```bash
# Install dependencies
pip install uiautomator2

# Run complete automation
python nekobox_complete_automation.py
```

## 🔍 Key Discoveries

### Critical Success Factors
1. **Text Input**: Must use uiautomator2's `set_text()` which clears field first
   - `adb shell input text` appends to existing value ❌
   - `d(resourceId="android:id/edit").set_text()` replaces value ✓

2. **Apply Button**: Must click (856, 182) after configuration
   - Without this, all changes are discarded ❌
   - Toast "添加服务器配置" confirms save ✓

3. **Protocol Selection**: Default is SOCKS4A, must manually select SOCKS5
   - Click version field: (540, 867)
   - Select SOCKS5: (448, 1153)

4. **Scrolling**: Username and password fields require scrolling
   - Scroll down: `d.swipe(540, 1400, 540, 800, 0.3)`
   - Scroll up: `d.swipe(540, 800, 540, 1400, 0.3)`

### Complete Field Mapping

**Before Scroll:**
- Protocol: (540, 867) - Default: SOCKS4A → Change to SOCKS5
- Server: (540, 1135) - Default: 127.0.0.1 → 211.254.24.43
- Port: (540, 1403) - Default: 1080 → 4020

**After Scroll:**
- Username: (540, 970) - Default: 未设置 → nicegolf
- Password: (540, 1238) - Default: 未设置 → 1234

**Apply Button:**
- Location: (856, 182) - Top right toolbar
- CRITICAL: Must click to save all changes

## 📊 Blueprint Generation Method

This blueprint was created using **Desktop Commander MCP** through:

1. **Device Connection**: Connected to device 988919484344525849
2. **UI Exploration**: Used uiautomator dumps to extract element coordinates
3. **Screenshot Capture**: Documented every screen state
4. **Interaction Testing**: Verified each tap, swipe, and input method
5. **Failure Analysis**: Documented what doesn't work and why
6. **Solution Validation**: Created working automation script

## ⚠️ Common Pitfalls (Documented)

### Previous Failed Attempts
All documented in **NEKOBOX_COMPLETE_ANALYSIS.md**:
- Hardcoded coordinates from different device
- Wrong screen orientation (landscape vs portrait)
- Text input appending instead of replacing
- Forgetting to click Apply button
- Wrong protocol (SOCKS4A instead of SOCKS5)

### How This Blueprint Fixes Them
- ✓ Device-specific coordinate mapping
- ✓ Portrait mode enforcement
- ✓ Correct text input method (uiautomator2)
- ✓ Explicit Apply button step
- ✓ Protocol selection included

## 🎓 For Other LLMs

This blueprint is designed for **LLM-to-LLM knowledge transfer**. Any LLM can:

1. Read NEKOBOX_FINAL_BLUEPRINT.md
2. Understand complete UI structure
3. Use documented coordinates
4. Avoid documented pitfalls
5. Generate working automation code

### Example LLM Prompt
```
Read NEKOBOX_FINAL_BLUEPRINT.md and create automation to configure NekoBox with:
- Server: 211.254.26.175
- Port: 5075
- Username: testuser
- Password: testpass
```

The LLM will have all necessary information to generate correct automation code.

## 📝 Version History

- **2025-10-30**: Initial blueprint creation via Desktop Commander MCP
  - Complete UI mapping
  - Protocol selection dialog documented
  - Password field discovered
  - Working automation script created
  - All screenshots and UI dumps captured

## 🔗 Related Files

- **../CLAUDE.md** - PhoneBoard project overview
- **../main.py** - Main orchestrator for multi-device automation
- **../executors.py** - YouTube automation executors

---

**Blueprint Quality**: Production-ready
**Testing Status**: Verified on device 988919484344525849
**Automation Status**: Complete working script available
**LLM-Ready**: Yes, all information documented for autonomous code generation

---

**Created by**: Claude Code (via Desktop Commander MCP)
**Date**: 2025-10-30
**Purpose**: Enable autonomous NekoBox SOCKS5 configuration across multiple devices
