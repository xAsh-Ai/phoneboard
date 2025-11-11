"""
Colored Widget Components

Provides pre-styled widgets using constants.py color system.
All widgets automatically apply consistent colors from centralized constants.

Week 3 Day 1-2: Color System Implementation
Created: 2025-11-04

Usage Examples:
    # Colored button with hover effects
    btn = ColoredButton(parent, text="▶️ 시작", command=start, button_type="success")

    # Status label with automatic emoji + color
    status = StatusLabel(parent, status="Connected")
    status.update_status("Disconnected")  # Dynamic update

    # Colored progress bar
    progress = create_progress_bar(parent, status="working", length=300)
"""

import tkinter as tk
from tkinter import ttk
from gui.constants import (
    BUTTON_COLORS, STATUS_COLORS, BG_COLORS, TEXT_COLORS,
    DEVICE_STATUS_STYLES, LOG_STYLES,
    get_button_style, get_status_color, get_device_status_style, get_log_style
)


class ColoredButton(tk.Button):
    """
    Button with automatic color system support, hover effects, and accessibility features.

    Args:
        parent: Parent widget
        text: Button text (supports emoji)
        command: Click callback function
        button_type: Color scheme - "primary", "secondary", "success", "danger",
                     "warning", "info", "light", "dark"
        tooltip: Screen reader text (ARIA label equivalent) - optional
        **kwargs: Additional tk.Button parameters

    Example:
        btn = ColoredButton(
            parent,
            text="▶️ 복구 시작",
            command=start_recovery,
            button_type="success",  # Green button
            tooltip="Start device recovery process"
        )
    """

    def __init__(self, parent, text, command, button_type="primary", tooltip="", **kwargs):
        style = get_button_style(button_type)

        # Extract or set defaults
        width = kwargs.pop('width', None)
        padx = kwargs.pop('padx', 10)
        pady = kwargs.pop('pady', 5)
        font = kwargs.pop('font', ("Segoe UI", 10))

        # Wrap command with press animation
        original_command = command
        
        def animated_command():
            # Trigger press animation
            from gui.components.animations import animate_button_press
            animate_button_press(self, style['bg'], style['active'])
            # Execute original command
            if original_command:
                original_command()

        super().__init__(
            parent,
            text=text,
            command=animated_command,
            bg=style['bg'],
            fg=style['fg'],
            activebackground=style['active'],
            relief=tk.FLAT,
            borderwidth=0,
            padx=padx,
            pady=pady,
            font=font,
            cursor="hand2",
            highlightthickness=0,  # Initially no highlight
            **kwargs
        )

        # Apply width if specified
        if width:
            self.config(width=width)

        # Store style and tooltip for hover effects
        self._style = style
        self._tooltip = tooltip or text  # Default to button text
        self._tooltip_window = None

        # Bind hover effects
        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)

        # Bind focus indicators (keyboard navigation)
        self.bind("<FocusIn>", self._on_focus_in)
        self.bind("<FocusOut>", self._on_focus_out)

        # Make keyboard accessible
        self.config(takefocus=1)

    def _on_enter(self, event):
        """Mouse enter - apply hover color and show tooltip"""
        self.config(bg=self._style['hover'])
        self._show_tooltip(event)

    def _on_leave(self, event):
        """Mouse leave - restore normal color and hide tooltip"""
        # Only restore if not focused
        if not self.focus_displayof() == self:
            self.config(bg=self._style['bg'])
        self._hide_tooltip()

    def _on_focus_in(self, event):
        """Keyboard focus gained - show focus indicator"""
        self.config(
            highlightthickness=3,
            highlightbackground="#0056b3",  # Primary blue
            highlightcolor="#0056b3",
            bg=self._style['hover']  # Also highlight background
        )

    def _on_focus_out(self, event):
        """Keyboard focus lost - hide focus indicator"""
        self.config(
            highlightthickness=0,
            bg=self._style['bg']
        )

    def _show_tooltip(self, event):
        """Show tooltip (screen reader support equivalent to ARIA label)"""
        if not self._tooltip:
            return

        # Calculate position
        x = self.winfo_rootx() + 25
        y = self.winfo_rooty() + self.winfo_height() + 5

        # Create tooltip window
        self._tooltip_window = tk.Toplevel(self)
        self._tooltip_window.wm_overrideredirect(True)
        self._tooltip_window.wm_geometry(f"+{x}+{y}")

        label = tk.Label(
            self._tooltip_window,
            text=self._tooltip,
            background="#ffffe0",  # Light yellow
            foreground="#000000",  # Black text (high contrast)
            relief=tk.SOLID,
            borderwidth=1,
            font=("맑은 고딕", 9),
            padx=5,
            pady=2
        )
        label.pack()

    def _hide_tooltip(self):
        """Hide tooltip"""
        if self._tooltip_window:
            self._tooltip_window.destroy()
            self._tooltip_window = None


class StatusLabel(ttk.Label):
    """
    Label with automatic status color and emoji support.

    Args:
        parent: Parent widget
        status: Device status - "Connected", "Disconnected", "Working",
                "Waiting", "Error", "Completed"
        text: Optional custom text (defaults to status name)
        **kwargs: Additional ttk.Label parameters

    Example:
        label = StatusLabel(parent, status="Connected")
        label.update_status("Working")  # Change status dynamically
    """

    def __init__(self, parent, status, text="", **kwargs):
        style = get_device_status_style(status)
        display_text = text or status

        super().__init__(
            parent,
            text=f"{style['emoji']} {display_text}",
            foreground=style['text_color'],
            **kwargs
        )

        self._current_status = status

    def update_status(self, status, text=""):
        """Update label to new status with corresponding color and emoji"""
        style = get_device_status_style(status)
        display_text = text or status

        self.config(
            text=f"{style['emoji']} {display_text}",
            foreground=style['text_color']
        )

        self._current_status = status

    def get_status(self):
        """Get current status"""
        return self._current_status


class LogText(tk.Text):
    """
    Text widget pre-configured for colored log messages.

    Automatically applies colors based on log levels (DEBUG, INFO, SUCCESS,
    WARNING, ERROR, CRITICAL).

    Args:
        parent: Parent widget
        **kwargs: Additional tk.Text parameters

    Example:
        log_widget = LogText(parent, height=20, width=80)
        log_widget.add_log("INFO", "System started")
        log_widget.add_log("ERROR", "Connection failed")
    """

    def __init__(self, parent, **kwargs):
        # Set defaults
        kwargs.setdefault('wrap', tk.WORD)
        kwargs.setdefault('font', ("Consolas", 9))
        kwargs.setdefault('bg', BG_COLORS['default'])
        kwargs.setdefault('fg', TEXT_COLORS['primary'])

        super().__init__(parent, **kwargs)

        # Configure log level tags
        self._configure_log_tags()

    def _configure_log_tags(self):
        """Configure text tags for each log level"""
        for level in ["DEBUG", "INFO", "SUCCESS", "WARNING", "ERROR", "CRITICAL"]:
            style = get_log_style(level)

            self.tag_config(
                level.lower(),
                foreground=style['color'],
                font=("Consolas", 9, style['weight'])
            )

    def add_log(self, level: str, message: str):
        """
        Add a colored log message.

        Args:
            level: Log level (DEBUG, INFO, SUCCESS, WARNING, ERROR, CRITICAL)
            message: Log message text
        """
        style = get_log_style(level)

        self.insert(
            "end",
            f"{style['emoji']} [{level:8}] {message}\n",
            level.lower()
        )

        # Auto-scroll to bottom
        self.see("end")

    def clear_logs(self):
        """Clear all log messages"""
        self.delete("1.0", "end")


def create_progress_bar(parent, status="working", length=300, mode='determinate', **kwargs):
    """
    Create a progress bar with status-based color and optional animations.

    Args:
        parent: Parent widget
        status: Status determining color - "working" (blue + pulse), "success" (green),
                "error" (red), "warning" (yellow), "info" (light blue)
        length: Progress bar width in pixels
        mode: 'determinate' or 'indeterminate'
        **kwargs: Additional ttk.Progressbar parameters

    Returns:
        ttk.Progressbar widget with custom colored style and animation support

    Methods added to progress bar:
        .start_pulse() - Start pulse animation for "working" state
        .stop_pulse() - Stop pulse animation
        .show_success() - Animate success state (brief flash)
        .show_error() - Animate error state (shake)

    Example:
        progress = create_progress_bar(parent, status="working", length=400)
        progress.start_pulse()  # Start pulsing for "working" state
        progress['value'] = 75  # Set progress to 75%
        progress.stop_pulse()  # Stop pulsing
        progress.show_success()  # Flash success
    """
    from gui.components.animations import animate_pulse, animate_error_shake
    
    style = ttk.Style()
    style_name = f"{status.capitalize()}.Horizontal.TProgressbar"

    # Configure custom style
    style.configure(
        style_name,
        troughcolor=BG_COLORS['panel'],
        background=STATUS_COLORS.get(status, STATUS_COLORS['working']),
        bordercolor=BORDER_COLORS.get('default', '#dee2e6'),
        lightcolor=STATUS_COLORS.get(status, STATUS_COLORS['working']),
        darkcolor=STATUS_COLORS.get(status, STATUS_COLORS['working'])
    )

    progress = ttk.Progressbar(
        parent,
        style=style_name,
        length=length,
        mode=mode,
        **kwargs
    )

    # Add animation methods to progress bar instance
    progress._pulse_stop_fn = None

    def start_pulse():
        """Start pulse animation for 'working' state"""
        if status == "working":
            color1 = STATUS_COLORS['working']
            color2 = STATUS_COLORS['processing']
            progress._pulse_stop_fn = animate_pulse(progress, color1, color2)

    def stop_pulse():
        """Stop pulse animation"""
        if progress._pulse_stop_fn:
            progress._pulse_stop_fn()
            progress._pulse_stop_fn = None

    def show_success():
        """Flash success color briefly"""
        original_style = style_name
        success_style = "Success.Horizontal.TProgressbar"
        progress.configure(style=success_style)
        progress.after(300, lambda: progress.configure(style=original_style))

    def show_error():
        """Shake to indicate error"""
        animate_error_shake(progress)

    # Attach methods to progress bar
    progress.start_pulse = start_pulse
    progress.stop_pulse = stop_pulse
    progress.show_success = show_success
    progress.show_error = show_error

    return progress


def create_colored_frame(parent, bg_type="panel", **kwargs):
    """
    Create a frame with background color from constants.

    Args:
        parent: Parent widget
        bg_type: Background type - "default", "panel", "hover", "active",
                 "disabled", "selected"
        **kwargs: Additional tk.Frame parameters

    Returns:
        tk.Frame with colored background

    Example:
        frame = create_colored_frame(parent, bg_type="panel", padx=10, pady=10)
    """
    bg_color = BG_COLORS.get(bg_type, BG_COLORS['default'])

    return tk.Frame(
        parent,
        bg=bg_color,
        **kwargs
    )


def apply_selection_colors(widget):
    """
    Apply selection colors to listbox or text widget.

    Args:
        widget: tk.Listbox or tk.Text widget

    Example:
        listbox = tk.Listbox(parent)
        apply_selection_colors(listbox)  # Light blue selection
    """
    if isinstance(widget, (tk.Listbox, tk.Text)):
        widget.config(
            selectbackground=BG_COLORS['selected'],
            selectforeground=TEXT_COLORS['primary']
        )


# Import necessary border colors if not already imported
try:
    from gui.constants import BORDER_COLORS
except ImportError:
    # Fallback if BORDER_COLORS not defined
    BORDER_COLORS = {
        'default': '#dee2e6',
        'light': '#e9ecef',
        'dark': '#343a40'
    }


# Convenience functions for common button types

def create_primary_button(parent, text, command, **kwargs):
    """Create a blue primary action button"""
    return ColoredButton(parent, text, command, button_type="primary", **kwargs)


def create_success_button(parent, text, command, **kwargs):
    """Create a green success button"""
    return ColoredButton(parent, text, command, button_type="success", **kwargs)


def create_danger_button(parent, text, command, **kwargs):
    """Create a red danger/delete button"""
    return ColoredButton(parent, text, command, button_type="danger", **kwargs)


def create_warning_button(parent, text, command, **kwargs):
    """Create a yellow warning button"""
    return ColoredButton(parent, text, command, button_type="warning", **kwargs)


def create_secondary_button(parent, text, command, **kwargs):
    """Create a gray secondary button"""
    return ColoredButton(parent, text, command, button_type="secondary", **kwargs)


# Usage documentation
__all__ = [
    'ColoredButton',
    'StatusLabel',
    'LogText',
    'create_progress_bar',
    'create_colored_frame',
    'apply_selection_colors',
    'create_primary_button',
    'create_success_button',
    'create_danger_button',
    'create_warning_button',
    'create_secondary_button',
]
