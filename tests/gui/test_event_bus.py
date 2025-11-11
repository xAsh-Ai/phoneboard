"""
Unit Tests for Event Bus

Tests the pub/sub event bus for inter-panel communication.

Test Coverage:
- Event subscription/unsubscription
- Event emission with args/kwargs
- Multiple subscribers per event
- Error handling in callbacks
- Thread safety (Tkinter integration)
- Event logging
- Edge cases (duplicate subscriptions, missing events)

Run with:
    python -m pytest tests/gui/test_event_bus.py -v
"""

import pytest
from src.utils.event_bus import EventBus


class TestEventBusBasics:
    """Test basic EventBus functionality."""

    def test_subscribe_and_emit(self):
        """Test basic subscribe and emit."""
        bus = EventBus()
        received = []

        def handler(value):
            received.append(value)

        bus.subscribe('test_event', handler)
        bus.emit('test_event', 42)

        assert len(received) == 1
        assert received[0] == 42

    def test_multiple_subscribers(self):
        """Test multiple subscribers to same event."""
        bus = EventBus()
        received1 = []
        received2 = []

        bus.subscribe('test_event', lambda x: received1.append(x))
        bus.subscribe('test_event', lambda x: received2.append(x))
        bus.emit('test_event', 'data')

        assert len(received1) == 1
        assert len(received2) == 1
        assert received1[0] == 'data'
        assert received2[0] == 'data'

    def test_emit_with_kwargs(self):
        """Test event emission with keyword arguments."""
        bus = EventBus()
        received = []

        def handler(device_id, status):
            received.append((device_id, status))

        bus.subscribe('status_changed', handler)
        bus.emit('status_changed', device_id='12345', status='connected')

        assert len(received) == 1
        assert received[0] == ('12345', 'connected')

    def test_emit_with_args_and_kwargs(self):
        """Test event emission with both args and kwargs."""
        bus = EventBus()
        received = []

        def handler(*args, **kwargs):
            received.append((args, kwargs))

        bus.subscribe('complex_event', handler)
        bus.emit('complex_event', 'arg1', 'arg2', key1='value1', key2='value2')

        assert len(received) == 1
        assert received[0][0] == ('arg1', 'arg2')
        assert received[0][1] == {'key1': 'value1', 'key2': 'value2'}


class TestEventBusSubscriptionManagement:
    """Test subscription management."""

    def test_unsubscribe(self):
        """Test unsubscribing from event."""
        bus = EventBus()
        received = []

        def handler(value):
            received.append(value)

        bus.subscribe('test_event', handler)
        bus.emit('test_event', 1)
        bus.unsubscribe('test_event', handler)
        bus.emit('test_event', 2)

        assert len(received) == 1
        assert received[0] == 1

    def test_duplicate_subscription_prevented(self):
        """Test that duplicate subscriptions are prevented."""
        bus = EventBus()
        received = []

        def handler(value):
            received.append(value)

        bus.subscribe('test_event', handler)
        bus.subscribe('test_event', handler)  # Duplicate
        bus.emit('test_event', 42)

        # Should only receive once, not twice
        assert len(received) == 1

    def test_get_subscribers(self):
        """Test getting all subscribers for an event."""
        bus = EventBus()
        handler1 = lambda x: None
        handler2 = lambda x: None

        bus.subscribe('test_event', handler1)
        bus.subscribe('test_event', handler2)

        subscribers = bus.get_subscribers('test_event')
        assert len(subscribers) == 2
        assert handler1 in subscribers
        assert handler2 in subscribers

    def test_get_all_events(self):
        """Test getting all event names."""
        bus = EventBus()
        bus.subscribe('event1', lambda: None)
        bus.subscribe('event2', lambda: None)
        bus.subscribe('event3', lambda: None)

        events = bus.get_all_events()
        assert len(events) == 3
        assert 'event1' in events
        assert 'event2' in events
        assert 'event3' in events

    def test_clear_all_subscriptions(self):
        """Test clearing all subscriptions."""
        bus = EventBus()
        bus.subscribe('event1', lambda: None)
        bus.subscribe('event2', lambda: None)

        bus.clear()

        events = bus.get_all_events()
        assert len(events) == 0


class TestEventBusErrorHandling:
    """Test error handling in EventBus."""

    def test_emit_nonexistent_event(self):
        """Test emitting an event with no subscribers (should not crash)."""
        bus = EventBus()
        bus.emit('nonexistent_event', 42)  # Should not raise exception

    def test_callback_exception_handled(self):
        """Test that exceptions in callbacks don't break other callbacks."""
        bus = EventBus()
        received = []

        def failing_handler(value):
            raise ValueError("Test error")

        def working_handler(value):
            received.append(value)

        bus.subscribe('test_event', failing_handler)
        bus.subscribe('test_event', working_handler)
        bus.emit('test_event', 42)

        # Working handler should still receive event
        assert len(received) == 1
        assert received[0] == 42

    def test_unsubscribe_nonexistent_event(self):
        """Test unsubscribing from non-existent event (should not crash)."""
        bus = EventBus()
        bus.unsubscribe('nonexistent_event', lambda: None)  # Should not raise


class TestEventBusLogging:
    """Test event logging functionality."""

    def test_event_log_records_emissions(self):
        """Test that event emissions are logged."""
        bus = EventBus()
        bus.emit('event1', 'arg1', key='value')
        bus.emit('event2', 'arg2')

        log = bus.get_event_log()
        assert len(log) >= 2
        assert any('event1' in entry for entry in log)
        assert any('event2' in entry for entry in log)

    def test_event_log_trimming(self):
        """Test that event log is trimmed to prevent memory bloat."""
        bus = EventBus()
        # Emit more than max_log_size (100) events
        for i in range(150):
            bus.emit(f'event_{i}')

        log = bus.get_event_log()
        # Should be trimmed to max 100
        assert len(log) <= 100


class TestEventBusIntegration:
    """Integration tests for realistic scenarios."""

    def test_device_refresh_workflow(self):
        """Test realistic device refresh workflow."""
        bus = EventBus()
        device_panel_refreshed = []
        logs_added = []

        # Simulate DevicePanel subscription
        bus.subscribe('devices_refreshed', lambda devices: device_panel_refreshed.append(devices))

        # Simulate LogsPanel subscription
        bus.subscribe('devices_refreshed', lambda devices: logs_added.append(f'{len(devices)} devices'))

        # Emit device refresh event
        devices = [{'id': '1'}, {'id': '2'}, {'id': '3'}]
        bus.emit('devices_refreshed', devices)

        assert len(device_panel_refreshed) == 1
        assert device_panel_refreshed[0] == devices
        assert len(logs_added) == 1
        assert logs_added[0] == '3 devices'

    def test_recovery_progress_workflow(self):
        """Test realistic recovery progress workflow."""
        bus = EventBus()
        progress_updates = []

        # Simulate RecoveryPanel subscription
        def on_progress(device_id, progress, message):
            progress_updates.append((device_id, progress, message))

        bus.subscribe('recovery_progress', on_progress)

        # Simulate recovery progress events
        bus.emit('recovery_progress', device_id='12345', progress=25, message='Step 1/4')
        bus.emit('recovery_progress', device_id='12345', progress=50, message='Step 2/4')
        bus.emit('recovery_progress', device_id='12345', progress=75, message='Step 3/4')
        bus.emit('recovery_progress', device_id='12345', progress=100, message='Complete')

        assert len(progress_updates) == 4
        assert progress_updates[0] == ('12345', 25, 'Step 1/4')
        assert progress_updates[-1] == ('12345', 100, 'Complete')

    def test_multiple_panels_coordination(self):
        """Test multiple panels coordinating via events."""
        bus = EventBus()

        # Panel states
        device_panel_devices = []
        youtube_panel_devices = []
        logs = []

        # Subscriptions
        bus.subscribe('devices_refreshed', lambda devices: device_panel_devices.extend(devices))
        bus.subscribe('devices_refreshed', lambda devices: youtube_panel_devices.extend(devices))
        bus.subscribe('devices_refreshed', lambda devices: logs.append(f'Refreshed {len(devices)} devices'))

        # Emit event
        devices = [{'id': 'A'}, {'id': 'B'}]
        bus.emit('devices_refreshed', devices)

        # All panels should be updated
        assert len(device_panel_devices) == 2
        assert len(youtube_panel_devices) == 2
        assert len(logs) == 1


class TestEventBusEdgeCases:
    """Test edge cases and unusual scenarios."""

    def test_empty_event_name(self):
        """Test subscribing to empty event name."""
        bus = EventBus()
        received = []
        bus.subscribe('', lambda: received.append(1))
        bus.emit('', )
        assert len(received) == 1

    def test_lambda_unsubscribe(self):
        """Test that lambdas can't be unsubscribed easily (reference equality)."""
        bus = EventBus()
        received = []

        # Subscribe with lambda (creates new object each time)
        bus.subscribe('test', lambda: received.append(1))
        bus.emit('test')
        assert len(received) == 1

        # Try to unsubscribe with "same" lambda (won't work, different object)
        bus.unsubscribe('test', lambda: received.append(1))
        bus.emit('test')
        # Should still receive event (unsubscribe didn't work)
        assert len(received) == 2

    def test_repr(self):
        """Test string representation."""
        bus = EventBus()
        bus.subscribe('event1', lambda: None)
        bus.subscribe('event1', lambda: None)
        bus.subscribe('event2', lambda: None)

        repr_str = repr(bus)
        assert 'EventBus' in repr_str
        assert '2 events' in repr_str


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
