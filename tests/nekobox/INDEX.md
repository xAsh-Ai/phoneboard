# NekoBox Tests Index

## 📁 Folder Purpose
Test suite for NekoBox automation functionality. Validates profile creation, deployment, and verification operations.

## 📄 File List

### test_auto_confirm.py
- **Purpose**: Test SafeConfirmHandler auto-confirm functionality
- **Coverage**: Confirm dialog detection, auto-clicking, timeout handling
- **Dependencies**: src.nekobox.profile_creator
- **Status**: ACTIVE

### test_nekobox_profile.py
- **Purpose**: Test NekoBox profile creation end-to-end
- **Coverage**: Profile creation, field validation, save verification
- **Dependencies**: src.nekobox.profile_creator
- **Test Devices**: Requires at least 1 connected Android device
- **Status**: ACTIVE

### test_verified_automation.py
- **Purpose**: Test verified automation workflow with Phase 6 success criteria
- **Coverage**: Full deployment cycle, 100% success rate validation
- **Dependencies**: src.nekobox.deployment.parallel_deployer
- **Test Devices**: Recommended 15 devices for full validation
- **Status**: ACTIVE - Phase 6 reference implementation

## 📝 Testing Guidelines

**Before Adding New Tests:**
1. Follow pytest naming convention: `test_{feature}.py`
2. Use mock devices for unit tests (device_id starting with "DEVICE-")
3. Use real devices for integration tests
4. Document required device count and configuration

**Test Categories:**
- Unit tests: Mock devices, no real ADB calls
- Integration tests: 1-5 real devices
- System tests: 15+ real devices (Phase 6 scale)

**Running Tests:**
```bash
# Unit tests only (fast)
pytest tests/nekobox/ -k "mock"

# Integration tests (requires devices)
pytest tests/nekobox/ -k "integration"

# Full suite (requires 15+ devices)
pytest tests/nekobox/ --all
```

## ✅ Success Criteria
- Unit tests: 100% pass rate
- Integration tests: ≥95% pass rate
- System tests: Match Phase 6 results (100% for 15 devices)

## 📊 Test Coverage Goals
- Profile creation: 100%
- Deployment: 95%
- Verification: 90%
- Error handling: 85%
