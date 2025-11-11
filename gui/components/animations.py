"""
GUI Animation Utilities - Week 3 Day 5-6

Provides smooth animations for PhoneBoard GUI:
- Button press animations
- Progress bar pulse/transitions
- Fade in/out effects
- Slide animations
- Loading spinners

All animations are configurable and can be disabled for accessibility.

Performance targets:
- All animations < 300ms duration
- No frame drops (60 FPS target)
- Minimal CPU usage
"""

import tkinter as tk
from typing import Callable, Optional, Dict, Any
import math
import time


# Animation configuration
ANIMATION_CONFIG = {
    "enabled": True,  # Master toggle for all animations
    "button_press_duration": 100,  # ms
    "fade_duration": 200,  # ms
    "slide_duration": 250,  # ms
    "pulse_duration": 1000,  # ms (1 second cycle)
    "spinner_speed": 80,  # ms per frame
    "easing": "ease_out_cubic",  # Easing function
}


# Easing functions for smooth animations
def ease_linear(t: float) -> float:
    """Linear easing (no acceleration)"""
    return t


def ease_in_quad(t: float) -> float:
    """Quadratic ease-in (accelerating from zero)"""
    return t * t


def ease_out_quad(t: float) -> float:
    """Quadratic ease-out (decelerating to zero)"""
    return t * (2 - t)


def ease_in_out_quad(t: float) -> float:
    """Quadratic ease-in-out"""
    return 2 * t * t if t < 0.5 else -1 + (4 - 2 * t) * t


def ease_out_cubic(t: float) -> float:
    """Cubic ease-out (smooth deceleration)"""
    return 1 + (t - 1) ** 3


def ease_in_out_cubic(t: float) -> float:
    """Cubic ease-in-out"""
    return 4 * t * t * t if t < 0.5 else 1 + (t - 1) * (2 * (t - 2)) ** 2


def ease_elastic(t: float) -> float:
    """Elastic easing (bouncy effect)"""
    if t == 0 or t == 1:
        return t
    return math.pow(2, -10 * t) * math.sin((t - 0.075) * (2 * math.pi) / 0.3) + 1


# Easing function map
EASING_FUNCTIONS = {
    "linear": ease_linear,
    "ease_in_quad": ease_in_quad,
    "ease_out_quad": ease_out_quad,
    "ease_in_out_quad": ease_in_out_quad,
    "ease_out_cubic": ease_out_cubic,
    "ease_in_out_cubic": ease_in_out_cubic,
    "elastic": ease_elastic,
}


class AnimationManager:
    """
    Manages all animations in the application.

    Provides:
    - Animation state tracking
    - Performance monitoring
    - Global enable/disable toggle
    """

    def __init__(self):
        self.active_animations: Dict[str, Any] = {}
        self.animation_count = 0
        self.enabled = ANIMATION_CONFIG["enabled"]

    def is_enabled(self) -> bool:
        """Check if animations are globally enabled"""
        return self.enabled and ANIMATION_CONFIG["enabled"]

    def set_enabled(self, enabled: bool):
        """Enable or disable all animations"""
        self.enabled = enabled
        ANIMATION_CONFIG["enabled"] = enabled

    def register_animation(self, animation_id: str, animation_data: Any):
        """Register an active animation for tracking"""
        self.active_animations[animation_id] = animation_data
        self.animation_count += 1

    def unregister_animation(self, animation_id: str):
        """Unregister a completed animation"""
        if animation_id in self.active_animations:
            del self.active_animations[animation_id]

    def cancel_all(self):
        """Cancel all active animations"""
        self.active_animations.clear()


# Global animation manager
_animation_manager = AnimationManager()


def get_animation_manager() -> AnimationManager:
    """Get the global animation manager instance"""
    return _animation_manager


# Button press animation
def animate_button_press(
    button: tk.Widget,
    original_bg: str,
    press_bg: str,
    duration: Optional[int] = None
):
    """
    Animate button press with color change.

    Args:
        button: Button widget to animate
        original_bg: Original background color
        press_bg: Pressed state background color
        duration: Animation duration in ms (default from config)

    Example:
        animate_button_press(btn, "#007bff", "#0056b3", 100)
    """
    if not _animation_manager.is_enabled():
        return

    duration = duration or ANIMATION_CONFIG["button_press_duration"]

    # Press down (instant)
    button.config(bg=press_bg)

    # Release back (animated)
    def release():
        button.config(bg=original_bg)

    button.after(duration, release)


# Fade animation
def animate_fade(
    widget: tk.Widget,
    from_alpha: float,
    to_alpha: float,
    duration: Optional[int] = None,
    callback: Optional[Callable] = None
):
    """
    Fade widget in or out (alpha simulation via color lightening).

    Note: Tkinter doesn't support true alpha transparency,
    so we simulate by blending with white/black background.

    Args:
        widget: Widget to fade
        from_alpha: Starting alpha (0.0 to 1.0)
        to_alpha: Ending alpha (0.0 to 1.0)
        duration: Animation duration in ms
        callback: Function to call when animation completes
    """
    if not _animation_manager.is_enabled():
        if callback:
            callback()
        return

    duration = duration or ANIMATION_CONFIG["fade_duration"]
    start_time = time.time()

    def step():
        elapsed = (time.time() - start_time) * 1000  # Convert to ms
        progress = min(1.0, elapsed / duration)

        # Apply easing
        eased = ease_out_cubic(progress)

        # Calculate current alpha
        current_alpha = from_alpha + (to_alpha - from_alpha) * eased

        # Simulate alpha by adjusting widget state
        if current_alpha < 0.1:
            widget.config(state=tk.DISABLED)
        else:
            widget.config(state=tk.NORMAL)

        if progress < 1.0:
            widget.after(16, step)  # ~60 FPS
        else:
            if callback:
                callback()

    step()


# Pulse animation for progress bars
def animate_pulse(
    widget: tk.Widget,
    color1: str,
    color2: str,
    duration: Optional[int] = None,
    continuous: bool = True
) -> Callable:
    """
    Pulse animation between two colors (for "working" state).

    Args:
        widget: Widget to pulse
        color1: First color
        color2: Second color
        duration: Pulse cycle duration in ms
        continuous: If True, pulse continuously until stopped

    Returns:
        Stop function to cancel the animation

    Example:
        stop_fn = animate_pulse(progress_bar, "#007bff", "#0056b3")
        # Later: stop_fn()
    """
    if not _animation_manager.is_enabled():
        return lambda: None

    duration = duration or ANIMATION_CONFIG["pulse_duration"]
    animation_id = f"pulse_{id(widget)}_{time.time()}"
    running = {"value": True}

    def step(forward=True, elapsed=0):
        if not running["value"]:
            _animation_manager.unregister_animation(animation_id)
            return

        # Calculate pulse position (0 to 1)
        progress = (elapsed % duration) / duration

        # Use sine wave for smooth pulse
        pulse_value = (math.sin(progress * 2 * math.pi) + 1) / 2

        # Interpolate colors (simplified - just alternate)
        current_color = color1 if pulse_value > 0.5 else color2

        try:
            widget.config(bg=current_color)
        except tk.TclError:
            # Widget destroyed
            running["value"] = False
            return

        if continuous:
            widget.after(50, lambda: step(forward, elapsed + 50))  # 20 FPS for pulse

    _animation_manager.register_animation(animation_id, {"widget": widget, "running": running})
    step()

    def stop():
        running["value"] = False

    return stop


# Slide animation
def animate_slide(
    widget: tk.Widget,
    from_x: int,
    to_x: int,
    from_y: int,
    to_y: int,
    duration: Optional[int] = None,
    callback: Optional[Callable] = None
):
    """
    Slide widget from one position to another.

    Args:
        widget: Widget to slide
        from_x, from_y: Starting position
        to_x, to_y: Ending position
        duration: Animation duration in ms
        callback: Function to call when animation completes

    Example:
        animate_slide(notification, -300, 10, 10, 10, 250)
    """
    if not _animation_manager.is_enabled():
        widget.place(x=to_x, y=to_y)
        if callback:
            callback()
        return

    duration = duration or ANIMATION_CONFIG["slide_duration"]
    start_time = time.time()

    def step():
        elapsed = (time.time() - start_time) * 1000
        progress = min(1.0, elapsed / duration)

        # Apply easing
        eased = ease_out_cubic(progress)

        # Calculate current position
        current_x = from_x + (to_x - from_x) * eased
        current_y = from_y + (to_y - from_y) * eased

        widget.place(x=current_x, y=current_y)

        if progress < 1.0:
            widget.after(16, step)  # ~60 FPS
        else:
            widget.place(x=to_x, y=to_y)
            if callback:
                callback()

    step()


# Loading spinner
class LoadingSpinner:
    """
    Animated loading spinner widget.

    Example:
        spinner = LoadingSpinner(parent_frame)
        spinner.pack()
        spinner.start()
        # ... do work ...
        spinner.stop()
    """

    def __init__(self, parent: tk.Widget, size: int = 24, color: str = "#007bff"):
        self.parent = parent
        self.size = size
        self.color = color
        self.running = False

        # Create canvas for drawing
        self.canvas = tk.Canvas(
            parent,
            width=size,
            height=size,
            bg=parent.cget("bg"),
            highlightthickness=0
        )

        self.angle = 0

    def start(self):
        """Start spinning animation"""
        if not _animation_manager.is_enabled():
            return

        self.running = True
        self._animate()

    def stop(self):
        """Stop spinning animation"""
        self.running = False
        self.canvas.delete("all")

    def _animate(self):
        """Animation loop"""
        if not self.running:
            return

        # Clear canvas
        self.canvas.delete("all")

        # Draw spinner arc
        margin = 2
        x1, y1 = margin, margin
        x2, y2 = self.size - margin, self.size - margin

        # Draw arc (3/4 circle)
        self.canvas.create_arc(
            x1, y1, x2, y2,
            start=self.angle,
            extent=270,
            outline=self.color,
            width=3,
            style=tk.ARC
        )

        # Rotate
        self.angle = (self.angle + 30) % 360

        # Continue animation
        speed = ANIMATION_CONFIG["spinner_speed"]
        self.canvas.after(speed, self._animate)

    def pack(self, **kwargs):
        """Pack the spinner canvas"""
        self.canvas.pack(**kwargs)

    def grid(self, **kwargs):
        """Grid the spinner canvas"""
        self.canvas.grid(**kwargs)

    def place(self, **kwargs):
        """Place the spinner canvas"""
        self.canvas.place(**kwargs)


# Utility: Success checkmark animation
def animate_success_checkmark(widget: tk.Widget, duration: int = 300):
    """
    Flash success checkmark (✓) on widget.

    Args:
        widget: Widget to show checkmark on
        duration: How long to display checkmark (ms)
    """
    if not _animation_manager.is_enabled():
        return

    original_text = widget.cget("text")
    widget.config(text="✓ " + original_text)

    def restore():
        try:
            widget.config(text=original_text)
        except tk.TclError:
            pass  # Widget destroyed

    widget.after(duration, restore)


# Utility: Error shake animation
def animate_error_shake(widget: tk.Widget, distance: int = 5, duration: int = 400):
    """
    Shake widget to indicate error.

    Args:
        widget: Widget to shake
        distance: Shake distance in pixels
        duration: Total shake duration (ms)
    """
    if not _animation_manager.is_enabled():
        return

    # Get original position
    info = widget.place_info()
    if not info:
        return  # Widget not placed

    original_x = int(info.get("x", 0))
    original_y = int(info.get("y", 0))

    # Shake sequence: right -> left -> center
    steps = [
        (original_x + distance, original_y, duration // 6),
        (original_x - distance, original_y, duration // 6),
        (original_x + distance // 2, original_y, duration // 6),
        (original_x - distance // 2, original_y, duration // 6),
        (original_x, original_y, duration // 3),
    ]

    def perform_step(step_index=0):
        if step_index >= len(steps):
            return

        x, y, delay = steps[step_index]
        widget.place(x=x, y=y)
        widget.after(delay, lambda: perform_step(step_index + 1))

    perform_step()
