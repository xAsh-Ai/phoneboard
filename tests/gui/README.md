# GUI Test Suite

Automated tests for PhoneBoard GUI components, ensuring consistent styling and functionality across all panels.

---

## 📋 Test Modules

### test_color_system.py (Week 3)
**Purpose**: Validate Week 3 Color System implementation
**Coverage**: ColoredButton, LogText, create_progress_bar, color constants
**Test Count**: 40+ tests across 10 test classes

**Test Classes**:
- `TestButtonColors` - BUTTON_COLORS constants validation
- `TestColoredButton` - ColoredButton widget creation and styling
- `TestLogText` - LogText widget and log level colors
- `TestProgressBar` - create_progress_bar helper
- `TestStatusLabel` - StatusLabel widget
- `TestColorConstants` - All color constant definitions
- `TestHelperFunctions` - Helper utilities
- `TestWCAGCompliance` - Accessibility (4.5:1 contrast ratio)
- `TestGUIIntegration` - Integration with actual panels

---

## 🚀 Running Tests

### Run All GUI Tests
```bash
# From project root
pytest tests/gui/ -v
```

### Run Specific Test File
```bash
pytest tests/gui/test_color_system.py -v
```

### Run Specific Test Class
```bash
pytest tests/gui/test_color_system.py::TestColoredButton -v
```

### Run Specific Test
```bash
pytest tests/gui/test_color_system.py::TestColoredButton::test_colored_button_applies_correct_colors -v
```

### Run with Coverage Report
```bash
pytest tests/gui/ --cov=gui --cov-report=html
# Open htmlcov/index.html to view coverage
```

---

## 🎯 Test Categories

### Unit Tests (Fast)
Test isolated components without dependencies:
```bash
pytest tests/gui/ -m unit -v
```

### Integration Tests (Slower)
Test interactions between components:
```bash
pytest tests/gui/ -m integration -v
```

### GUI Tests (Requires Display)
Tests that need Tkinter display:
```bash
pytest tests/gui/ -m gui -v
```

### Week 3 Tests
All Week 3 Color System tests:
```bash
pytest tests/gui/ -m week3 -v
```

---

## 📊 Expected Test Results

### Test Color System (Week 3)
**Total Tests**: 40+
**Expected**: All PASS ✅

**Test Breakdown**:
- Button Colors: 4 tests
- ColoredButton: 7 tests
- LogText: 5 tests
- ProgressBar: 3 tests
- StatusLabel: 4 tests
- Color Constants: 3 tests
- Helper Functions: 3 tests
- WCAG Compliance: 2 tests (critical for accessibility)
- Integration: 4 tests

---

## 🧪 Sample Output

```
tests/gui/test_color_system.py::TestButtonColors::test_all_button_types_defined PASSED
tests/gui/test_color_system.py::TestButtonColors::test_button_color_structure PASSED
tests/gui/test_color_system.py::TestColoredButton::test_colored_button_creation PASSED
tests/gui/test_color_system.py::TestColoredButton::test_colored_button_applies_correct_colors PASSED
tests/gui/test_color_system.py::TestWCAGCompliance::test_button_contrast_ratios PASSED
tests/gui/test_color_system.py::TestWCAGCompliance::test_status_text_contrast PASSED

================================ 40 passed in 2.34s ================================
```

---

## ⚠️ Troubleshooting

### "No Display" Error (Linux/CI)
```bash
# Use virtual display
export DISPLAY=:99
Xvfb :99 -screen 0 1024x768x24 &
pytest tests/gui/ -v
```

### Import Errors
```bash
# Ensure you're in project root
cd c:\Users\nhyun\OneDrive\바탕 화면\phoneboard

# Install test dependencies
pip install pytest pytest-cov

# Run with Python module syntax
python -m pytest tests/gui/ -v
```

### Tkinter Not Available
```python
# Check if Tkinter is installed
python -c "import tkinter; print('Tkinter OK')"

# If not, install (varies by OS):
# Ubuntu: sudo apt-get install python3-tk
# macOS: brew install python-tk
# Windows: Included with Python installer
```

---

## 📝 Adding New Tests

### Test Template
```python
import pytest
import tkinter as tk
from gui.components.colored_widgets import ColoredButton

@pytest.fixture
def root():
    """Create Tkinter root for testing"""
    root = tk.Tk()
    yield root
    root.destroy()

class TestMyComponent:
    """Test my new component"""

    def test_component_creation(self, root):
        """Component should create successfully"""
        # Your test here
        pass
```

### Guidelines
1. **Use fixtures** for Tkinter root window
2. **Clean up** - always destroy root after test
3. **Be specific** - test one thing per test function
4. **Use assertions** - clear, descriptive assertion messages
5. **Mark tests** - use pytest markers (@pytest.mark.gui)

---

## 🎨 WCAG Compliance Tests

**Critical for Accessibility**: All color combinations must meet WCAG AA standard (4.5:1 contrast ratio).

### Contrast Ratio Formula
```python
def calculate_contrast_ratio(color1, color2):
    """
    Calculate contrast ratio between two colors
    WCAG AA requires 4.5:1 for normal text
    WCAG AAA requires 7:1 for normal text
    """
    # Implementation in test_color_system.py
    pass
```

### Tested Combinations
- ✅ Button backgrounds vs white text (success, danger, primary, info, secondary)
- ✅ Text colors vs white background (success, error, warning, info)
- ✅ Status indicators vs panel background

---

## 🔧 CI/CD Integration

### GitHub Actions Example
```yaml
name: GUI Tests

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - name: Set up Python
        uses: actions/setup-python@v2
        with:
          python-version: '3.11'
      - name: Install dependencies
        run: |
          pip install -r requirements.txt
          pip install pytest pytest-cov
      - name: Run GUI tests
        run: |
          export DISPLAY=:99
          Xvfb :99 -screen 0 1024x768x24 &
          pytest tests/gui/ -v --cov=gui --cov-report=xml
      - name: Upload coverage
        uses: codecov/codecov-action@v2
```

---

## 📚 Related Documentation

- [Week 3 Color System Usage Guide](../../docs/guides/WEEK3_COLOR_SYSTEM_USAGE.md)
- [Week 3 Completion Report](../../docs/reports/WEEK3_DAY1-2_COLOR_SYSTEM_COMPLETE.md)
- [Color System Quick Reference](../../docs/guides/COLOR_SYSTEM_QUICK_REFERENCE.md)

---

**Last Updated**: 2025-11-04
**Status**: Ready for Testing
**Coverage Target**: 90%+ for color system components
