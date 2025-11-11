# Network Tests Index

This directory contains network connectivity and VPN-related test files.

## Test Files

### WiFi Connection Tests
- **test_wifi_connection_fixed.py** - WiFi connection automation tests (working implementation)
- **diagnose_wifi_issue.py** - WiFi connectivity diagnostic tool

### VPN Tests
- **test_complete_vpn_flow.py** - Complete VPN setup and connection workflow tests
- **test_vpn_connector.py** - VPN connector component tests
- Tests NekoBox VPN profile creation and deployment

### Network Health
- **test_health_checker.py** - Network health monitoring and validation tests
- Connection status verification
- Network quality checks

## Running Tests

```bash
# Run all network tests
pytest tests/network/

# Run specific test file
pytest tests/network/test_vpn_connector.py

# Run with real devices (requires ADB connection)
pytest tests/network/test_complete_vpn_flow.py -v

# Diagnose WiFi issues
python tests/network/diagnose_wifi_issue.py
```

## Test Categories

### WiFi Management
- Automated WiFi connection
- Network state monitoring
- SSID scanning and selection
- Password authentication

### VPN Integration
- NekoBox VPN profile creation
- Profile deployment to devices
- VPN connection verification
- Connection stability tests

### Network Monitoring
- Connection health checks
- Bandwidth verification
- Latency monitoring
- Network failover tests

## Notes
- Real device tests require ADB connection
- WiFi credentials should NOT be hardcoded (use environment variables)
- Current implementation has hardcoded WiFi credentials in `src/network/wifi_auto_connector.py` (needs migration)
- VPN tests use NekoBox app (must be installed on devices)
- Network tests may require specific router configuration
