"""
GUI Constants - Standardized Emoji, Colors, and Visual Elements

This module provides centralized constants for consistent visual design across
the PhoneBoard GUI application.

Week 2 Day 9-10: Visual Polish & Standardization
Created: 2025-11-04
"""

# ============================================================================
# EMOJI CONSTANTS
# ============================================================================

# Status Indicators
STATUS_EMOJIS = {
    "success": "✅",      # Successful completion
    "error": "❌",        # Error occurred
    "warning": "⚠️",     # Warning message
    "info": "ℹ️",        # Informational message
    "critical": "🚨",    # Critical error (requires immediate attention)
    "working": "⚙️",     # In progress / working
    "pending": "⏳",     # Waiting / pending
    "completed": "✅",   # Alias for success
    "failed": "❌",      # Alias for error
}

# Action Buttons
ACTION_EMOJIS = {
    "start": "▶️",       # Start/play action
    "pause": "⏸️",       # Pause action
    "stop": "⏹️",        # Stop action
    "refresh": "🔄",     # Refresh/reload
    "edit": "✏️",        # Edit action
    "delete": "🗑️",      # Delete/remove
    "save": "💾",        # Save data
    "search": "🔍",      # Search/find
    "settings": "⚙️",    # Settings/configuration
    "add": "➕",         # Add new item
    "remove": "➖",      # Remove item
    "upload": "📤",      # Upload data
    "download": "📥",    # Download data
    "export": "📊",      # Export report
    "import": "📁",      # Import data
    "copy": "📋",        # Copy to clipboard
    "task": "📋",        # Task management
    "run": "▶️",         # Run/execute (alias for start)
    "check": "✅",       # Check/verify
    "view": "👁️",        # View/preview
    "progress": "📊",    # Progress/statistics
}

# Device Management
DEVICE_EMOJIS = {
    "device": "📱",         # Phone/device
    "network": "🌐",        # Network/internet
    "vpn": "🌐",           # VPN connection (alias)
    "connected": "🔗",      # Connected status
    "disconnected": "🔌",   # Disconnected status
    "battery": "🔋",        # Battery status
    "screen": "📱",         # Screen/display (alias)
    "wifi": "📶",          # WiFi signal
}

# Task & Recovery Management
TASK_EMOJIS = {
    "queue": "📋",          # Task queue
    "deploy": "🚀",         # Deployment action
    "fast": "⚡",           # Fast mode
    "emergency": "🆘",      # Emergency/SOS mode
    "complete": "✅",       # Task complete (alias)
    "retry": "🔄",          # Retry action (alias)
    "upgrade": "↗️",        # Upgrade/next level
}

# Navigation & Control
NAV_EMOJIS = {
    "next": "▶️",           # Next item (alias)
    "previous": "◀️",       # Previous item
    "up": "⬆️",            # Move up
    "down": "⬇️",          # Move down
    "back": "⬅️",          # Go back
    "forward": "➡️",       # Go forward
    "upgrade": "↗️",       # Level up
    "downgrade": "↘️",     # Level down
}

# Special States & Modes
SPECIAL_EMOJIS = {
    "recommended": "✅",    # Recommended option
    "experimental": "⚡",   # Experimental feature
    "disabled": "🚫",      # Disabled/unavailable
    "locked": "🔒",        # Locked/secure
    "unlocked": "🔓",      # Unlocked
    "help": "❓",          # Help/question
    "notification": "🔔",  # Notification
    "alert": "🔔",         # Alert (alias)
}

# ============================================================================
# COLOR CONSTANTS
# ============================================================================

# Status Colors (Bootstrap-inspired)
STATUS_COLORS = {
    "success": "#28a745",      # Green - success operations
    "error": "#dc3545",        # Red - errors and failures
    "warning": "#ffc107",      # Amber/Yellow - warnings
    "info": "#007bff",         # Blue - informational
    "critical": "#dc3545",     # Red - critical errors (same as error)
    "working": "#6c757d",      # Gray - in-progress
    "pending": "#ffc107",      # Amber - pending (same as warning)
    "light": "#f8f9fa",        # Light gray - backgrounds
    "dark": "#343a40",         # Dark gray - text
}

# Text Colors
TEXT_COLORS = {
    "primary": "#212529",      # Primary text (dark)
    "secondary": "#6c757d",    # Secondary text (gray)
    "subtle": "#6c757d",       # Subtle text (alias for secondary)
    "success": "#155724",      # Success text (dark green)
    "error": "#721c24",        # Error text (dark red)
    "warning": "#856404",      # Warning text (dark yellow)
    "info": "#004085",         # Info text (dark blue)
    "white": "#ffffff",        # White text
    "light": "#f8f9fa",        # Light text
}

# Button Colors
BUTTON_COLORS = {
    "primary": {
        "bg": "#0056b3",       # Blue background (WCAG AA compliant: 5.9:1)
        "fg": "#ffffff",       # White text
        "hover": "#004085",    # Darker blue on hover
        "active": "#003366",   # Even darker when clicked
    },
    "secondary": {
        "bg": "#6c757d",       # Gray background
        "fg": "#ffffff",       # White text
        "hover": "#545b62",    # Darker gray on hover
        "active": "#3d4347",   # Even darker when clicked
    },
    "success": {
        "bg": "#218838",       # Green background (WCAG AA compliant: 4.7:1)
        "fg": "#ffffff",       # White text
        "hover": "#1e7e34",    # Darker green on hover
        "active": "#155724",   # Even darker when clicked
    },
    "danger": {
        "bg": "#dc3545",       # Red background
        "fg": "#ffffff",       # White text
        "hover": "#c82333",    # Darker red on hover
        "active": "#bd2130",   # Even darker when clicked
    },
    "warning": {
        "bg": "#ffc107",       # Yellow background
        "fg": "#212529",       # Dark text (better contrast)
        "hover": "#e0a800",    # Darker yellow on hover
        "active": "#d39e00",   # Even darker when clicked
    },
    "info": {
        "bg": "#117a8b",       # Teal background (WCAG AA compliant: 4.8:1)
        "fg": "#ffffff",       # White text
        "hover": "#0e6674",    # Darker teal on hover
        "active": "#0a525c",   # Even darker when clicked
    },
    "light": {
        "bg": "#f8f9fa",       # Light gray background
        "fg": "#212529",       # Dark text
        "hover": "#e2e6ea",    # Slightly darker on hover
        "active": "#dae0e5",   # Even darker when clicked
    },
    "dark": {
        "bg": "#343a40",       # Dark gray background
        "fg": "#ffffff",       # White text
        "hover": "#23272b",    # Darker gray on hover
        "active": "#1d2124",   # Even darker when clicked
    },
}

# Background Colors
BG_COLORS = {
    "default": "#ffffff",      # White background
    "panel": "#f8f9fa",        # Light gray for panels
    "hover": "#e9ecef",        # Hover state background
    "active": "#dee2e6",       # Active state background
    "disabled": "#e9ecef",     # Disabled element background
    "selected": "#cce5ff",     # Selected item background (light blue)
}

# Border Colors
BORDER_COLORS = {
    "default": "#dee2e6",      # Default border
    "light": "#e9ecef",        # Light border
    "dark": "#343a40",         # Dark border
    "primary": "#007bff",      # Primary color border
    "success": "#28a745",      # Success border
    "error": "#dc3545",        # Error border
    "warning": "#ffc107",      # Warning border
}

# ============================================================================
# VISUAL HIERARCHY CONSTANTS
# ============================================================================

# Button Sizes
BUTTON_SIZES = {
    "small": {
        "width": 80,
        "height": 28,
        "font_size": 9,
        "padding": 5,
    },
    "medium": {
        "width": 120,
        "height": 32,
        "font_size": 10,
        "padding": 8,
    },
    "large": {
        "width": 150,
        "height": 40,
        "font_size": 11,
        "padding": 10,
    },
}

# Font Sizes
FONT_SIZES = {
    "tiny": 8,
    "small": 9,
    "normal": 10,
    "medium": 11,
    "large": 12,
    "xlarge": 14,
    "xxlarge": 16,
}

# Spacing
SPACING = {
    "none": 0,
    "tiny": 2,
    "small": 5,
    "medium": 10,
    "large": 15,
    "xlarge": 20,
    "xxlarge": 30,
}

# Border Widths
BORDER_WIDTHS = {
    "thin": 1,
    "normal": 2,
    "thick": 3,
    "thicker": 4,
}

# ============================================================================
# LOG LEVEL STYLES
# ============================================================================

LOG_STYLES = {
    "DEBUG": {
        "emoji": "🔍",
        "color": TEXT_COLORS["secondary"],
        "bg": BG_COLORS["default"],
        "weight": "normal",
    },
    "INFO": {
        "emoji": "ℹ️",
        "color": TEXT_COLORS["info"],
        "bg": BG_COLORS["default"],
        "weight": "normal",
    },
    "SUCCESS": {
        "emoji": "✅",
        "color": TEXT_COLORS["success"],
        "bg": BG_COLORS["default"],
        "weight": "normal",
    },
    "WARNING": {
        "emoji": "⚠️",
        "color": TEXT_COLORS["warning"],
        "bg": BG_COLORS["default"],
        "weight": "normal",
    },
    "ERROR": {
        "emoji": "❌",
        "color": TEXT_COLORS["error"],
        "bg": BG_COLORS["default"],
        "weight": "bold",
    },
    "CRITICAL": {
        "emoji": "🚨",
        "color": TEXT_COLORS["error"],
        "bg": STATUS_COLORS["error"],
        "weight": "bold",
    },
}

# ============================================================================
# DEVICE STATUS STYLES
# ============================================================================

DEVICE_STATUS_STYLES = {
    "Connected": {
        "emoji": "🔗",
        "color": STATUS_COLORS["success"],
        "text_color": TEXT_COLORS["success"],
    },
    "Disconnected": {
        "emoji": "🔌",
        "color": STATUS_COLORS["error"],
        "text_color": TEXT_COLORS["error"],
    },
    "Working": {
        "emoji": "⚙️",
        "color": STATUS_COLORS["warning"],
        "text_color": TEXT_COLORS["warning"],
    },
    "Waiting": {
        "emoji": "⏳",
        "color": STATUS_COLORS["info"],
        "text_color": TEXT_COLORS["info"],
    },
    "Error": {
        "emoji": "❌",
        "color": STATUS_COLORS["error"],
        "text_color": TEXT_COLORS["error"],
    },
    "Completed": {
        "emoji": "✅",
        "color": STATUS_COLORS["success"],
        "text_color": TEXT_COLORS["success"],
    },
}

# ============================================================================
# RECOVERY LEVEL STYLES
# ============================================================================

RECOVERY_LEVEL_STYLES = {
    1: {
        "name": "방법 1",
        "emoji": "⚠️",
        "description": "설정 파일 방식 (빠름)",
        "color": STATUS_COLORS["warning"],
        "status": "미구현",
    },
    2: {
        "name": "방법 2",
        "emoji": "✅",
        "description": "자동 클릭 방식 (권장)",
        "color": STATUS_COLORS["success"],
        "status": "권장",
    },
    3: {
        "name": "방법 3",
        "emoji": "⚡",
        "description": "빠른 클릭 방식",
        "color": STATUS_COLORS["warning"],
        "status": "실험적",
    },
    4: {
        "name": "방법 4",
        "emoji": "✅",
        "description": "반자동 방식 (안전)",
        "color": STATUS_COLORS["success"],
        "status": "100% 성공",
    },
    5: {
        "name": "방법 5",
        "emoji": "🆘",
        "description": "수동 처리 (긴급)",
        "color": STATUS_COLORS["critical"],
        "status": "긴급",
    },
}

# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def get_status_emoji(status: str) -> str:
    """Get emoji for a status string."""
    status_map = {
        "success": STATUS_EMOJIS["success"],
        "error": STATUS_EMOJIS["error"],
        "warning": STATUS_EMOJIS["warning"],
        "info": STATUS_EMOJIS["info"],
        "critical": STATUS_EMOJIS["critical"],
        "working": STATUS_EMOJIS["working"],
        "pending": STATUS_EMOJIS["pending"],
    }
    return status_map.get(status.lower(), "")


def get_status_color(status: str) -> str:
    """Get color code for a status string."""
    return STATUS_COLORS.get(status.lower(), STATUS_COLORS["info"])


def get_button_style(button_type: str) -> dict:
    """Get complete button style dictionary."""
    return BUTTON_COLORS.get(button_type.lower(), BUTTON_COLORS["secondary"])


def get_log_style(level: str) -> dict:
    """Get complete log style dictionary."""
    return LOG_STYLES.get(level.upper(), LOG_STYLES["INFO"])


def get_device_status_style(status: str) -> dict:
    """Get complete device status style dictionary."""
    return DEVICE_STATUS_STYLES.get(status, DEVICE_STATUS_STYLES["Disconnected"])


def get_recovery_level_style(level: int) -> dict:
    """Get complete recovery level style dictionary."""
    return RECOVERY_LEVEL_STYLES.get(level, RECOVERY_LEVEL_STYLES[2])


# ============================================================================
# USAGE EXAMPLES
# ============================================================================

"""
Example Usage:

1. Log Messages with Emoji:
   from gui.constants import STATUS_EMOJIS, get_status_color

   emoji = STATUS_EMOJIS["success"]
   color = get_status_color("success")
   log_message = f"{emoji} Device connected successfully"

2. Button Creation with Style:
   from gui.constants import ACTION_EMOJIS, get_button_style

   btn_style = get_button_style("primary")
   button = tk.Button(
       text=f"{ACTION_EMOJIS['start']} 시작",
       bg=btn_style["bg"],
       fg=btn_style["fg"]
   )

3. Status Display:
   from gui.constants import get_device_status_style

   style = get_device_status_style("Connected")
   status_label = f"{style['emoji']} Connected"
   status_label.config(foreground=style['text_color'])

4. Recovery Level Display:
   from gui.constants import get_recovery_level_style

   style = get_recovery_level_style(2)
   label_text = f"{style['emoji']} {style['name']}: {style['description']}"
"""
