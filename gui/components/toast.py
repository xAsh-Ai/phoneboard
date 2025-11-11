"""
Toast Notification System - Week 3 Day 5-6

Non-intrusive notifications that slide in from top-right and auto-dismiss.

Features:
- Color-coded backgrounds (success, error, warning, info)
- Slide-in/fade-out animations
- Auto-dismiss after configurable timeout (default 3-5s)
- Queue multiple notifications
- Click to dismiss
- Emoji support for visual categorization

Example:
    toast = ToastManager(root_window)
    toast.show_success("Device connected successfully!")
    toast.show_error("Failed to deploy profile")
    toast.show_warning("Network unstable")
    toast.show_info("Processing 5 devices...")
"""

import tkinter as tk
from tkinter import font as tkfont
from typing import Optional, List
from gui.components.animations import animate_slide, ANIMATION_CONFIG
from gui.constants import STATUS_COLORS


# Toast configuration
TOAST_CONFIG = {
    "width": 350,
    "padding": 15,
    "margin_top": 10,
    "margin_right": 10,
    "spacing": 10,  # Space between stacked toasts
    "duration_short": 3000,  # 3 seconds
    "duration_normal": 5000,  # 5 seconds
    "duration_long": 8000,  # 8 seconds
    "slide_duration": 250,  # ms for slide-in animation
    "fade_duration": 200,  # ms for fade-out animation
}


# Toast types with colors and emoji
TOAST_TYPES = {
    "success": {
        "bg": STATUS_COLORS.get("success", "#28a745"),
        "fg": "#ffffff",
        "emoji": "✅",
        "duration": TOAST_CONFIG["duration_normal"],
    },
    "error": {
        "bg": STATUS_COLORS.get("error", "#dc3545"),
        "fg": "#ffffff",
        "emoji": "❌",
        "duration": TOAST_CONFIG["duration_long"],
    },
    "warning": {
        "bg": STATUS_COLORS.get("warning", "#ffc107"),
        "fg": "#000000",
        "emoji": "⚠️",
        "duration": TOAST_CONFIG["duration_normal"],
    },
    "info": {
        "bg": STATUS_COLORS.get("processing", "#17a2b8"),
        "fg": "#ffffff",
        "emoji": "ℹ️",
        "duration": TOAST_CONFIG["duration_normal"],
    },
}


class Toast:
    """
    Individual toast notification.

    Automatically slides in from right, displays for duration, then slides out.
    """

    def __init__(
        self,
        parent: tk.Tk,
        message: str,
        toast_type: str = "info",
        duration: Optional[int] = None,
        position_y: int = 10,
        on_dismiss: Optional[callable] = None
    ):
        self.parent = parent
        self.message = message
        self.toast_type = toast_type
        self.on_dismiss = on_dismiss
        self.position_y = position_y

        # Get toast style
        style = TOAST_TYPES.get(toast_type, TOAST_TYPES["info"])
        self.duration = duration or style["duration"]

        # Create toast frame (positioned off-screen initially)
        self.frame = tk.Frame(
            parent,
            bg=style["bg"],
            relief=tk.RAISED,
            borderwidth=2
        )

        # Create content
        self._create_content(style)

        # Position off-screen to the right
        screen_width = parent.winfo_screenwidth()
        self.start_x = screen_width
        self.end_x = screen_width - TOAST_CONFIG["width"] - TOAST_CONFIG["margin_right"]

        self.frame.place(
            x=self.start_x,
            y=position_y,
            width=TOAST_CONFIG["width"]
        )

        # Bind click to dismiss
        self.frame.bind("<Button-1>", lambda e: self.dismiss())
        for child in self.frame.winfo_children():
            child.bind("<Button-1>", lambda e: self.dismiss())

        # Track state
        self.dismissed = False
        self.dismiss_timer = None

        # Animate in
        self._slide_in()

    def _create_content(self, style: dict):
        """Create toast content with emoji and message"""
        content_frame = tk.Frame(
            self.frame,
            bg=style["bg"],
            padx=TOAST_CONFIG["padding"],
            pady=TOAST_CONFIG["padding"]
        )
        content_frame.pack(fill=tk.BOTH, expand=True)

        # Emoji
        emoji_label = tk.Label(
            content_frame,
            text=style["emoji"],
            bg=style["bg"],
            fg=style["fg"],
            font=("Segoe UI Emoji", 16),
            cursor="hand2"
        )
        emoji_label.pack(side=tk.LEFT, padx=(0, 10))

        # Message
        message_label = tk.Label(
            content_frame,
            text=self.message,
            bg=style["bg"],
            fg=style["fg"],
            font=("맑은 고딕", 10),
            wraplength=TOAST_CONFIG["width"] - 80,
            justify=tk.LEFT,
            cursor="hand2"
        )
        message_label.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        # Close button
        close_btn = tk.Label(
            content_frame,
            text="✕",
            bg=style["bg"],
            fg=style["fg"],
            font=("Arial", 12, "bold"),
            cursor="hand2"
        )
        close_btn.pack(side=tk.RIGHT, padx=(10, 0))
        close_btn.bind("<Button-1>", lambda e: self.dismiss())

    def _slide_in(self):
        """Slide toast in from right"""
        def on_complete():
            # Schedule auto-dismiss
            self.dismiss_timer = self.frame.after(self.duration, self.dismiss)

        animate_slide(
            self.frame,
            from_x=self.start_x,
            to_x=self.end_x,
            from_y=self.position_y,
            to_y=self.position_y,
            duration=TOAST_CONFIG["slide_duration"],
            callback=on_complete
        )

    def _slide_out(self):
        """Slide toast out to the right"""
        def on_complete():
            self.frame.destroy()
            if self.on_dismiss:
                self.on_dismiss(self)

        animate_slide(
            self.frame,
            from_x=self.end_x,
            to_x=self.start_x,
            from_y=self.position_y,
            to_y=self.position_y,
            duration=TOAST_CONFIG["slide_duration"],
            callback=on_complete
        )

    def dismiss(self):
        """Dismiss toast (slide out and destroy)"""
        if self.dismissed:
            return

        self.dismissed = True

        # Cancel auto-dismiss timer
        if self.dismiss_timer:
            self.frame.after_cancel(self.dismiss_timer)

        # Slide out
        self._slide_out()

    def update_position(self, new_y: int):
        """Update vertical position (for repositioning when other toasts dismissed)"""
        current_info = self.frame.place_info()
        current_x = int(current_info.get("x", self.end_x))

        animate_slide(
            self.frame,
            from_x=current_x,
            to_x=current_x,
            from_y=int(current_info.get("y", self.position_y)),
            to_y=new_y,
            duration=200
        )

        self.position_y = new_y


class ToastManager:
    """
    Manages multiple toast notifications.

    Features:
    - Queues toasts vertically
    - Auto-repositions on dismiss
    - Prevents notification spam
    """

    def __init__(self, parent: tk.Tk):
        self.parent = parent
        self.toasts: List[Toast] = []

    def show(
        self,
        message: str,
        toast_type: str = "info",
        duration: Optional[int] = None
    ):
        """
        Show a toast notification.

        Args:
            message: Notification message
            toast_type: "success", "error", "warning", or "info"
            duration: Custom duration in ms (None = use default for type)

        Example:
            manager.show("Connected!", "success")
        """
        # Calculate position for new toast
        position_y = TOAST_CONFIG["margin_top"]
        for toast in self.toasts:
            toast_height = toast.frame.winfo_height() or 60  # Estimate if not yet rendered
            position_y += toast_height + TOAST_CONFIG["spacing"]

        # Create toast
        toast = Toast(
            self.parent,
            message,
            toast_type,
            duration,
            position_y,
            on_dismiss=self._on_toast_dismissed
        )

        self.toasts.append(toast)

        # Limit total toasts (dismiss oldest if > 5)
        if len(self.toasts) > 5:
            oldest = self.toasts[0]
            oldest.dismiss()

    def show_success(self, message: str, duration: Optional[int] = None):
        """Show success toast (green with checkmark)"""
        self.show(message, "success", duration)

    def show_error(self, message: str, duration: Optional[int] = None):
        """Show error toast (red with X)"""
        self.show(message, "error", duration)

    def show_warning(self, message: str, duration: Optional[int] = None):
        """Show warning toast (yellow with warning sign)"""
        self.show(message, "warning", duration)

    def show_info(self, message: str, duration: Optional[int] = None):
        """Show info toast (blue with info icon)"""
        self.show(message, "info", duration)

    def _on_toast_dismissed(self, dismissed_toast: Toast):
        """Handle toast dismissal - reposition remaining toasts"""
        if dismissed_toast in self.toasts:
            self.toasts.remove(dismissed_toast)

        # Reposition remaining toasts
        position_y = TOAST_CONFIG["margin_top"]
        for toast in self.toasts:
            if toast.position_y != position_y:
                toast.update_position(position_y)
            toast_height = toast.frame.winfo_height() or 60
            position_y += toast_height + TOAST_CONFIG["spacing"]

    def dismiss_all(self):
        """Dismiss all active toasts"""
        for toast in self.toasts[:]:  # Copy list to avoid modification during iteration
            toast.dismiss()

    def get_active_count(self) -> int:
        """Get number of currently active toasts"""
        return len(self.toasts)
