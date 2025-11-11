# Core Tests Index

This directory contains core pipeline and orchestration test files.

## Test Files

### Pipeline Tests (Phase-based)
- **test_phoneboard.py** - Main PhoneBoard pipeline integration tests (mock devices)
- **test_single_device.py** - Single device execution tests
- **test_single_device_fixed.py** - Single device tests with fixes and improvements

### Phase 2: Account Pool & Task Loading
- **test_phase2.py** - Phase 2 complete feature tests (account pool integration)
- **test_phase2_complete.py** - Phase 2 full integration tests
- **test_phase2_gui_integration.py** - Phase 2 GUI integration tests
- **test_phase2_task_loading.py** - Task loading from Excel/CSV with account assignment

### Phase 3: Task Execution
- **test_phase3_task_execution.py** - Task execution workflow tests
- Device agent execution
- Result collection and reporting

### Phase 4: YouTube Integration
- **test_phase4_integration.py** - Phase 4 YouTube automation integration tests
- **test_phase4_unit.py** - Phase 4 unit tests (individual components)

### Account Management
- **test_account_assignment_integration.py** - Account pool assignment and rotation tests

## Running Tests

```bash
# Run all core tests
pytest tests/core/

# Run specific phase tests
pytest tests/core/test_phase2_complete.py
pytest tests/core/test_phase3_task_execution.py

# Run with coverage
pytest tests/core/ --cov=src.core --cov-report=html

# Run with verbose output
pytest tests/core/ -v -s
```

## Test Categories

### Pipeline Components
- **Preprocessing**: Excel/CSV validation and video ID extraction
- **Mapping/Joining**: Campaign and pricing data joins
- **Batching**: Task distribution across devices
- **Dispatching**: Queue management and task assignment
- **Execution**: Device agent task execution
- **Reporting**: Result aggregation and metrics

### Mock vs Real Testing
- Most tests use mock devices (`DEVICE-1`, `DEVICE-2`, etc.)
- Real device tests require physical Android devices
- Mock tests validate logic without hardware

### Account Pool Integration
- Account assignment strategies
- Rotation policies
- Lock management (stale lock detection)
- Pool monitoring

## Notes
- Mock devices start with `DEVICE-` prefix
- Real device tests use ADB serial numbers
- Test data in `01_input/sample_tasks.csv`
- Account pool config in `config/google_accounts.json`
- Phase tests build on each other (Phase 2 → Phase 3 → Phase 4)
