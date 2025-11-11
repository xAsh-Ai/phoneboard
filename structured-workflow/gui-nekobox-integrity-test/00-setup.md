# SETUP Phase - GUI NekoBox Integrity Test

## Environment Information

**Working Directory**: `C:\Users\nhyun\OneDrive\바탕 화면\phoneboard`

**Project**: PhoneBoard - Multi-Device Android Automation System
- 16대 Samsung Galaxy S8 디바이스
- NekoBox VPN 자동화 (100% 성공률 달성)
- Tkinter 기반 GUI 제어 패널

## File Organization Pattern

**Output Directory**: `structured-workflow/gui-nekobox-integrity-test/`

**Numbering Convention**:
- `00-setup.md` - Environment setup (this file)
- `01-audit-inventory.md` - Code analysis and change catalog
- `02-question-determine.md` - Clarifications and implementation plan
- `03-write-tests.md` - Test implementation
- `04-test-results.md` - Test execution results
- `05-iterate.md` - Issue fixes
- `06-present.md` - Final summary

## Target Files for Testing

### GUI Layer
1. **gui/controllers.py** (963 lines)
   - `GUIController` class
   - NekoBox deployment methods:
     - `deploy_nekobox_profile_robust()`
     - `deploy_nekobox_batch()`
     - `deploy_nekobox_parallel()`
   - Device display standardization:
     - `standardize_device_display()`

2. **gui/device_panel.py** (708 lines)
   - `DevicePanel` class
   - UI components for device management
   - New buttons:
     - "디스플레이 표준화"
     - "NekoBox 배포 (Robust)"

### Backend Layer
3. **src/nekobox/profile_creator.py**
   - `RobustNekoBoxAutomation` class
   - `create_socks5_profile()` method
   - 100% success rate implementation

4. **src/setup/device_standardization.py**
   - `DeviceStandardizer` class
   - Display settings: density=560, font_scale=1.1

5. **src/nekobox/deployment/parallel_deployer.py**
   - `AutoParallelDeployer` class
   - Concurrent deployment (max 5)

6. **src/nekobox/deployment/batch_deployer.py**
   - `BatchNekoBoxDeployment` class
   - Sequential deployment with logging

## Available Tools

### File Operations
- Read, Write, Edit, Glob, Grep
- MultiEdit for batch changes

### Testing Tools
- pytest framework
- unittest (Python standard)
- Mock/MagicMock for GUI components

### Analysis Tools
- Bash for command execution
- Python interpreter for quick tests
- ADB for device interaction

## Test Objectives

### Data Integrity (100% Match)
1. **NekoBox Fields**:
   - `device_id` - Device serial number
   - `profile_id` - Generated profile identifier
   - `status` - Connection status (CONNECTED/DISCONNECTED/ERROR)
   - `last_sync_at` - Last synchronization timestamp

2. **PhoneBoard Device Metadata**:
   - `device_name` - Human-readable name
   - `model` - Device model (SM-G9550)
   - `os_version` - Android version
   - `display_settings` - density, font_scale

3. **Timestamp Handling**:
   - UTC → KST conversion (±0초 편차)
   - Consistent format across layers
   - Timezone awareness

4. **Cache Consistency**:
   - ETag/Version matching between API and GUI
   - Refresh behavior validation
   - Stale data detection

## Known Issues to Address

1. **Missing ip.txt file** - Created with default proxy config
2. **Encoding errors in GUI output** - Windows console encoding
3. **Laixi API unavailable** - Using fallback device numbering

## Next Steps

Proceed to AUDIT_INVENTORY phase to analyze:
1. GUI → Backend data flow
2. State management patterns
3. Timestamp conversion logic
4. Cache invalidation mechanisms
5. Error handling for data mismatches

---

**Setup Complete**: ✅
**Timestamp**: 2025-10-31 12:48:00 KST
