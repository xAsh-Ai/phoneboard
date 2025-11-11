"""
Event Bus for Inter-Panel Communication

Provides a centralized pub/sub system for GUI panels to communicate without tight coupling.
Solves the manual F5 refresh problem by enabling automatic, event-driven updates.

Usage:
    # In GUIController.__init__:
    self.event_bus = EventBus()

    # In any panel's __init__:
    controller.event_bus.subscribe('devices_refreshed', self._on_devices_refreshed)

    # Emit events when data changes:
    controller.event_bus.emit('devices_refreshed', devices)

Thread Safety:
    All callbacks are executed on Tkinter's main thread using root.after(0, ...)
    to prevent cross-thread GUI updates.
"""

from typing import Callable, Dict, List, Any, Optional
import logging


logger = logging.getLogger(__name__)


class EventBus:
    """
    Lightweight pub/sub event bus for inter-panel communication.

    Features:
    - Subscribe to events by name
    - Emit events with args/kwargs
    - Thread-safe execution on Tkinter main thread
    - Automatic error handling for callbacks
    - Subscription cleanup support

    Performance:
    - O(1) event lookup
    - O(n) callback execution where n = number of subscribers
    - Overhead: <1ms per event emission
    """

    def __init__(self, tkinter_root=None):
        """
        Initialize Event Bus.

        Args:
            tkinter_root: Optional Tkinter root for thread-safe callbacks.
                         If None, callbacks execute immediately (use for testing).
        """
        self._subscribers: Dict[str, List[Callable]] = {}
        self._tkinter_root = tkinter_root
        self._event_log: List[str] = []  # For debugging
        self._max_log_size = 100

    def subscribe(self, event_name: str, callback: Callable) -> None:
        """
        Subscribe to an event.

        Args:
            event_name: Name of the event (e.g., 'devices_refreshed')
            callback: Function to call when event is emitted.
                     Signature: callback(*args, **kwargs)

        Example:
            event_bus.subscribe('device_status_changed', self._on_device_changed)
        """
        if event_name not in self._subscribers:
            self._subscribers[event_name] = []

        if callback not in self._subscribers[event_name]:
            self._subscribers[event_name].append(callback)
            logger.debug(f"Subscribed to '{event_name}': {callback.__name__}")
        else:
            logger.warning(f"Callback already subscribed to '{event_name}': {callback.__name__}")

    def unsubscribe(self, event_name: str, callback: Callable) -> None:
        """
        Unsubscribe from an event.

        Args:
            event_name: Name of the event
            callback: Previously subscribed callback

        Example:
            event_bus.unsubscribe('devices_refreshed', self._on_devices_refreshed)
        """
        if event_name in self._subscribers:
            if callback in self._subscribers[event_name]:
                self._subscribers[event_name].remove(callback)
                logger.debug(f"Unsubscribed from '{event_name}': {callback.__name__}")

            # Clean up empty subscriber lists
            if not self._subscribers[event_name]:
                del self._subscribers[event_name]

    def emit(self, event_name: str, *args, **kwargs) -> None:
        """
        Emit an event to all subscribers.

        Args:
            event_name: Name of the event
            *args: Positional arguments passed to callbacks
            **kwargs: Keyword arguments passed to callbacks

        Example:
            event_bus.emit('devices_refreshed', devices)
            event_bus.emit('recovery_progress', device_id='12345', progress=75)

        Thread Safety:
            If tkinter_root is set, callbacks are scheduled on main thread.
            Otherwise, callbacks execute immediately (useful for testing).
        """
        if event_name not in self._subscribers:
            logger.debug(f"No subscribers for event '{event_name}'")
            return

        # Log event for debugging
        self._log_event(event_name, args, kwargs)

        # Execute all callbacks
        for callback in self._subscribers[event_name]:
            if self._tkinter_root:
                # Thread-safe: Schedule on Tkinter main thread
                self._tkinter_root.after(0, self._safe_callback, callback, args, kwargs)
            else:
                # Direct execution (for testing or non-GUI contexts)
                self._safe_callback(callback, args, kwargs)

    def _safe_callback(self, callback: Callable, args: tuple, kwargs: dict) -> None:
        """
        Execute callback with error handling.

        Prevents one failing callback from breaking others.
        """
        try:
            callback(*args, **kwargs)
        except Exception as e:
            logger.error(
                f"Error in event callback {callback.__name__}: {e}",
                exc_info=True
            )

    def _log_event(self, event_name: str, args: tuple, kwargs: dict) -> None:
        """Log event emission for debugging."""
        log_entry = f"{event_name}(args={len(args)}, kwargs={list(kwargs.keys())})"
        self._event_log.append(log_entry)

        # Trim log to prevent memory bloat
        if len(self._event_log) > self._max_log_size:
            self._event_log = self._event_log[-self._max_log_size:]

    def get_subscribers(self, event_name: str) -> List[Callable]:
        """
        Get all subscribers for an event (for testing/debugging).

        Args:
            event_name: Name of the event

        Returns:
            List of callback functions
        """
        return self._subscribers.get(event_name, []).copy()

    def get_all_events(self) -> List[str]:
        """
        Get all event names with active subscribers (for debugging).

        Returns:
            List of event names
        """
        return list(self._subscribers.keys())

    def clear(self) -> None:
        """
        Clear all subscriptions (for testing/cleanup).

        Warning: This will break all active subscriptions!
        """
        self._subscribers.clear()
        self._event_log.clear()
        logger.info("Event bus cleared")

    def get_event_log(self) -> List[str]:
        """
        Get recent event emissions (for debugging).

        Returns:
            List of event log entries (max 100 most recent)
        """
        return self._event_log.copy()

    def __repr__(self) -> str:
        """String representation for debugging."""
        event_counts = {event: len(callbacks) for event, callbacks in self._subscribers.items()}
        return f"<EventBus: {len(self._subscribers)} events, {event_counts}>"
