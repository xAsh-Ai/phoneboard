# GUI Tests Index

This directory contains all GUI-related test files for the PhoneBoard application.

## Test Files

### Accessibility & UX Tests
- **test_accessibility_features.py** - Tests for accessibility features (tooltips, keyboard navigation, screen reader support)
- **test_animations_complete.py** - Complete animation system tests (transitions, loading states, progress indicators)
- **test_error_dialogs.py** - Error dialog presentation and user interaction tests
- **test_tooltips.py** - Tooltip functionality and positioning tests

### GUI Components Tests
- **test_color_system.py** - Color system and theme consistency tests
- **test_event_bus.py** - Event bus communication between GUI components
- **test_first_run_wizard.py** - First-time setup wizard flow tests
- **test_tasks_panel_gui.py** - Tasks panel GUI integration tests
- **test_youtube_login_gui.py** - YouTube login GUI panel tests

## Running Tests

```bash
# Run all GUI tests
pytest tests/gui/

# Run specific test file
pytest tests/gui/test_accessibility_features.py

# Run with verbose output
pytest tests/gui/ -v

# Run specific test function
pytest tests/gui/test_color_system.py::test_color_constants
```

## Test Categories

### Week 3 Implementation Tests
- Color system (Day 1-2)
- Accessibility features (Day 3-4)
- Animations (Day 5-6)
- Event bus architecture (Day 7-8)

### Integration Tests
- Task panel integration
- YouTube login panel integration
- First-run wizard flow

## Notes
- All GUI tests use PyQt6
- Mock data and fixtures defined in conftest.py (if exists)
- Screenshot comparison tests may require visual verification
- Event bus tests verify inter-component communication
