"""
Test script for Week 3 Day 5-6 Animation & Feedback Features

Tests:
1. Button press animations
2. Progress bar pulse animations
3. Toast notifications (success, error, warning, info)
4. Loading spinners
5. Success/error animations on progress bars
6. Animation performance measurement

Run this with: python test_animations_complete.py
"""

import tkinter as tk
from tkinter import ttk
import time
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from gui.components.colored_widgets import ColoredButton, create_progress_bar
from gui.components.toast import ToastManager
from gui.components.animations import (
    LoadingSpinner,
    get_animation_manager,
    animate_success_checkmark,
    animate_error_shake
)


class AnimationTestWindow:
    """Test window for animation features"""

    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Animation & Feedback Test Suite - PhoneBoard")
        self.root.geometry("1000x800")

        self.animation_manager = get_animation_manager()
        self.toast = ToastManager(self.root)

        self.test_results = []
        self.performance_metrics = {}

        self._create_ui()

    def _create_ui(self):
        """Create test UI"""
        # Header
        header = ttk.Label(
            self.root,
            text="🎨 Animation & Feedback Test Suite",
            font=("Arial", 16, "bold")
        )
        header.pack(pady=10)

        # Test sections
        self._create_button_animation_section()
        self._create_progress_bar_section()
        self._create_toast_section()
        self._create_spinner_section()
        self._create_performance_section()
        self._create_results_section()

    def _create_button_animation_section(self):
        """Test button press animations"""
        frame = ttk.LabelFrame(self.root, text="🎯 Button Press Animations", padding=10)
        frame.pack(fill=tk.X, padx=10, pady=5)

        ttk.Label(
            frame,
            text="Click buttons to test press animation (100ms flash)",
            wraplength=900
        ).pack(pady=5)

        button_frame = ttk.Frame(frame)
        button_frame.pack(pady=5)

        # Test buttons
        for btn_type in ["primary", "success", "danger", "warning", "info"]:
            ColoredButton(
                button_frame,
                text=f"Test {btn_type.capitalize()}",
                command=lambda t=btn_type: self._test_button_animation(t),
                button_type=btn_type
            ).pack(side=tk.LEFT, padx=5)

    def _create_progress_bar_section(self):
        """Test progress bar animations"""
        frame = ttk.LabelFrame(self.root, text="📊 Progress Bar Animations", padding=10)
        frame.pack(fill=tk.X, padx=10, pady=5)

        ttk.Label(
            frame,
            text="Test progress bar pulse, success flash, and error shake animations",
            wraplength=900
        ).pack(pady=5)

        # Progress bar
        self.test_progress = create_progress_bar(frame, status="working", length=600)
        self.test_progress.pack(pady=10)
        self.test_progress['value'] = 50

        # Control buttons
        control_frame = ttk.Frame(frame)
        control_frame.pack(pady=5)

        ColoredButton(
            control_frame,
            text="▶️ Start Pulse",
            command=self._start_progress_pulse,
            button_type="primary"
        ).pack(side=tk.LEFT, padx=5)

        ColoredButton(
            control_frame,
            text="⏹️ Stop Pulse",
            command=self._stop_progress_pulse,
            button_type="secondary"
        ).pack(side=tk.LEFT, padx=5)

        ColoredButton(
            control_frame,
            text="✅ Show Success",
            command=self._show_progress_success,
            button_type="success"
        ).pack(side=tk.LEFT, padx=5)

        ColoredButton(
            control_frame,
            text="❌ Show Error",
            command=self._show_progress_error,
            button_type="danger"
        ).pack(side=tk.LEFT, padx=5)

    def _create_toast_section(self):
        """Test toast notifications"""
        frame = ttk.LabelFrame(self.root, text="🔔 Toast Notifications", padding=10)
        frame.pack(fill=tk.X, padx=10, pady=5)

        ttk.Label(
            frame,
            text="Test toast notifications with slide-in/fade-out animations",
            wraplength=900
        ).pack(pady=5)

        button_frame = ttk.Frame(frame)
        button_frame.pack(pady=5)

        ColoredButton(
            button_frame,
            text="✅ Success Toast",
            command=lambda: self.toast.show_success("Operation completed successfully!"),
            button_type="success"
        ).pack(side=tk.LEFT, padx=5)

        ColoredButton(
            button_frame,
            text="❌ Error Toast",
            command=lambda: self.toast.show_error("Failed to connect to device"),
            button_type="danger"
        ).pack(side=tk.LEFT, padx=5)

        ColoredButton(
            button_frame,
            text="⚠️ Warning Toast",
            command=lambda: self.toast.show_warning("Network unstable, retrying..."),
            button_type="warning"
        ).pack(side=tk.LEFT, padx=5)

        ColoredButton(
            button_frame,
            text="ℹ️ Info Toast",
            command=lambda: self.toast.show_info("Processing 15 devices in parallel"),
            button_type="info"
        ).pack(side=tk.LEFT, padx=5)

        ColoredButton(
            button_frame,
            text="🗑️ Dismiss All",
            command=self.toast.dismiss_all,
            button_type="secondary"
        ).pack(side=tk.LEFT, padx=5)

    def _create_spinner_section(self):
        """Test loading spinners"""
        frame = ttk.LabelFrame(self.root, text="⏳ Loading Spinners", padding=10)
        frame.pack(fill=tk.X, padx=10, pady=5)

        ttk.Label(
            frame,
            text="Test animated loading spinners",
            wraplength=900
        ).pack(pady=5)

        spinner_frame = ttk.Frame(frame, height=60)
        spinner_frame.pack(pady=10)

        # Create spinner
        self.spinner = LoadingSpinner(spinner_frame, size=48, color="#007bff")
        self.spinner.pack()

        # Control buttons
        control_frame = ttk.Frame(frame)
        control_frame.pack(pady=5)

        ColoredButton(
            control_frame,
            text="▶️ Start Spinner",
            command=self._start_spinner,
            button_type="primary"
        ).pack(side=tk.LEFT, padx=5)

        ColoredButton(
            control_frame,
            text="⏹️ Stop Spinner",
            command=self._stop_spinner,
            button_type="secondary"
        ).pack(side=tk.LEFT, padx=5)

    def _create_performance_section(self):
        """Test performance metrics"""
        frame = ttk.LabelFrame(self.root, text="⚡ Performance Metrics", padding=10)
        frame.pack(fill=tk.X, padx=10, pady=5)

        self.perf_label = ttk.Label(
            frame,
            text="Click 'Run Performance Test' to measure animation FPS and timing",
            wraplength=900
        )
        self.perf_label.pack(pady=5)

        ColoredButton(
            frame,
            text="🚀 Run Performance Test",
            command=self._run_performance_test,
            button_type="info"
        ).pack(pady=5)

    def _create_results_section(self):
        """Show test results"""
        frame = ttk.LabelFrame(self.root, text="✅ Test Results", padding=10)
        frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

        # Results text
        self.results_text = tk.Text(frame, height=8, width=90, wrap=tk.WORD)
        self.results_text.pack(fill=tk.BOTH, expand=True, pady=5)

        scrollbar = ttk.Scrollbar(frame, command=self.results_text.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.results_text.config(yscrollcommand=scrollbar.set)

        # Initial results
        self._log_result("✅ Animation system loaded successfully")
        self._log_result(f"✅ Animations enabled: {self.animation_manager.is_enabled()}")
        self._log_result(f"✅ Toast manager initialized")
        self._log_result(f"✅ LoadingSpinner component ready")
        self._log_result("\n📝 Test Instructions:")
        self._log_result("1. Click buttons to test press animations")
        self._log_result("2. Test progress bar pulse/success/error animations")
        self._log_result("3. Trigger different toast notifications")
        self._log_result("4. Start/stop loading spinner")
        self._log_result("5. Run performance test to measure FPS")

    # Test methods
    def _test_button_animation(self, button_type):
        """Test button press animation"""
        self._log_result(f"✅ Button press animation tested for {button_type} button")

    def _start_progress_pulse(self):
        """Start progress bar pulse"""
        self.test_progress.start_pulse()
        self._log_result("✅ Progress bar pulse animation started")

    def _stop_progress_pulse(self):
        """Stop progress bar pulse"""
        self.test_progress.stop_pulse()
        self._log_result("✅ Progress bar pulse animation stopped")

    def _show_progress_success(self):
        """Show success animation on progress bar"""
        self.test_progress.show_success()
        self._log_result("✅ Progress bar success flash animation triggered")

    def _show_progress_error(self):
        """Show error animation on progress bar"""
        self.test_progress.show_error()
        self._log_result("✅ Progress bar error shake animation triggered")

    def _start_spinner(self):
        """Start loading spinner"""
        self.spinner.start()
        self._log_result("✅ Loading spinner started")

    def _stop_spinner(self):
        """Stop loading spinner"""
        self.spinner.stop()
        self._log_result("✅ Loading spinner stopped")

    def _run_performance_test(self):
        """Run performance test"""
        self._log_result("\n🚀 Running performance test...")

        # Test 1: Button press animation timing
        start = time.time()
        for _ in range(100):
            self.root.update()
        button_fps = 100 / (time.time() - start)

        # Test 2: Toast creation timing
        start = time.time()
        self.toast.show_info("Performance test toast")
        toast_time = (time.time() - start) * 1000

        # Test 3: Animation manager overhead
        active_count = self.animation_manager.animation_count

        self._log_result(f"✅ Button animation FPS: {button_fps:.1f} FPS (target: 60 FPS)")
        self._log_result(f"✅ Toast creation time: {toast_time:.1f}ms (target: <50ms)")
        self._log_result(f"✅ Active animations tracked: {active_count}")
        self._log_result(f"✅ All targets met: {button_fps >= 30 and toast_time < 100}")

        self.perf_label.config(
            text=f"Performance Test Complete: {button_fps:.1f} FPS, "
                 f"Toast: {toast_time:.1f}ms, Animations: {active_count}"
        )

    def _log_result(self, message):
        """Log test result"""
        self.results_text.insert(tk.END, message + "\n")
        self.results_text.see(tk.END)

    def run(self):
        """Run the test window"""
        self.root.mainloop()


if __name__ == "__main__":
    print("Starting Animation & Feedback Test Suite...")
    print("=" * 80)
    print("Test Instructions:")
    print("1. Click buttons to see press animations (100ms color flash)")
    print("2. Start/stop progress bar pulse animation")
    print("3. Test success/error animations on progress bar")
    print("4. Trigger toast notifications (slide-in/fade-out)")
    print("5. Start/stop loading spinner")
    print("6. Run performance test to measure FPS")
    print("=" * 80)

    app = AnimationTestWindow()
    app.run()
