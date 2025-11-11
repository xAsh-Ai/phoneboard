# Tests Directory Index

Complete test suite for PhoneBoard multi-device Android automation system.

## Directory Structure

```
tests/
├── core/           # Core pipeline and orchestration tests
├── gui/            # GUI component tests (PyQt6)
├── laixi/          # Laixi platform integration tests
├── nekobox/        # NekoBox VPN automation tests
├── network/        # Network and VPN connectivity tests
├── setup/          # Device setup and initialization tests
├── youtube/        # YouTube automation tests
└── __init__.py
```

## Quick Navigation

### By Feature Area

**Core Pipeline** ([tests/core/INDEX.md](core/INDEX.md))
- Orchestrator and pipeline tests
- Account pool integration
- Phase 2, 3, 4 implementation tests
- Task loading and execution

**GUI Components** ([tests/gui/INDEX.md](gui/INDEX.md))
- Accessibility features
- Animation system
- Color system and themes
- Event bus architecture
- UI component integration

**YouTube Automation** ([tests/youtube/INDEX.md](youtube/INDEX.md))
- APK management and installation
- Comment and reply automation
- Google login orchestration
- Browser-based automation
- UI element detection

**Network & VPN** ([tests/network/INDEX.md](network/INDEX.md))
- WiFi connection automation
- VPN profile deployment
- Network health monitoring
- NekoBox integration

**Device Setup** ([tests/setup/INDEX.md](setup/INDEX.md))
- Device initialization
- Batch device configuration
- Device reset and recovery

**NekoBox VPN** ([tests/nekobox/INDEX.md](nekobox/INDEX.md))
- Profile creation (100% success implementation)
- Deployment automation
- Proxy configuration
- Verification and maintenance

**Laixi Platform** ([tests/laixi/INDEX.md](laixi/INDEX.md))
- Platform integration
- WebSocket communication
- Script deployment

## Running Tests

### Run All Tests
```bash
pytest tests/
```

### Run Specific Category
```bash
pytest tests/core/          # Core pipeline tests
pytest tests/gui/           # GUI tests
pytest tests/youtube/       # YouTube automation tests
pytest tests/network/       # Network/VPN tests
pytest tests/setup/         # Device setup tests
pytest tests/nekobox/       # NekoBox VPN tests
pytest tests/laixi/         # Laixi platform tests
```

### Run with Options
```bash
# Verbose output
pytest tests/ -v

# Show print statements
pytest tests/ -s

# Run specific test file
pytest tests/core/test_phase2_complete.py

# Run with coverage
pytest tests/ --cov=src --cov-report=html

# Run only failed tests from last run
pytest tests/ --lf

# Run in parallel (requires pytest-xdist)
pytest tests/ -n auto
```

## Test Organization Principles

### Mock vs Real Device Tests
- **Mock tests**: Use `DEVICE-1`, `DEVICE-2` prefixes (no hardware needed)
- **Real device tests**: Use actual ADB serial numbers (require physical devices)

### Test Naming Convention
- `test_*.py` - Test files (pytest auto-discovery)
- `test_{feature}.py` - Feature-specific tests
- `test_{feature}_integration.py` - Integration tests
- `test_phase{N}_{feature}.py` - Phase-based implementation tests

### Test File Location
- Component tests → Same directory as feature (e.g., `tests/core/`)
- Integration tests → Appropriate feature directory or `tests/core/`
- End-to-end tests → `tests/core/` or feature-specific directory

## Configuration Files

- **pytest.ini** - Pytest configuration (test discovery, markers, options)
- **conftest.py** - Shared fixtures and test utilities (if exists)
- **01_input/sample_tasks.csv** - Test task data
- **config/google_accounts.json** - Test account pool
- **ui_dumps/** - UI element detection test data

## Test Categories

### Unit Tests
- Individual function/class tests
- Mock dependencies
- Fast execution

### Integration Tests
- Multiple component interaction
- Real dependencies (may use mocks for external services)
- Medium execution time

### End-to-End Tests
- Full pipeline execution
- Real devices and services
- Slow execution time

### GUI Tests
- PyQt6 component tests
- User interaction simulation
- Visual verification (screenshots)

## Best Practices

1. **Always use appropriate test directory** based on feature area
2. **Check INDEX.md** in each directory before adding new tests
3. **Use descriptive test names** that explain what is being tested
4. **Mock external dependencies** when possible (ADB, network, etc.)
5. **Tag real device tests** appropriately (may require specific markers)
6. **Update INDEX.md** when adding new test files
7. **Keep test data** in `01_input/` or test-specific fixtures

## Test Dependencies

### Required Packages
```
pytest>=8.3.3
pytest-cov
pytest-xdist (for parallel execution)
PyQt6 (for GUI tests)
```

### Real Device Requirements
- ADB installed and in PATH
- Physical Android devices connected via USB
- Devices properly configured (developer mode, USB debugging)

### External Services
- Some tests may require internet connection
- YouTube tests may require valid Google accounts
- VPN tests require NekoBox app on devices

## Known Issues

- **Real device tests** may fail if devices are not connected
- **Network tests** may be flaky depending on connectivity
- **GUI tests** may require display server (XVFB for headless)
- **YouTube tests** may be affected by rate limiting

## See Also

- [Main README](../README.md) - Project overview
- [CLAUDE.md](../CLAUDE.md) - Development guidelines
- [docs/guides/](../docs/guides/) - User guides and tutorials
- [docs/reports/](../docs/reports/) - Test results and status reports
