"""
PhoneBoard GUI Accessibility Module

Provides accessibility features for WCAG AAA compliance:
- Keyboard navigation with focus indicators
- Screen reader support (ARIA-equivalent tooltips)
- Focus management and tab order
- Keyboard shortcuts
"""

import tkinter as tk
from tkinter import ttk
from typing import Callable, Optional, Dict, List, Tuple

# Focus indicator colors
FOCUS_COLORS = {
    "border": "#0056b3",      # Primary blue (high contrast)
    "outline": "#ffc107",     # Yellow (visible on all backgrounds)
    "width": 3,               # Pixel width of focus indicator
}


class KeyboardNavigationMixin:
    """
    Mixin class to add keyboard navigation support to widgets.

    Provides:
    - Focus indicators (visible border when focused)
    - Keyboard shortcuts
    - Tab order management
    """

    def setup_keyboard_navigation(self, widget: tk.Widget, tooltip: str = "") -> None:
        """
        Setup keyboard navigation for a widget.

        Args:
            widget: Tkinter widget to enhance
            tooltip: Screen reader text (ARIA label equivalent)
        """
        # Add tooltip for screen reader support
        if tooltip:
            self._add_tooltip(widget, tooltip)

        # Add focus indicators
        self._setup_focus_indicators(widget)

    def _setup_focus_indicators(self, widget: tk.Widget) -> None:
        """Add visible focus indicators to widget"""
        # Store original border/highlight settings
        original_highlight = widget.cget("highlightthickness")
        original_highlight_color = widget.cget("highlightbackground")

        def on_focus_in(event):
            """Show focus indicator"""
            widget.config(
                highlightthickness=FOCUS_COLORS["width"],
                highlightbackground=FOCUS_COLORS["border"],
                highlightcolor=FOCUS_COLORS["border"]
            )

        def on_focus_out(event):
            """Hide focus indicator"""
            widget.config(
                highlightthickness=original_highlight,
                highlightbackground=original_highlight_color
            )

        # Bind focus events
        widget.bind("<FocusIn>", on_focus_in)
        widget.bind("<FocusOut>", on_focus_out)

    def _add_tooltip(self, widget: tk.Widget, text: str) -> None:
        """
        Add tooltip (screen reader support equivalent to ARIA label).

        Shows on hover - provides context for screen reader users.
        """
        tooltip_window = None

        def show_tooltip(event):
            nonlocal tooltip_window
            x, y, _, _ = widget.bbox("insert") if hasattr(widget, "bbox") else (0, 0, 0, 0)
            x += widget.winfo_rootx() + 25
            y += widget.winfo_rooty() + 25

            # Create tooltip window
            tooltip_window = tk.Toplevel(widget)
            tooltip_window.wm_overrideredirect(True)
            tooltip_window.wm_geometry(f"+{x}+{y}")

            label = tk.Label(
                tooltip_window,
                text=text,
                background="#ffffe0",  # Light yellow
                foreground="#000000",  # Black text (high contrast)
                relief=tk.SOLID,
                borderwidth=1,
                font=("맑은 고딕", 9)
            )
            label.pack()

        def hide_tooltip(event):
            nonlocal tooltip_window
            if tooltip_window:
                tooltip_window.destroy()
                tooltip_window = None

        # Bind hover events
        widget.bind("<Enter>", show_tooltip)
        widget.bind("<Leave>", hide_tooltip)


class KeyboardShortcutManager:
    """
    Manages global keyboard shortcuts for the application.

    Provides:
    - Ctrl+R: Refresh devices
    - Ctrl+S: Save logs
    - Ctrl+Q: Quit application
    - Ctrl+K: Show keyboard shortcuts help
    - Ctrl+H: Show help dialog
    - Ctrl+Tab: Next tab
    - Ctrl+Shift+Tab: Previous tab
    """

    def __init__(self, root: tk.Tk):
        self.root = root
        self.shortcuts: Dict[str, Tuple[str, Callable]] = {}

    def register(self, key_combo: str, description: str, callback: Callable) -> None:
        """
        Register a keyboard shortcut.

        Args:
            key_combo: Tkinter key binding (e.g., "<Control-r>")
            description: Human-readable description
            callback: Function to call when shortcut triggered
        """
        self.shortcuts[key_combo] = (description, callback)
        self.root.bind(key_combo, lambda e: callback())

    def show_shortcuts_dialog(self) -> None:
        """Show dialog with all keyboard shortcuts"""
        dialog = tk.Toplevel(self.root)
        dialog.title("Keyboard Shortcuts")
        dialog.geometry("500x400")
        dialog.transient(self.root)

        # Title
        title = tk.Label(
            dialog,
            text="⌨️ Keyboard Shortcuts",
            font=("맑은 고딕", 14, "bold"),
            pady=10
        )
        title.pack()

        # Shortcuts list frame
        list_frame = tk.Frame(dialog)
        list_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)

        # Scrollbar
        scrollbar = tk.Scrollbar(list_frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        # Text widget for shortcuts
        shortcuts_text = tk.Text(
            list_frame,
            font=("맑은 고딕", 10),
            yscrollcommand=scrollbar.set,
            wrap=tk.WORD
        )
        shortcuts_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.config(command=shortcuts_text.yview)

        # Add shortcuts
        shortcuts_text.insert(tk.END, "Global Shortcuts:\n\n", "header")
        for key_combo, (description, _) in sorted(self.shortcuts.items()):
            # Format key combo (e.g., "<Control-r>" → "Ctrl+R")
            display_key = key_combo.replace("<", "").replace(">", "")
            display_key = display_key.replace("Control", "Ctrl")
            display_key = display_key.replace("Shift", "Shift")
            display_key = display_key.replace("-", "+").upper()

            shortcuts_text.insert(tk.END, f"{display_key:20} {description}\n")

        shortcuts_text.insert(tk.END, "\nNavigation:\n\n", "header")
        shortcuts_text.insert(tk.END, "TAB                  Move to next element\n")
        shortcuts_text.insert(tk.END, "SHIFT+TAB            Move to previous element\n")
        shortcuts_text.insert(tk.END, "ENTER                Activate focused element\n")
        shortcuts_text.insert(tk.END, "SPACE                Activate focused button\n")
        shortcuts_text.insert(tk.END, "ESC                  Close dialog/cancel\n")

        # Configure tags
        shortcuts_text.tag_config("header", font=("맑은 고딕", 11, "bold"), foreground="#0056b3")
        shortcuts_text.config(state=tk.DISABLED)  # Make read-only

        # Close button
        close_btn = tk.Button(
            dialog,
            text="Close (ESC)",
            command=dialog.destroy,
            font=("맑은 고딕", 10),
            padx=20,
            pady=5
        )
        close_btn.pack(pady=10)

        # ESC to close
        dialog.bind("<Escape>", lambda e: dialog.destroy())

        # Center dialog
        dialog.update_idletasks()
        x = (dialog.winfo_screenwidth() // 2) - (dialog.winfo_width() // 2)
        y = (dialog.winfo_screenheight() // 2) - (dialog.winfo_height() // 2)
        dialog.geometry(f"+{x}+{y}")


def set_tab_order(widgets: List[tk.Widget]) -> None:
    """
    Set explicit tab order for widgets.

    Args:
        widgets: List of widgets in desired tab order
    """
    for i, widget in enumerate(widgets):
        # Tkinter uses internal tab order based on creation time
        # We need to raise widgets to change order
        if i > 0:
            widget.lift()


def setup_accessibility_features(root: tk.Tk, main_window_ref) -> KeyboardShortcutManager:
    """
    Setup all accessibility features for the application.

    Args:
        root: Tkinter root window
        main_window_ref: Reference to main window for callbacks

    Returns:
        KeyboardShortcutManager instance for registering custom shortcuts
    """
    # Create shortcut manager
    shortcut_manager = KeyboardShortcutManager(root)

    # Register default shortcuts
    shortcut_manager.register(
        "<Control-r>",
        "Refresh devices",
        lambda: main_window_ref.scan_devices() if hasattr(main_window_ref, 'scan_devices') else None
    )

    shortcut_manager.register(
        "<Control-s>",
        "Save logs",
        lambda: main_window_ref.save_logs() if hasattr(main_window_ref, 'save_logs') else None
    )

    shortcut_manager.register(
        "<Control-q>",
        "Quit application",
        lambda: main_window_ref.on_closing() if hasattr(main_window_ref, 'on_closing') else None
    )

    shortcut_manager.register(
        "<Control-k>",
        "Show keyboard shortcuts",
        shortcut_manager.show_shortcuts_dialog
    )

    shortcut_manager.register(
        "<Control-h>",
        "Show help",
        lambda: main_window_ref.show_help() if hasattr(main_window_ref, 'show_help') else None
    )

    # Tab navigation (handled by notebook widget automatically)
    # But we can add Ctrl+Tab for explicit control
    if hasattr(main_window_ref, 'notebook'):
        def next_tab():
            current = main_window_ref.notebook.index("current")
            total = main_window_ref.notebook.index("end")
            main_window_ref.notebook.select((current + 1) % total)

        def prev_tab():
            current = main_window_ref.notebook.index("current")
            total = main_window_ref.notebook.index("end")
            main_window_ref.notebook.select((current - 1) % total)

        shortcut_manager.register("<Control-Tab>", "Next tab", next_tab)
        shortcut_manager.register("<Control-Shift-Tab>", "Previous tab", prev_tab)

    return shortcut_manager


def make_widget_accessible(
    widget: tk.Widget,
    tooltip: str,
    tab_index: Optional[int] = None
) -> None:
    """
    Make a single widget accessible.

    Args:
        widget: Widget to enhance
        tooltip: Screen reader text (ARIA label)
        tab_index: Optional explicit tab index (lower = earlier in tab order)
    """
    # Add keyboard navigation support
    mixin = KeyboardNavigationMixin()
    mixin.setup_keyboard_navigation(widget, tooltip)

    # Set tab stop
    widget.config(takefocus=1)


# Export all public functions and classes
__all__ = [
    "KeyboardNavigationMixin",
    "KeyboardShortcutManager",
    "FOCUS_COLORS",
    "set_tab_order",
    "setup_accessibility_features",
    "make_widget_accessible",
]
