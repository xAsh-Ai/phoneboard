"""
PhoneBoard GUI Theme System

Provides multiple visual themes for accessibility and personalization:
- Default theme (current Bootstrap-inspired colors)
- High-contrast theme (WCAG AAA 7:1 ratio)
- Future: Dark mode, custom accent colors
"""

from .high_contrast import HIGH_CONTRAST_THEME

__all__ = ["HIGH_CONTRAST_THEME"]
