# Setup Tests Index

This directory contains device setup and initialization test files.

## Test Files

### Device Initialization
- **test_device_initialization.py** - Device initialization workflow tests
- Screen wake, unlock, and basic setup
- ADB connection verification

### Batch Setup
- **test_batch_device_setup.py** - Multi-device batch setup tests
- Parallel device configuration
- Setup progress monitoring

### Single Device Tests
- **test_single_device_setup.py** - Single device setup validation tests
- **test_device_3039.py** - Specific device (988b19394652323039) setup tests
- **test_device_reset.py** - Device reset and factory state tests

## Running Tests

```bash
# Run all setup tests
pytest tests/setup/

# Run specific test file
pytest tests/setup/test_device_initialization.py

# Run with real devices (requires ADB connection)
pytest tests/setup/test_single_device_setup.py -v

# Test specific device
pytest tests/setup/test_device_3039.py
```

## Test Categories

### Device Initialization
- ADB connection establishment
- Screen wake and unlock
- Initial settings configuration
- App installation (YouTube, NekoBox, etc.)

### Batch Operations
- Multi-device parallel setup
- Progress tracking and reporting
- Error recovery for failed devices
- Setup verification

### Device-Specific Tests
- Individual device configuration tests
- Device-specific quirks and workarounds
- Reset and recovery procedures

## Notes
- All tests require physical Android devices connected via ADB
- Device IDs are actual ADB serial numbers (not mock devices)
- Test device 988b19394652323039 (device_3039) used for validation
- Setup operations may modify device state
- Factory reset tests should be run with caution
- Batch setup supports 60-100 devices (see `src/setup/device_standardization.py`)
