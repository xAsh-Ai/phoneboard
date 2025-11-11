"""
Universal Tooltip Component for PhoneBoard GUI

Provides a lightweight, reusable tooltip system with:
- Configurable hover delay (default 800ms)
- Multi-line text support
- Auto-positioning near cursor
- Theme-aware styling
- Simple integration with any Tkinter widget

Usage:
    from gui.components.tooltip import UniversalTooltip

    # Add tooltip to a button
    button = ttk.Button(parent, text="Click Me")
    UniversalTooltip(button, "이 버튼을 클릭하면\n작업이 시작됩니다")

    # Custom delay
    UniversalTooltip(button, "Help text", delay=1000)
"""

import tkinter as tk
from tkinter import ttk


class UniversalTooltip:
    """
    Universal tooltip component that displays helpful hints on hover.

    Features:
    - Shows after configurable delay (default 800ms)
    - Supports multi-line text with \n
    - Auto-hides when mouse leaves widget
    - Cancels on click to avoid obstruction
    - Positions near cursor for easy reading

    Attributes:
        widget: The Tkinter widget to attach tooltip to
        text: The tooltip text (can include \n for multiple lines)
        delay: Milliseconds before showing tooltip (default 800)
        tooltip_window: Reference to the tooltip toplevel window
        scheduled: Reference to scheduled after() callback
    """

    def __init__(self, widget, text: str, delay: int = 800):
        """
        Initialize tooltip for a widget.

        Args:
            widget: Any Tkinter widget (Button, Label, Entry, etc.)
            text: Tooltip text to display (use \n for line breaks)
            delay: Milliseconds to wait before showing tooltip (default 800)
        """
        self.widget = widget
        self.text = text
        self.delay = delay
        self.tooltip_window = None
        self.scheduled = None

        # Bind mouse events
        widget.bind("<Enter>", self.on_enter, add="+")
        widget.bind("<Leave>", self.on_leave, add="+")
        widget.bind("<ButtonPress>", self.on_leave, add="+")

    def on_enter(self, event=None):
        """
        Called when mouse enters widget.
        Schedules tooltip to appear after delay.
        """
        # Cancel any previously scheduled tooltip
        self.cancel_scheduled()

        # Schedule new tooltip
        self.scheduled = self.widget.after(self.delay, self.show)

    def on_leave(self, event=None):
        """
        Called when mouse leaves widget or user clicks.
        Immediately hides tooltip and cancels any scheduled show.
        """
        self.cancel_scheduled()
        self.hide()

    def cancel_scheduled(self):
        """Cancel any scheduled tooltip show event."""
        if self.scheduled:
            self.widget.after_cancel(self.scheduled)
            self.scheduled = None

    def show(self):
        """
        Display the tooltip window near the cursor.
        Creates a borderless toplevel window with styled text.
        """
        if self.tooltip_window or not self.text:
            return

        # Get cursor position
        x = self.widget.winfo_pointerx() + 15  # 15px offset to right
        y = self.widget.winfo_pointery() + 10  # 10px offset below

        # Create tooltip window
        self.tooltip_window = tk.Toplevel(self.widget)
        self.tooltip_window.wm_overrideredirect(True)  # Remove window border
        self.tooltip_window.wm_geometry(f"+{x}+{y}")

        # Create tooltip frame with border
        frame = tk.Frame(
            self.tooltip_window,
            background="#ffffe0",  # Light yellow background
            relief=tk.SOLID,
            borderwidth=1
        )
        frame.pack()

        # Create label with tooltip text
        label = tk.Label(
            frame,
            text=self.text,
            justify=tk.LEFT,
            background="#ffffe0",
            foreground="#000000",
            relief=tk.FLAT,
            font=("맑은 고딕", 9),
            padx=8,
            pady=6
        )
        label.pack()

    def hide(self):
        """Destroy the tooltip window if it exists."""
        if self.tooltip_window:
            self.tooltip_window.destroy()
            self.tooltip_window = None


class TooltipManager:
    """
    Optional manager for batch tooltip operations.

    Useful for:
    - Loading tooltips from config file
    - Applying tooltips to multiple widgets at once
    - Centralizing tooltip text for easy updates

    Usage:
        manager = TooltipManager()
        manager.load_from_json("config/tooltips.json")
        manager.apply_to_widget(button, "device_panel.recovery_button")
    """

    def __init__(self):
        """Initialize empty tooltip registry."""
        self.tooltips = {}

    def load_from_json(self, filepath: str):
        """
        Load tooltip text from JSON file.

        Expected format:
        {
            "panel_name": {
                "widget_id": "Tooltip text here",
                "another_widget": "More text\nWith multiple lines"
            }
        }

        Args:
            filepath: Path to JSON file containing tooltip text
        """
        import json
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                self.tooltips = json.load(f)
        except FileNotFoundError:
            print(f"Warning: Tooltip file not found: {filepath}")
            self.tooltips = {}
        except json.JSONDecodeError as e:
            print(f"Warning: Invalid JSON in tooltip file: {e}")
            self.tooltips = {}

    def get_text(self, key_path: str) -> str:
        """
        Get tooltip text by dot-separated key path.

        Args:
            key_path: Dot-separated path like "device_panel.recovery_button"

        Returns:
            Tooltip text or empty string if not found
        """
        keys = key_path.split('.')
        value = self.tooltips

        for key in keys:
            if isinstance(value, dict) and key in value:
                value = value[key]
            else:
                return ""

        return value if isinstance(value, str) else ""

    def apply_to_widget(self, widget, key_path: str, delay: int = 800):
        """
        Apply tooltip to widget using text from registry.

        Args:
            widget: Tkinter widget
            key_path: Dot-separated key path to tooltip text
            delay: Milliseconds before showing tooltip

        Returns:
            UniversalTooltip instance or None if text not found
        """
        text = self.get_text(key_path)
        if text:
            return UniversalTooltip(widget, text, delay)
        else:
            print(f"Warning: No tooltip text found for {key_path}")
            return None


# Convenience function for quick tooltip creation
def add_tooltip(widget, text: str, delay: int = 800):
    """
    Quick function to add tooltip to any widget.

    Args:
        widget: Any Tkinter widget
        text: Tooltip text (use \n for line breaks)
        delay: Milliseconds before showing (default 800)

    Returns:
        UniversalTooltip instance

    Example:
        button = ttk.Button(parent, text="복구")
        add_tooltip(button, "디바이스를 자동으로 복구합니다\n약 2-5분 소요")
    """
    return UniversalTooltip(widget, text, delay)
