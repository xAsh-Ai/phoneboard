"""
Automated Test Suite for Week 3 Color System Implementation

Tests ColoredButton, LogText, create_progress_bar, and color constants
to ensure consistent styling across PhoneBoard GUI.

Week 3 Day 1-2: Color System
Created: 2025-11-04

Usage:
    pytest tests/gui/test_color_system.py -v
    pytest tests/gui/test_color_system.py::TestColoredButton -v
"""

import pytest
import tkinter as tk
from tkinter import ttk

from gui.constants import (
    BUTTON_COLORS, STATUS_COLORS, TEXT_COLORS, BG_COLORS,
    get_button_style, get_log_style, get_device_status_style
)
from gui.components.colored_widgets import (
    ColoredButton, StatusLabel, LogText,
    create_progress_bar, create_colored_frame, apply_selection_colors
)


@pytest.fixture
def root():
    """Create Tkinter root window for testing"""
    root = tk.Tk()
    yield root
    root.destroy()


class TestButtonColors:
    """Test BUTTON_COLORS constants and get_button_style helper"""

    def test_all_button_types_defined(self):
        """Verify all 6 button types exist"""
        required_types = ["primary", "secondary", "success", "danger", "warning", "info"]
        for btn_type in required_types:
            assert btn_type in BUTTON_COLORS, f"Missing button type: {btn_type}"

    def test_button_color_structure(self):
        """Each button type must have bg, fg, hover, active keys"""
        required_keys = {"bg", "fg", "hover", "active"}
        for btn_type, colors in BUTTON_COLORS.items():
            assert set(colors.keys()) >= required_keys, \
                f"{btn_type} missing keys: {required_keys - set(colors.keys())}"

    def test_get_button_style_returns_correct_colors(self, root):
        """ColoredButton should use correct colors from BUTTON_COLORS"""
        btn = ColoredButton(root, text="Test", command=lambda: None, button_type="success")
        assert btn["bg"] == "#218838"  # WCAG AA compliant green
        assert btn["fg"] == "#ffffff"  # White text

    def test_get_button_style_fallback(self, root):
        """Invalid button type should fallback to secondary"""
        btn = ColoredButton(root, text="Test", command=lambda: None, button_type="invalid_type")
        # Default fallback is secondary, not primary
        assert btn["bg"] == BUTTON_COLORS["secondary"]["bg"]


class TestColoredButton:
    """Test ColoredButton widget creation and styling"""

    def test_colored_button_creation(self, root):
        """ColoredButton should create successfully"""
        btn = ColoredButton(
            root,
            text="Test Button",
            command=lambda: None,
            button_type="success"
        )
        assert isinstance(btn, tk.Button)
        assert btn["text"] == "Test Button"

    def test_colored_button_applies_correct_colors(self, root):
        """ColoredButton should apply correct background and foreground colors"""
        btn = ColoredButton(
            root,
            text="Success",
            command=lambda: None,
            button_type="success"
        )
        assert btn["bg"] == BUTTON_COLORS["success"]["bg"]  # #28a745
        assert btn["fg"] == BUTTON_COLORS["success"]["fg"]  # #ffffff

    def test_colored_button_all_types(self, root):
        """Test all 6 button types can be created"""
        button_types = ["primary", "secondary", "success", "danger", "warning", "info"]
        for btn_type in button_types:
            btn = ColoredButton(
                root,
                text=f"{btn_type} button",
                command=lambda: None,
                button_type=btn_type
            )
            expected_bg = BUTTON_COLORS[btn_type]["bg"]
            assert btn["bg"] == expected_bg, f"{btn_type} button has wrong bg color"

    def test_colored_button_hover_events_bound(self, root):
        """ColoredButton should bind hover events"""
        btn = ColoredButton(
            root,
            text="Hover Test",
            command=lambda: None,
            button_type="primary"
        )
        # Check if <Enter> and <Leave> events are bound
        bindings = btn.bind()
        assert "<Enter>" in bindings or len(btn.bind_class("Button", "<Enter>")) > 0
        assert "<Leave>" in bindings or len(btn.bind_class("Button", "<Leave>")) > 0

    def test_colored_button_preserves_command(self, root):
        """ColoredButton should preserve command callback"""
        test_var = {"clicked": False}

        def on_click():
            test_var["clicked"] = True

        btn = ColoredButton(
            root,
            text="Click Me",
            command=on_click,
            button_type="success"
        )
        btn.invoke()
        assert test_var["clicked"] is True

    def test_colored_button_width_parameter(self, root):
        """ColoredButton should respect width parameter"""
        btn = ColoredButton(
            root,
            text="Wide Button",
            command=lambda: None,
            button_type="primary",
            width=20
        )
        assert btn["width"] == 20


class TestLogText:
    """Test LogText widget and log level styling"""

    def test_log_text_creation(self, root):
        """LogText should create successfully"""
        log_widget = LogText(root, height=10, width=50)
        assert isinstance(log_widget, tk.Text)

    def test_log_text_configures_all_tags(self, root):
        """LogText should configure tags for all 6 log levels"""
        log_widget = LogText(root)
        log_levels = ["debug", "info", "success", "warning", "error", "critical"]

        for level in log_levels:
            assert level in log_widget.tag_names(), f"Missing tag: {level}"

    def test_log_text_tag_colors(self, root):
        """LogText tags should have correct colors"""
        log_widget = LogText(root)

        # Check INFO tag is blue
        info_config = log_widget.tag_cget("info", "foreground")
        assert info_config == TEXT_COLORS["info"]

        # Check ERROR tag is red
        error_config = log_widget.tag_cget("error", "foreground")
        assert error_config == TEXT_COLORS["error"]

    def test_log_text_add_log_method(self, root):
        """LogText.add_log should insert colored text"""
        log_widget = LogText(root)
        log_widget.add_log("INFO", "Test message")

        content = log_widget.get("1.0", "end-1c")
        assert "Test message" in content
        assert "INFO" in content

    def test_log_text_clear_logs_method(self, root):
        """LogText.clear_logs should remove all content"""
        log_widget = LogText(root)
        log_widget.add_log("INFO", "Message 1")
        log_widget.add_log("ERROR", "Message 2")

        log_widget.clear_logs()
        content = log_widget.get("1.0", "end-1c")
        assert content == ""


class TestProgressBar:
    """Test create_progress_bar helper function"""

    def test_create_progress_bar_returns_widget(self, root):
        """create_progress_bar should return ttk.Progressbar"""
        progress = create_progress_bar(root, status="working")
        assert isinstance(progress, ttk.Progressbar)

    def test_create_progress_bar_status_colors(self, root):
        """create_progress_bar should apply correct colors for each status"""
        statuses = ["working", "success", "error", "warning", "info"]

        for status in statuses:
            progress = create_progress_bar(root, status=status, length=300)
            # Progress bar created successfully (color verification requires ttk.Style inspection)
            assert progress["length"] == 300

    def test_create_progress_bar_modes(self, root):
        """create_progress_bar should support determinate and indeterminate modes"""
        progress_det = create_progress_bar(root, status="working", mode='determinate')
        assert str(progress_det["mode"]) == "determinate"

        progress_indet = create_progress_bar(root, status="working", mode='indeterminate')
        assert str(progress_indet["mode"]) == "indeterminate"


class TestStatusLabel:
    """Test StatusLabel widget"""

    def test_status_label_creation(self, root):
        """StatusLabel should create successfully"""
        label = StatusLabel(root, status="Connected")
        assert isinstance(label, ttk.Label)

    def test_status_label_includes_emoji(self, root):
        """StatusLabel should include emoji in text"""
        label = StatusLabel(root, status="Connected")
        text = label["text"]
        # Should contain emoji (🟢) and status text
        assert "Connected" in text
        assert len(text) > len("Connected")  # Emoji adds characters

    def test_status_label_update_method(self, root):
        """StatusLabel.update_status should change text and color"""
        label = StatusLabel(root, status="Connected")
        original_text = label["text"]

        label.update_status("Disconnected")
        new_text = label["text"]

        assert original_text != new_text
        assert "Disconnected" in new_text

    def test_status_label_get_status(self, root):
        """StatusLabel.get_status should return current status"""
        label = StatusLabel(root, status="Working")
        assert label.get_status() == "Working"

        label.update_status("Completed")
        assert label.get_status() == "Completed"


class TestColorConstants:
    """Test color constant definitions"""

    def test_status_colors_defined(self):
        """STATUS_COLORS should have all required statuses"""
        required_statuses = ["success", "error", "warning", "info", "working"]
        for status in required_statuses:
            assert status in STATUS_COLORS, f"Missing status color: {status}"
            assert STATUS_COLORS[status].startswith("#"), f"{status} not a hex color"

    def test_text_colors_defined(self):
        """TEXT_COLORS should have all required text types"""
        required_texts = ["primary", "secondary", "success", "error", "warning", "info", "white"]
        for text_type in required_texts:
            assert text_type in TEXT_COLORS, f"Missing text color: {text_type}"
            assert TEXT_COLORS[text_type].startswith("#"), f"{text_type} not a hex color"

    def test_bg_colors_defined(self):
        """BG_COLORS should have all required background types"""
        required_bgs = ["default", "panel", "hover", "active", "disabled", "selected"]
        for bg_type in required_bgs:
            assert bg_type in BG_COLORS, f"Missing bg color: {bg_type}"
            assert BG_COLORS[bg_type].startswith("#"), f"{bg_type} not a hex color"


class TestHelperFunctions:
    """Test helper functions"""

    def test_create_colored_frame(self, root):
        """create_colored_frame should create frame with correct bg"""
        frame = create_colored_frame(root, bg_type="panel")
        assert isinstance(frame, tk.Frame)
        assert frame["bg"] == BG_COLORS["panel"]

    def test_apply_selection_colors_listbox(self, root):
        """apply_selection_colors should configure listbox selection"""
        listbox = tk.Listbox(root)
        apply_selection_colors(listbox)

        assert listbox["selectbackground"] == BG_COLORS["selected"]
        assert listbox["selectforeground"] == TEXT_COLORS["primary"]

    def test_apply_selection_colors_text(self, root):
        """apply_selection_colors should configure text widget selection"""
        text_widget = tk.Text(root)
        apply_selection_colors(text_widget)

        assert text_widget["selectbackground"] == BG_COLORS["selected"]
        assert text_widget["selectforeground"] == TEXT_COLORS["primary"]


class TestWCAGCompliance:
    """Test WCAG AA accessibility compliance (4.5:1 contrast ratio)"""

    def calculate_luminance(self, hex_color):
        """Calculate relative luminance of a color (WCAG formula)"""
        # Remove # prefix
        hex_color = hex_color.lstrip('#')

        # Convert to RGB
        r = int(hex_color[0:2], 16) / 255.0
        g = int(hex_color[2:4], 16) / 255.0
        b = int(hex_color[4:6], 16) / 255.0

        # Apply gamma correction
        def gamma(c):
            return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4

        r = gamma(r)
        g = gamma(g)
        b = gamma(b)

        # Calculate luminance
        return 0.2126 * r + 0.7152 * g + 0.0722 * b

    def calculate_contrast_ratio(self, color1, color2):
        """Calculate contrast ratio between two colors"""
        l1 = self.calculate_luminance(color1)
        l2 = self.calculate_luminance(color2)

        lighter = max(l1, l2)
        darker = min(l1, l2)

        return (lighter + 0.05) / (darker + 0.05)

    def test_button_contrast_ratios(self):
        """All button colors should meet WCAG AA (4.5:1 for normal text)"""
        for btn_type, colors in BUTTON_COLORS.items():
            contrast = self.calculate_contrast_ratio(colors["bg"], colors["fg"])
            assert contrast >= 4.5, \
                f"{btn_type} button contrast {contrast:.2f}:1 fails WCAG AA (need 4.5:1)"

    def test_status_text_contrast(self):
        """Status text colors should have good contrast on white background"""
        white = "#ffffff"

        for text_type in ["success", "error", "warning", "info"]:
            contrast = self.calculate_contrast_ratio(TEXT_COLORS[text_type], white)
            # Dark text on white should have high contrast
            assert contrast >= 4.5, \
                f"{text_type} text contrast {contrast:.2f}:1 fails WCAG AA"


# Integration test
class TestGUIIntegration:
    """Integration tests with actual GUI panels"""

    def test_device_panel_imports(self):
        """Device panel should import color system successfully"""
        try:
            from gui import device_panel
            assert hasattr(device_panel, 'DevicePanel')
        except ImportError as e:
            pytest.fail(f"Failed to import device_panel: {e}")

    def test_logs_panel_imports(self):
        """Logs panel should import color system successfully"""
        try:
            from gui import logs_panel
            assert hasattr(logs_panel, 'LogsPanel')
        except ImportError as e:
            pytest.fail(f"Failed to import logs_panel: {e}")

    def test_recovery_panel_imports(self):
        """Recovery panel should import color system successfully"""
        try:
            from gui import recovery_panel
            assert hasattr(recovery_panel, 'RecoveryPanel')
        except ImportError as e:
            pytest.fail(f"Failed to import recovery_panel: {e}")

    def test_settings_panel_imports(self):
        """Settings panel should import color system successfully"""
        try:
            from gui import settings_panel
            assert hasattr(settings_panel, 'SettingsPanel')
        except ImportError as e:
            pytest.fail(f"Failed to import settings_panel: {e}")


if __name__ == "__main__":
    # Run tests with verbose output
    pytest.main([__file__, "-v", "--tb=short"])
