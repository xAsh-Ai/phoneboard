"""
PhoneBoard GUI Components Package

This package contains reusable UI components for the PhoneBoard GUI.

Components:
- tooltip: Universal tooltip system for helpful hints
- error_dialog: Enhanced error dialogs with actionable solutions (Week 1 Day 3-4)
- first_run_wizard: Enhanced first-run experience with system checks (Week 1 Day 5-6)
"""

from .tooltip import UniversalTooltip, TooltipManager, add_tooltip
from .error_dialog import (
    SmartErrorDialog,
    ErrorDialogBuilder,
    ErrorSolutionRegistry,
    show_error
)
from .first_run_wizard import (
    FirstRunWizard,
    show_first_run_wizard,
    reset_wizard
)

__all__ = [
    'UniversalTooltip',
    'TooltipManager',
    'add_tooltip',
    'SmartErrorDialog',
    'ErrorDialogBuilder',
    'ErrorSolutionRegistry',
    'show_error',
    'FirstRunWizard',
    'show_first_run_wizard',
    'reset_wizard'
]
