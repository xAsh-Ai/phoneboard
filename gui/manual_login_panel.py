"""
Manual Google Login Panel for PhoneBoard

Provides a GUI for manual Google account login with browser integration,
session saving, and comprehensive device management.

Features:
- Device selection from connected ADB devices
- Embedded browser preview (Playwright CDP)
- Manual login workflow with auto-detection
- Session management (save, load, verify, clear)
- Real-time logging with color-coded messages
- Non-blocking async operations with QThread

Author: PhoneBoard Team
Created: 2025-11-06
"""

from __future__ import annotations

import asyncio
import logging
import subprocess
import time
from datetime import datetime
from pathlib import Path
from typing import Optional, List, Dict

from PyQt5.QtCore import (
    Qt, QThread, pyqtSignal, pyqtSlot, QTimer
)
from PyQt5.QtGui import QTextCursor, QColor, QFont
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QComboBox,
    QLineEdit, QPushButton, QTextEdit, QGroupBox, QMessageBox,
    QProgressBar, QFrame
)

from src.youtube.session_manager import SessionManager


# ============================================================================
# LOGGING CONFIGURATION
# ============================================================================

logger = logging.getLogger(__name__)


# ============================================================================
# COLOR CONSTANTS (matching gui/constants.py)
# ============================================================================

LOG_COLORS = {
    "info": "#2196F3",      # Blue
    "success": "#4CAF50",   # Green
    "warning": "#FF9800",   # Orange
    "error": "#F44336",     # Red
    "default": "#FFFFFF"    # White
}

STATUS_COLORS = {
    "ready": "#4CAF50",
    "working": "#FF9800",
    "error": "#F44336",
    "complete": "#4CAF50"
}


# ============================================================================
# WORKER THREADS
# ============================================================================

class DeviceScanWorker(QThread):
    """Background thread for scanning ADB devices"""

    devices_found = pyqtSignal(list)  # List[str] - device IDs
    error_occurred = pyqtSignal(str)  # Error message

    def run(self):
        """Execute device scan"""
        try:
            result = subprocess.run(
                ["adb", "devices"],
                capture_output=True,
                text=True,
                timeout=5
            )

            # Parse ADB output
            lines = result.stdout.strip().split('\n')[1:]  # Skip header
            devices = [
                line.split()[0]
                for line in lines
                if line.strip() and '\tdevice' in line
            ]

            self.devices_found.emit(devices)

        except subprocess.TimeoutExpired:
            self.error_occurred.emit("ADB command timed out")
        except FileNotFoundError:
            self.error_occurred.emit("ADB not found in PATH")
        except Exception as e:
            self.error_occurred.emit(f"Device scan failed: {e}")


class BrowserLoginWorker(QThread):
    """Background thread for browser-based manual login"""

    log_message = pyqtSignal(str, str)  # (message, level)
    login_started = pyqtSignal()
    login_completed = pyqtSignal(bool)  # Success flag
    cookies_captured = pyqtSignal(list)  # List[Dict] - cookies
    status_changed = pyqtSignal(str)  # Status text

    def __init__(self, device_id: str, email: str):
        super().__init__()
        self.device_id = device_id
        self.email = email
        self._stop_flag = False

    def stop(self):
        """Request worker to stop"""
        self._stop_flag = True

    def run(self):
        """Execute manual login workflow"""
        try:
            asyncio.run(self._async_login_flow())
        except Exception as e:
            logger.exception("Login worker failed")
            self.log_message.emit(f"Fatal error: {e}", "error")
            self.login_completed.emit(False)

    async def _async_login_flow(self):
        """Async login workflow with Playwright"""
        from playwright.async_api import async_playwright

        self.login_started.emit()
        self.log_message.emit(f"Starting login for {self.email}", "info")
        self.status_changed.emit("Opening Chrome browser...")

        try:
            async with async_playwright() as p:
                # Launch browser with CDP
                self.log_message.emit("Launching Chrome browser...", "info")
                browser = await p.chromium.launch(
                    headless=False,
                    args=[
                        '--disable-blink-features=AutomationControlled',
                        '--start-maximized'
                    ]
                )

                # Create context
                context = await browser.new_context(
                    viewport=None,
                    user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
                )

                # Create page
                page = await context.new_page()

                # Navigate to Google login
                self.status_changed.emit("Navigating to Google login...")
                self.log_message.emit("Opening Google login page", "info")
                await page.goto('https://accounts.google.com/signin', wait_until='domcontentloaded')

                # Show instructions
                self.status_changed.emit("Please login manually...")
                self.log_message.emit(
                    f"INSTRUCTIONS: Please login with {self.email} in the browser window",
                    "warning"
                )
                self.log_message.emit(
                    "Waiting for login completion (will auto-detect)...",
                    "info"
                )

                # Wait for login completion (check every 2 seconds)
                login_success = False
                max_wait_time = 300  # 5 minutes
                elapsed = 0

                while elapsed < max_wait_time and not self._stop_flag:
                    await asyncio.sleep(2)
                    elapsed += 2

                    # Check if login completed
                    current_url = page.url

                    # Detection criteria
                    if any([
                        'myaccount.google.com' in current_url,
                        'youtube.com' in current_url and 'youtube.com/account' in current_url,
                        await self._check_login_indicators(page)
                    ]):
                        login_success = True
                        break

                if self._stop_flag:
                    self.log_message.emit("Login cancelled by user", "warning")
                    self.login_completed.emit(False)
                    await browser.close()
                    return

                if not login_success:
                    self.log_message.emit("Login timeout - no completion detected", "error")
                    self.login_completed.emit(False)
                    await browser.close()
                    return

                # Login detected
                self.status_changed.emit("Login detected! Capturing session...")
                self.log_message.emit("Login completed successfully", "success")

                # Wait for cookies to be set
                await asyncio.sleep(2)

                # Capture cookies
                cookies = await context.cookies()
                self.log_message.emit(f"Captured {len(cookies)} cookies", "success")
                self.cookies_captured.emit(cookies)

                # Close browser
                self.status_changed.emit("Cleaning up...")
                await browser.close()

                self.login_completed.emit(True)
                self.status_changed.emit("Complete")

        except Exception as e:
            logger.exception("Browser login failed")
            self.log_message.emit(f"Browser error: {e}", "error")
            self.status_changed.emit("Error")
            self.login_completed.emit(False)

    async def _check_login_indicators(self, page) -> bool:
        """Check for login completion indicators on page"""
        try:
            # Check for profile icon (YouTube)
            profile_icon = await page.query_selector('[aria-label*="profile" i], [aria-label*="account" i]')
            if profile_icon:
                return True

            # Check for account button
            account_btn = await page.query_selector('button[aria-label*="Google Account" i]')
            if account_btn:
                return True

            # Check page title
            title = await page.title()
            if any(keyword in title.lower() for keyword in ['home', 'youtube', 'my account']):
                return True

            return False

        except Exception:
            return False


class SessionVerificationWorker(QThread):
    """Background thread for verifying saved sessions"""

    log_message = pyqtSignal(str, str)  # (message, level)
    verification_complete = pyqtSignal(bool)  # Is valid

    def __init__(self, device_id: str, session_manager: SessionManager):
        super().__init__()
        self.device_id = device_id
        self.session_manager = session_manager

    def run(self):
        """Execute session verification"""
        try:
            asyncio.run(self._async_verify())
        except Exception as e:
            logger.exception("Verification failed")
            self.log_message.emit(f"Verification error: {e}", "error")
            self.verification_complete.emit(False)

    async def _async_verify(self):
        """Async session verification with Playwright"""
        from playwright.async_api import async_playwright

        self.log_message.emit("Loading saved session...", "info")

        # Load cookies
        cookies = self.session_manager.load_session(self.device_id)
        if not cookies:
            self.log_message.emit("No saved session found", "error")
            self.verification_complete.emit(False)
            return

        self.log_message.emit(f"Loaded {len(cookies)} cookies", "info")

        try:
            async with async_playwright() as p:
                # Launch browser
                browser = await p.chromium.launch(headless=True)
                context = await browser.new_context()

                # Add cookies
                await context.add_cookies(cookies)

                # Navigate to YouTube
                page = await context.new_page()
                self.log_message.emit("Testing session on YouTube...", "info")
                await page.goto('https://www.youtube.com', wait_until='domcontentloaded')

                # Wait for page to load
                await asyncio.sleep(3)

                # Check if logged in
                logged_in = await self._check_login_status(page)

                await browser.close()

                if logged_in:
                    self.log_message.emit("Session is valid", "success")
                    self.verification_complete.emit(True)
                else:
                    self.log_message.emit("Session expired or invalid", "error")
                    self.verification_complete.emit(False)

        except Exception as e:
            logger.exception("Session verification failed")
            self.log_message.emit(f"Verification error: {e}", "error")
            self.verification_complete.emit(False)

    async def _check_login_status(self, page) -> bool:
        """Check if user is logged in on page"""
        try:
            # Look for profile icon
            profile_icon = await page.query_selector('#avatar-btn, ytd-topbar-menu-button-renderer')
            if profile_icon:
                return True

            # Check URL (shouldn't redirect to login)
            if 'accounts.google.com' in page.url:
                return False

            return False

        except Exception:
            return False


# ============================================================================
# MAIN PANEL
# ============================================================================

class ManualLoginPanel(QWidget):
    """Manual Google Login Panel with browser integration"""

    def __init__(self, parent=None):
        """
        Initialize manual login panel

        Args:
            parent: Parent widget (optional)
        """
        super().__init__(parent)

        # Session manager
        self.session_manager = SessionManager(sessions_dir="sessions")

        # Worker threads
        self.scan_worker: Optional[DeviceScanWorker] = None
        self.login_worker: Optional[BrowserLoginWorker] = None
        self.verify_worker: Optional[SessionVerificationWorker] = None

        # Current state
        self.current_device_id: Optional[str] = None
        self.current_cookies: Optional[List[Dict]] = None

        # Setup UI
        self.setup_ui()

        # Auto-refresh device list every 5 seconds
        self.device_refresh_timer = QTimer(self)
        self.device_refresh_timer.timeout.connect(self.refresh_device_list)
        self.device_refresh_timer.start(5000)  # 5 seconds

        # Initial device scan
        self.refresh_device_list()

        logger.info("ManualLoginPanel initialized")

    def setup_ui(self):
        """Create all UI components"""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(10)

        # Title
        title_label = QLabel("Manual Google Login Panel")
        title_label.setStyleSheet("font-size: 16px; font-weight: bold; color: #2196F3;")
        layout.addWidget(title_label)

        # Device selection section
        device_group = self._create_device_section()
        layout.addWidget(device_group)

        # Account email input
        email_group = self._create_email_section()
        layout.addWidget(email_group)

        # Browser preview section (placeholder)
        browser_group = self._create_browser_section()
        layout.addWidget(browser_group)

        # Status display
        status_group = self._create_status_section()
        layout.addWidget(status_group)

        # Action buttons
        button_layout = self._create_button_section()
        layout.addLayout(button_layout)

        # Log output
        log_group = self._create_log_section()
        layout.addWidget(log_group, stretch=1)

    def _create_device_section(self) -> QGroupBox:
        """Create device selection section"""
        group = QGroupBox("Device Selection")
        layout = QVBoxLayout(group)

        # Device dropdown
        device_layout = QHBoxLayout()
        device_layout.addWidget(QLabel("Device:"))

        self.device_combo = QComboBox()
        self.device_combo.setMinimumWidth(300)
        self.device_combo.currentTextChanged.connect(self.on_device_selected)
        device_layout.addWidget(self.device_combo, stretch=1)

        self.refresh_btn = QPushButton("Refresh")
        self.refresh_btn.clicked.connect(self.refresh_device_list)
        device_layout.addWidget(self.refresh_btn)

        layout.addLayout(device_layout)

        # Device status label
        self.device_status_label = QLabel("No device selected")
        self.device_status_label.setStyleSheet("color: #6c757d; font-style: italic;")
        layout.addWidget(self.device_status_label)

        return group

    def _create_email_section(self) -> QGroupBox:
        """Create account email input section"""
        group = QGroupBox("Account Information")
        layout = QHBoxLayout(group)

        layout.addWidget(QLabel("Email:"))

        self.email_input = QLineEdit()
        self.email_input.setPlaceholderText("example@gmail.com")
        self.email_input.setMinimumWidth(300)
        layout.addWidget(self.email_input, stretch=1)

        return group

    def _create_browser_section(self) -> QGroupBox:
        """Create browser preview section"""
        group = QGroupBox("Browser Preview")
        layout = QVBoxLayout(group)

        # Instructions label
        self.browser_instructions = QLabel(
            "Click 'Start Login' to open Chrome browser.\n"
            "You will manually login to Google in the browser window.\n"
            "The system will auto-detect when login is complete."
        )
        self.browser_instructions.setStyleSheet("color: #6c757d; padding: 10px;")
        self.browser_instructions.setWordWrap(True)
        layout.addWidget(self.browser_instructions)

        # Placeholder for future embedded browser
        browser_placeholder = QFrame()
        browser_placeholder.setFrameShape(QFrame.Box)
        browser_placeholder.setMinimumHeight(200)
        browser_placeholder.setStyleSheet("background-color: #2b2b2b; border: 1px solid #444;")
        layout.addWidget(browser_placeholder)

        browser_label = QLabel("Browser window will open externally")
        browser_label.setAlignment(Qt.AlignCenter)
        browser_label.setStyleSheet("color: #888; background: transparent;")

        browser_layout = QVBoxLayout(browser_placeholder)
        browser_layout.addWidget(browser_label)

        return group

    def _create_status_section(self) -> QGroupBox:
        """Create status display section"""
        group = QGroupBox("Status")
        layout = QVBoxLayout(group)

        # Status label
        self.status_label = QLabel("Ready")
        self.status_label.setStyleSheet(f"color: {STATUS_COLORS['ready']}; font-weight: bold; font-size: 12px;")
        layout.addWidget(self.status_label)

        # Progress bar (hidden by default)
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 0)  # Indeterminate
        self.progress_bar.hide()
        layout.addWidget(self.progress_bar)

        return group

    def _create_button_section(self) -> QHBoxLayout:
        """Create action buttons section"""
        layout = QHBoxLayout()

        # Start Login
        self.start_btn = QPushButton("Start Login")
        self.start_btn.setStyleSheet("""
            QPushButton {
                background-color: #0056b3;
                color: white;
                padding: 8px 16px;
                font-weight: bold;
                border: none;
                border-radius: 4px;
            }
            QPushButton:hover {
                background-color: #004085;
            }
            QPushButton:disabled {
                background-color: #6c757d;
            }
        """)
        self.start_btn.clicked.connect(self.start_login_flow)
        layout.addWidget(self.start_btn)

        # Clear Session
        self.clear_btn = QPushButton("Clear Session")
        self.clear_btn.setStyleSheet("""
            QPushButton {
                background-color: #dc3545;
                color: white;
                padding: 8px 16px;
                border: none;
                border-radius: 4px;
            }
            QPushButton:hover {
                background-color: #c82333;
            }
        """)
        self.clear_btn.clicked.connect(self.clear_session)
        layout.addWidget(self.clear_btn)

        # Verify Session
        self.verify_btn = QPushButton("Verify")
        self.verify_btn.setStyleSheet("""
            QPushButton {
                background-color: #117a8b;
                color: white;
                padding: 8px 16px;
                border: none;
                border-radius: 4px;
            }
            QPushButton:hover {
                background-color: #0e6674;
            }
        """)
        self.verify_btn.clicked.connect(self.verify_saved_session)
        layout.addWidget(self.verify_btn)

        layout.addStretch()

        # Save Session
        self.save_btn = QPushButton("Save Session")
        self.save_btn.setEnabled(False)
        self.save_btn.setStyleSheet("""
            QPushButton {
                background-color: #218838;
                color: white;
                padding: 8px 16px;
                border: none;
                border-radius: 4px;
            }
            QPushButton:hover {
                background-color: #1e7e34;
            }
            QPushButton:disabled {
                background-color: #6c757d;
            }
        """)
        self.save_btn.clicked.connect(self.save_current_session)
        layout.addWidget(self.save_btn)

        # Cancel
        self.cancel_btn = QPushButton("Cancel")
        self.cancel_btn.setEnabled(False)
        self.cancel_btn.clicked.connect(self.cancel_login)
        layout.addWidget(self.cancel_btn)

        return layout

    def _create_log_section(self) -> QGroupBox:
        """Create log output section"""
        group = QGroupBox("Log Output")
        layout = QVBoxLayout(group)

        # Log display
        self.log_display = QTextEdit()
        self.log_display.setReadOnly(True)
        self.log_display.setMinimumHeight(200)
        self.log_display.setStyleSheet("""
            QTextEdit {
                background-color: #1e1e1e;
                color: #ffffff;
                font-family: 'Consolas', 'Courier New', monospace;
                font-size: 10px;
                border: 1px solid #444;
                padding: 5px;
            }
        """)
        layout.addWidget(self.log_display)

        return group

    # ========================================================================
    # DEVICE MANAGEMENT
    # ========================================================================

    @pyqtSlot()
    def refresh_device_list(self):
        """Refresh list of connected ADB devices"""
        if self.scan_worker and self.scan_worker.isRunning():
            return  # Already scanning

        self.scan_worker = DeviceScanWorker()
        self.scan_worker.devices_found.connect(self.on_devices_found)
        self.scan_worker.error_occurred.connect(self.on_scan_error)
        self.scan_worker.start()

    @pyqtSlot(list)
    def on_devices_found(self, devices: List[str]):
        """Handle discovered devices"""
        current_selection = self.device_combo.currentText()

        self.device_combo.clear()

        if not devices:
            self.device_combo.addItem("No devices found")
            self.log_message("No ADB devices detected", "warning")
        else:
            for device_id in devices:
                self.device_combo.addItem(device_id)

            # Restore previous selection if still available
            if current_selection in devices:
                self.device_combo.setCurrentText(current_selection)

            self.log_message(f"Found {len(devices)} device(s)", "info")

    @pyqtSlot(str)
    def on_scan_error(self, error_msg: str):
        """Handle device scan errors"""
        self.device_combo.clear()
        self.device_combo.addItem("Error scanning devices")
        self.log_message(f"Device scan error: {error_msg}", "error")

    @pyqtSlot(str)
    def on_device_selected(self, device_id: str):
        """Handle device selection"""
        if not device_id or device_id in ["No devices found", "Error scanning devices"]:
            self.current_device_id = None
            self.device_status_label.setText("No device selected")
            self.device_status_label.setStyleSheet("color: #6c757d; font-style: italic;")
            return

        self.current_device_id = device_id

        # Check for saved session
        has_session = self.session_manager.validate_session(device_id)

        if has_session:
            metadata = self.session_manager.get_session_metadata(device_id)
            saved_at = metadata.get('modified_at', 'unknown') if metadata else 'unknown'
            self.device_status_label.setText(f"Connected - Has saved session (from {saved_at})")
            self.device_status_label.setStyleSheet("color: #28a745; font-weight: bold;")
            self.log_message(f"Device {device_id} has saved session", "success")
        else:
            self.device_status_label.setText(f"Connected - No saved session")
            self.device_status_label.setStyleSheet("color: #ffc107;")
            self.log_message(f"Device {device_id} selected (no saved session)", "info")

    # ========================================================================
    # LOGIN WORKFLOW
    # ========================================================================

    @pyqtSlot()
    def start_login_flow(self):
        """Start manual login workflow"""
        # Validation
        if not self.current_device_id:
            QMessageBox.warning(self, "No Device", "Please select a device first.")
            return

        email = self.email_input.text().strip()
        if not email:
            QMessageBox.warning(self, "No Email", "Please enter an email address.")
            return

        # Disable controls
        self._set_controls_enabled(False)
        self.progress_bar.show()

        # Start login worker
        self.login_worker = BrowserLoginWorker(self.current_device_id, email)
        self.login_worker.log_message.connect(self.log_message)
        self.login_worker.login_started.connect(self.on_login_started)
        self.login_worker.login_completed.connect(self.on_login_completed)
        self.login_worker.cookies_captured.connect(self.on_cookies_captured)
        self.login_worker.status_changed.connect(self.update_status)
        self.login_worker.start()

    @pyqtSlot()
    def on_login_started(self):
        """Handle login start"""
        self.log_message("Login workflow started", "info")
        self.update_status("Logging in...")

    @pyqtSlot(bool)
    def on_login_completed(self, success: bool):
        """Handle login completion"""
        self.progress_bar.hide()
        self._set_controls_enabled(True)

        if success:
            self.log_message("Login workflow completed successfully", "success")
            self.update_status("Complete")
            self.save_btn.setEnabled(True)  # Enable save button
        else:
            self.log_message("Login workflow failed or cancelled", "error")
            self.update_status("Ready")

    @pyqtSlot(list)
    def on_cookies_captured(self, cookies: List[Dict]):
        """Handle captured cookies"""
        self.current_cookies = cookies
        self.log_message(f"Cookies captured: {len(cookies)} items", "success")

    @pyqtSlot()
    def cancel_login(self):
        """Cancel ongoing login"""
        if self.login_worker and self.login_worker.isRunning():
            self.login_worker.stop()
            self.log_message("Login cancelled", "warning")
            self.update_status("Cancelled")

    # ========================================================================
    # SESSION MANAGEMENT
    # ========================================================================

    @pyqtSlot()
    def save_current_session(self):
        """Save logged-in session cookies"""
        if not self.current_device_id:
            QMessageBox.warning(self, "No Device", "Please select a device first.")
            return

        if not self.current_cookies:
            QMessageBox.warning(self, "No Cookies", "No session cookies available to save.")
            return

        # Save to SessionManager
        success = self.session_manager.save_session(
            self.current_device_id,
            self.current_cookies
        )

        if success:
            self.log_message(
                f"Session saved for device {self.current_device_id} ({len(self.current_cookies)} cookies)",
                "success"
            )
            QMessageBox.information(self, "Success", "Session saved successfully!")

            # Update device status
            self.on_device_selected(self.current_device_id)

            # Disable save button (already saved)
            self.save_btn.setEnabled(False)
        else:
            self.log_message("Failed to save session", "error")
            QMessageBox.critical(self, "Error", "Failed to save session. Check logs for details.")

    @pyqtSlot()
    def clear_session(self):
        """Delete stored session for current device"""
        if not self.current_device_id:
            QMessageBox.warning(self, "No Device", "Please select a device first.")
            return

        # Confirm deletion
        reply = QMessageBox.question(
            self,
            "Clear Session",
            f"Delete saved session for device {self.current_device_id}?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )

        if reply == QMessageBox.Yes:
            success = self.session_manager.delete_session(self.current_device_id)

            if success:
                self.log_message(f"Session deleted for device {self.current_device_id}", "success")
                QMessageBox.information(self, "Success", "Session deleted successfully!")

                # Update device status
                self.on_device_selected(self.current_device_id)
            else:
                self.log_message("Failed to delete session (may not exist)", "warning")
                QMessageBox.warning(self, "Warning", "Session not found or already deleted.")

    @pyqtSlot()
    def verify_saved_session(self):
        """Test if saved session is valid"""
        if not self.current_device_id:
            QMessageBox.warning(self, "No Device", "Please select a device first.")
            return

        # Check if session exists
        if not self.session_manager.validate_session(self.current_device_id):
            QMessageBox.warning(self, "No Session", "No saved session found for this device.")
            return

        # Disable controls
        self._set_controls_enabled(False)
        self.progress_bar.show()
        self.update_status("Verifying session...")

        # Start verification worker
        self.verify_worker = SessionVerificationWorker(
            self.current_device_id,
            self.session_manager
        )
        self.verify_worker.log_message.connect(self.log_message)
        self.verify_worker.verification_complete.connect(self.on_verification_complete)
        self.verify_worker.start()

    @pyqtSlot(bool)
    def on_verification_complete(self, is_valid: bool):
        """Handle verification result"""
        self.progress_bar.hide()
        self._set_controls_enabled(True)

        if is_valid:
            self.update_status("Session valid")
            QMessageBox.information(self, "Success", "Saved session is valid!")
        else:
            self.update_status("Session invalid")
            QMessageBox.warning(
                self,
                "Invalid Session",
                "Saved session is expired or invalid. Please login again."
            )

    # ========================================================================
    # UI UTILITIES
    # ========================================================================

    @pyqtSlot(str, str)
    def log_message(self, message: str, level: str = "info"):
        """Add timestamped message to log display"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        color = LOG_COLORS.get(level, LOG_COLORS["default"])

        # Format HTML
        html_message = (
            f'<span style="color: #888;">{timestamp}</span> - '
            f'<span style="color: {color}; font-weight: bold;">[{level.upper()}]</span> '
            f'<span style="color: {color};">{message}</span>'
        )

        # Append to log
        self.log_display.append(html_message)

        # Scroll to bottom
        cursor = self.log_display.textCursor()
        cursor.movePosition(QTextCursor.End)
        self.log_display.setTextCursor(cursor)

    @pyqtSlot(str)
    def update_status(self, status_text: str):
        """Update status label"""
        self.status_label.setText(status_text)

        # Color based on status
        if status_text in ["Ready", "Complete"]:
            color = STATUS_COLORS["ready"]
        elif "error" in status_text.lower() or "fail" in status_text.lower():
            color = STATUS_COLORS["error"]
        elif "ing" in status_text.lower() or "wait" in status_text.lower():
            color = STATUS_COLORS["working"]
        else:
            color = STATUS_COLORS["ready"]

        self.status_label.setStyleSheet(f"color: {color}; font-weight: bold; font-size: 12px;")

    def _set_controls_enabled(self, enabled: bool):
        """Enable/disable all control buttons"""
        self.start_btn.setEnabled(enabled)
        self.clear_btn.setEnabled(enabled)
        self.verify_btn.setEnabled(enabled)
        self.device_combo.setEnabled(enabled)
        self.email_input.setEnabled(enabled)
        self.refresh_btn.setEnabled(enabled)

        # Cancel button inverse logic
        self.cancel_btn.setEnabled(not enabled)

    # ========================================================================
    # CLEANUP
    # ========================================================================

    def closeEvent(self, event):
        """Handle widget close event"""
        # Stop timers
        self.device_refresh_timer.stop()

        # Stop all workers
        if self.login_worker and self.login_worker.isRunning():
            self.login_worker.stop()
            self.login_worker.wait(2000)  # Wait up to 2 seconds

        if self.verify_worker and self.verify_worker.isRunning():
            self.verify_worker.wait(2000)

        if self.scan_worker and self.scan_worker.isRunning():
            self.scan_worker.wait(1000)

        event.accept()


# ============================================================================
# STANDALONE TESTING
# ============================================================================

if __name__ == "__main__":
    import sys
    from PyQt5.QtWidgets import QApplication

    # Configure logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

    app = QApplication(sys.argv)

    # Create and show panel
    panel = ManualLoginPanel()
    panel.setWindowTitle("Manual Login Panel - Testing")
    panel.resize(900, 700)
    panel.show()

    sys.exit(app.exec_())
